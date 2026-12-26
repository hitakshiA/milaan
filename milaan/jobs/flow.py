"""What happens to a project file, step by step. No job runner in here: every function can be called again at any time and changes nothing the second time.

upload -> prepare (one file) -> read (one page) -> snapshot -> assemble -> check -> questions -> publish.  An answer starts again at snapshot.
"""
from __future__ import annotations
import inspect, io, json, secrets, time
from collections import OrderedDict
from dataclasses import dataclass, field
from pathlib import Path
import threading
import pypdfium2 as pdfium
from PIL import Image
from ..engine import CheckOut, PageReads, PersonAnswer
from ..by_person import put_right
from ..links import norm_item
from ..record import Records
from ..rules.ask import in_ring
from ..rules.construction.running_bill import money_field
from ..rules.num import rupees
from ..settings import Settings
from ..store import Store, dumps, notice, sha
from ..store.blobs import PDF, Blobs
from ..store.watch import log, span
from ..types import Answer, BillLine, Check, Figure, Gap, Page, Paper, PaperKind, Progress, Project, Question, Result, Row, State
from . import policy
from .gist import note_down
from .policy import Problem

Image.MAX_IMAGE_PIXELS = 200_000_000   # a picture that claims to be larger is refused, not opened
KINDS = ("page", "paper", "line", "check", "figure", "question")
DIFFERS = "not all the same"   # the answer to a page question when its rows are not alike


@dataclass
class Solved:
    """A result as the engine gave it, ready to look things up in. Kept in memory because saved steps never change."""
    papers: list[Paper]; out: CheckOut; questions: list[Question]
    figures: dict[str, tuple[Figure, Row | None, Paper]] = field(default_factory=dict)

    def __post_init__(self):
        for p in self.papers:
            for f in p.fields.values(): self.figures[f.id] = (f, None, p)
            for r in p.rows:
                for f in r.figures.values(): self.figures[f.id] = (f, r, p)


@dataclass
class View:
    """What the screens show: the last result, with people's decisions on top."""
    project: dict; solved: Solved; lines: list[BillLine]; checks: list[Check]; progress: Progress; open_pages: int; failed: list[str]; answered: set[str]; state: dict | None; said: dict[str, dict] = field(default_factory=dict)   # question -> its last answer
    apart: set[str] = field(default_factory=set)          # figures of a page question whose rows are not all the same
    unread: dict[str, dict] = field(default_factory=dict)  # figure -> the answer of a person who could not read it

    def summary(self) -> dict:
        p = self.project
        return {"id": p["id"], "name": p["name"], "pack": p["pack"], "release": p["release"], "done_at": p["done_at"] and p["done_at"].isoformat(), "gone_at": p["gone_at"] and p["gone_at"].isoformat(), **policy.totals(self.lines, self.checks), "progress": self.progress, "gaps": (gaps := self.gaps()), "draft": any(g.draft for g in gaps)}

    def questions(self) -> list[Question]:
        """What is open now. A page question whose rows differ becomes one question per row. Those that wait for a second person come last."""
        out = []
        for q in self.solved.questions:
            if self.apart & set(q.applies_to): out += [Question(id=single(i), figure_id=i, field=q.field, unit=q.unit, crop_url=q.crop_url, context_url=q.context_url, text=in_ring(q.field) if q.field else "What is written in the ring?", rupees=q.rupees, settles=1, where=q.where) for i in q.applies_to]
            else: out.append(q)
        out = [q.model_copy(update={"second_person": True, "first_answer_by": self.said[q.id]["who"]}) if self.said.get(q.id, {}).get("kind") == "waits" else q for q in out if q.figure_id not in self.answered]
        return sorted(out, key=lambda q: q.second_person)

    def given_up(self) -> list[Question]:
        """Figures that a person looked at and could not read. They are closed as questions, but not settled: somebody else can look again."""
        out = []
        for i, a in self.unread.items():
            f, r, p = self.solved.figures.get(i, (None, None, None))
            if f is None or f.state != State.CANNOT_READ: continue
            g = f.box.page_id if f.box else r.page_id if r else p.page_ids[0]; pic = f"/api/pages/{g}/image?w=1600"
            out.append(Question(id=single(i), figure_id=i, field=f.field, unit=f.unit or "", crop_url="" if f.box else pic, context_url="" if f.box else pic, text=in_ring(f.field) if f.box else f"What does the paper say for \u201c{f.field.replace('_', ' ')}\u201d?", rupees=policy.ZERO, settles=1, where=p.title + (f", page {p.page_ids.index(g) + 1}" if g in p.page_ids else ""), given_up_by=a["who"]))
        return out

    @property
    def ready(self) -> bool:
        """There is a result, and it is about all the papers that came in."""
        return self.state is not None and self.progress.stage == "done"

    def gaps(self) -> list[Gap]:
        """What is still open on this bill, the most serious first. Decisions about lines do not close these: a row that was never read has no line to decide about."""
        if not self.ready:
            busy = self.progress.stage != "done"
            return [Gap(kind="reading", draft=True, n=self.progress.total - self.progress.done, text="The papers are still being read, so there is no result yet." if busy else "There are no papers in this bill yet, so there is no result.")]
        out: list[Gap] = []; P = self.solved.papers; asked = [x for x in self.lines if policy.asks(x)]; s = lambda n: "" if n == 1 else "s"
        if not self.lines: out.append(Gap(kind="no_bill", draft=True, text="No line of a bill was found in these papers."))
        elif not asked and (blind := [x for x in self.lines if x.claimed_amount is None]):      # a bill that asks for nothing would say so with a zero. Rows without any amount only mean that the amounts were not found
            g = next((r.page_id for p in P if p.kind in (PaperKind.RUNNING_BILL, PaperKind.FREIGHT_BILL) for r in p.rows if r.id == blind[0].id), None)
            out.append(Gap(kind="no_amounts", draft=True, n=len(blind), page_id=g, line_id=blind[0].id, text=f"{len(blind)} row{s(len(blind))} of the bill {'was' if len(blind) == 1 else 'were'} read, but no amount beside {'it' if len(blind) == 1 else 'any of them'}. So it is not known what this bill asks for. Look at its pages and type the rows with their amounts."))
        done = sum(1 for x in asked if x.decision)
        if done < len(asked): out.append(Gap(kind="undecided", draft=True, n=len(asked) - done, line_id=next(x.id for x in asked if not x.decision), text=f"An engineer has decided {done or 'none'} of {len(asked)} line{s(len(asked))}{'' if len(asked) == len(self.lines) else ' that ask' + ('s' if len(asked) == 1 else '') + ' for money'}."))
        if self.failed: out.append(Gap(kind="not_read", draft=True, n=len(self.failed), text=f"{len(self.failed)} page{s(len(self.failed))} or file{s(len(self.failed))} could not be read."))
        for p in P:
            bill = p.kind in (PaperKind.RUNNING_BILL, PaperKind.FREIGHT_BILL)
            for g in p.page_ids:
                if g in p.short_pages: out.append(Gap(kind="row_missing" if bill else "page_note", draft=bill, n=1, page_id=g, text=f"A row is missing in what was read on page {p.page_ids.index(g) + 1} of {p.title}." + (self._short_by(p) if bill else " Nothing is held for what that page lacks.")))
                elif g in p.cut_pages and any("a part of another page" in s for c in self.checks for s in c.steps): out.append(Gap(kind="page_note", n=1, page_id=g, text=f"The picture of page {p.page_ids.index(g) + 1} of {p.title} also shows a part of another page, and the rows on that part can't all be read. Nothing is held for what is missing there. If that page exists as a picture of its own, add it."))
        dark = [x for x in asked if x.claimed_amount is None]
        if dark: out.append(Gap(kind="amount_unread", draft=True, n=len(dark), line_id=dark[0].id, text=f"The amount of {len(dark)} line{s(len(dark))} is not confirmed yet, so {'it is' if len(dark) == 1 else 'they are'} not in the sums."))
        q, gone = len(self.questions()), len(self.given_up())
        if q: out.append(Gap(kind="questions", n=q, text=f"{q} figure{s(q)} {'is' if q == 1 else 'are'} still unclear and wait{'s' if q == 1 else ''} for a person."))
        if gone: out.append(Gap(kind="unreadable", n=gone, text=f"{gone} figure{s(gone)} could not be read by the person who looked. Somebody else can look again."))
        return sorted(out, key=lambda g: not g.draft)

    def _short_by(self, bill: Paper) -> str:
        """How much the missing row is worth, when the bill writes its own total and every amount that was read is known."""
        f = money_field(bill, "total"); had = [x.claimed_amount for x in self.lines if policy.asks(x)]
        if f is None or f.state != State.ACCEPT or f.value is None or None in had: return ""
        gap = f.value - sum(had, policy.ZERO)
        return f" The bill writes {rupees(f.value)} as its total, and the rows that were read come to {rupees(sum(had, policy.ZERO))}. {rupees(gap)} is not in the sums." if gap > 0 else ""


def single(figure_id: str) -> str: return f"figure:{figure_id}"


def read_after_all(body: str) -> Page:
    """A page on its way to the reader. One that was set aside gets here only when a person asked for it."""
    p = Page(**json.loads(body)); return p.model_copy(update={"quality": "ok", "quality_reason": None}) if p.quality == "private" else p


class Flow:
    def __init__(self, s: Settings, store: Store, records: Records, blobs: Blobs, engine, release: dict):
        self.s, self.store, self.records, self.blobs, self.engine, self.release = s, store, records, blobs, engine, release
        self.rid = release["id"]; self.takes_cache = "cache" in inspect.signature(engine.read).parameters; self.refuses = getattr(engine, "refuses", None)
        self._solved: OrderedDict[tuple, Solved] = OrderedDict(); self._lock = threading.Lock()

    # ---- projects and files

    def new_project(self, who: dict, name: str, pack: str) -> str:
        pid, trace = "prj_" + secrets.token_hex(8), secrets.token_hex(16)
        with self.records.tx(who["customer_id"]) as b:
            b.c.execute("insert into project (customer_id, id, name, pack, release, trace_id) values (%s,%s,%s,%s,%s,%s)", (who["customer_id"], pid, name, pack, self.rid, trace))
            b.write(pid, who["login"], "opened", f"project {pid}", self.rid, trace, after=name)
        return pid

    def project(self, customer: str, pid: str) -> dict:
        with self.store.tx(customer) as c: r = c.execute("select * from project where id = %s", (pid,)).fetchone()
        if r is None: raise Problem(404, "not_found", "There is no such project file.")
        return r

    def owner(self, customer: str, kind: str, id: str) -> str:
        """The project an engine id belongs to. Another customer's id looks exactly like one that does not exist."""
        with self.store.tx(customer) as c: r = c.execute("select project_id from ref where kind = %s and id = %s", (kind, id)).fetchone()
        if r is None: raise Problem(404, "not_found", f"There is no such {kind}.")
        return r["project_id"]

    @staticmethod
    def awake(p: dict) -> dict:
        """A bill in the bin can be looked at, and nothing about it changes."""
        if p["gone_at"] is not None: raise Problem(409, "in_bin", "This bill is in the bin. Take it out of the bin first.")
        return p

    def look(self, name: str, data: bytes) -> tuple[str, int]:
        """(ending, number of pages) from the bytes themselves; the file's own name is not believed."""
        limit = Problem(422, "too_many_pages", f"{name} has more than {self.s.max_pages} pages. Split it.")
        if data[:1024].lstrip()[:5] == b"%PDF-":
            try:
                with PDF: d = pdfium.PdfDocument(data); n = len(d); d.close()
            except pdfium.PdfiumError as e:
                raise Problem(422, "file_locked", f"{name} has a password. Save it without one and add it again.") if "assword" in str(e) else Problem(422, "file_broken", f"{name} can't be opened. It may be damaged.")
            if n > self.s.max_pages: raise limit
            if n == 0: raise Problem(422, "file_broken", f"{name} has no pages.")
            return ".pdf", n
        if data[4:12] in (b"ftypheic", b"ftypheix", b"ftypmif1", b"ftyphevc"): raise Problem(415, "file_kind", f"{name} is a HEIC photo. Save it as JPEG and add it again.")
        try:
            with Image.open(io.BytesIO(data), formats=("JPEG", "PNG", "TIFF", "WEBP")) as im: ext = {"JPEG": ".jpg", "PNG": ".png", "TIFF": ".tif", "WEBP": ".webp"}[im.format]; n = getattr(im, "n_frames", 1); im.load()
        except Image.DecompressionBombError: raise Problem(413, "picture_too_large", f"{name} is too large a picture.")
        except Exception: raise Problem(415, "file_kind", f"{name} is not a PDF, JPEG, PNG, TIFF or WebP file, or it is damaged.")
        if n > self.s.max_pages: raise limit
        return ext, n

    def upload(self, who: dict, pid: str, files: list[tuple[str, bytes]], lane: str) -> dict:
        """The same file twice in one project is one file. Sent again as urgent it moves to the fast lane; sent again after a failure it is tried again."""
        cu = who["customer_id"]; project = self.awake(self.project(cu, pid)); seen: dict[str, tuple] = {}
        for name, data in files:
            h = sha(data)
            if h not in seen:
                ext, n = self.look(name, data); seen[h] = (name, data, ext, n)
                if self.refuses and (why := self.refuses(name, data)): raise Problem(422, "no_reader", why)
        kept = {h: self.blobs.put(cu, data, ext) for h, (name, data, ext, n) in seen.items()}   # pictures first, so a row never points at nothing
        jid = "job_" + sha("|".join([cu, pid, *sorted(seen)]))[:20]; told = []
        with span("upload", project["trace_id"], customer=cu, project=pid, job=jid, lane=lane, count=len(seen)), self.records.tx(cu) as b:
            c = b.c; c.execute("select 1 from project where id = %s for update", (pid,))
            c.execute("insert into job (customer_id, id, project_id, lane, who) values (%s,%s,%s,%s,%s) on conflict do nothing", (cu, jid, pid, lane, who["login"]))
            for h, (name, data, ext, n) in seen.items():
                f = c.execute("select * from file where project_id = %s and sha = %s", (pid, h)).fetchone(); new = f is None
                if new:
                    fid = "file_" + sha(f"{cu}|{pid}|{h}")[:20]
                    c.execute("insert into file (customer_id, id, project_id, job_id, sha, name, blob, bytes, pages, lane) values (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)", (cu, fid, pid, jid, h, name, kept[h], len(data), n, lane))
                    b.write(pid, who["login"], "added", f"file {fid}", self.rid, project["trace_id"], after=f"{name} sha256:{h}")
                else:
                    fid, name, n = f["id"], f["name"], f["pages"]
                    up = lane == "urgent"
                    c.execute("update file set status = 'waiting', problem = null, tries = tries + 1, lane = %s where id = %s and (status = 'failed' or (%s and status = 'waiting' and lane = 'bulk'))", (lane, fid, up))
                    c.execute("update page set status = 'waiting', problem = null, tries = tries + 1, lane = %s where file_id = %s and (status = 'failed' or (%s and status = 'waiting' and lane = 'bulk'))", (lane, fid, up))
                told.append({"id": fid, "name": name, "pages": n, "already_here": not new, "state": c.execute("select status from file where id = %s", (fid,)).fetchone()["status"]})
            notice(c, cu, pid, "progress", self._progress(c, pid))
        return {"job_id": jid, "pages": sum(t["pages"] for t in told), "files": told}

    def waiting(self, customer: str, pid: str | None = None) -> tuple[list[dict], list[dict], list[dict]]:
        """Work that is not done yet: files, pages, projects to solve. This, not the job runner, is the truth about what is left."""
        only = "" if pid is None else " and project_id = %(p)s"
        with self.store.tx(customer) as c:
            files = c.execute(f"select id, project_id, lane, tries from file where status = 'waiting'{only} order by at, id", {"p": pid}).fetchall()
            pages = c.execute(f"select id, project_id, file_id, lane, tries from page where status = 'waiting'{only} order by at, number", {"p": pid}).fetchall()
            solve = c.execute(f"select id project_id, input_seq from project p where input_seq > solved_seq and not exists (select 1 from page g where g.project_id = p.id and g.status = 'waiting') and not exists (select 1 from file f where f.project_id = p.id and f.status = 'waiting'){only.replace('project_id', 'p.id')}", {"p": pid}).fetchall()
        return files, pages, solve

    @staticmethod
    def _progress(c, pid: str, p: dict | None = None) -> Progress:
        """p: the project as it was read together with the result that is shown. Asked for once more here, a result published in between would say "done" about the old result, which can still be empty."""
        f = c.execute("select count(*) total, count(*) filter (where status <> 'waiting') done from file where project_id = %s", (pid,)).fetchone()
        g = c.execute("select count(*) total, count(*) filter (where status <> 'waiting') done from page where project_id = %s and status <> 'out'", (pid,)).fetchone()
        now = c.execute("select input_seq, solved_seq from project where id = %s", (pid,)).fetchone(); solved = (p or now)["solved_seq"]     # what came in is asked for after the counts: a page counted above may have come in since p was read
        if g["done"] < g["total"]: return Progress(stage="read", **g)
        if f["done"] < f["total"]: return Progress(stage="prepare", **f)
        return Progress(stage="solve", done=0, total=1) if now["input_seq"] > solved else Progress(stage="done", done=g["total"], total=g["total"])

    # ---- prepare and read

    def prepare(self, customer: str, pid: str, fid: str) -> list[str]:
        """One file -> its pages, kept. Returns the pages that still have to be read."""
        project = self.project(customer, pid)
        with self.store.tx(customer) as c: f = c.execute("select * from file where id = %s", (fid,)).fetchone()
        if f["status"] != "ready":
            step = self.release["step_ids"]["prepare"]; key = sha(dumps([pid, f["sha"], f["name"], step]))
            with span("prepare", project["trace_id"], customer=customer, project=pid, file=fid, release=self.rid) as sp:
                raw = self.store.saved(customer, "prepare", key); sp.set_attribute("milaan.saved", raw is not None)
                if raw is None:
                    t = time.time()
                    with self.blobs.work() as tmp:
                        out = Path(tmp).resolve(); made = []
                        for p in self.engine.prepare(pid, f["name"], self.blobs.path(f["blob"]).read_bytes(), str(out)):
                            up, orig = self._inside(out, p.image_url), self._inside(out, p.original_url)
                            made.append({"page": p, "sha": sha(up.read_bytes()), "image": self.blobs.put(customer, up.read_bytes(), up.suffix.lower()), "original": self.blobs.put(customer, orig.read_bytes(), orig.suffix.lower())})
                    if not made: raise ValueError("no pages")
                    raw = self.store.save(customer, "prepare", key, project=pid, release=self.rid, input={"file": f["sha"], "name": f["name"], "step": step}, output=dumps(made), seconds=time.time() - t, trace=project["trace_id"])
            made = json.loads(raw); shut = 0
            with self.records.tx(customer) as b:
                c = b.c; c.execute("select 1 from project where id = %s for update", (pid,))
                lane = c.execute("select lane from file where id = %s", (fid,)).fetchone()["lane"]     # as it is now: the file may have been sent again as urgent while its pages were made
                self._refs(c, customer, pid, "page", [m["page"]["id"] for m in made])
                for m in made:
                    aside = m["page"].get("quality") == "private"
                    new = c.execute("insert into page (customer_id, id, project_id, file_id, number, body, image_sha, image_blob, original_blob, lane, status) values (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s) on conflict do nothing",
                                    (customer, m["page"]["id"], pid, fid, m["page"]["number"], dumps(m["page"]), m["sha"], m["image"], m["original"], lane, "aside" if aside else "waiting")).rowcount
                    if aside and new: shut += 1; b.write(pid, "milaan", "set_aside", f"page {m['page']['id']}", self.rid, project["trace_id"])
                if shut: c.execute("update project set input_seq = input_seq + 1 where id = %s", (pid,))
                c.execute("update file set status = 'ready', pages = %s where id = %s", (len(made), fid)); notice(c, customer, pid, "progress", self._progress(c, pid))
        with self.store.tx(customer) as c: return [r["id"] for r in c.execute("select id from page where file_id = %s and status = 'waiting' order by number", (fid,))]

    def ready(self, customer: str, fid: str) -> int | None:
        """After a file whose pages were all set aside: the point to solve, when nothing else of this upload is left."""
        with self.store.tx(customer) as c: f = c.execute("select project_id, job_id from file where id = %s", (fid,)).fetchone(); return self._ready(c, f["project_id"], f["job_id"])

    def open_page(self, who: dict, page_id: str) -> str:
        """A person says that a page set aside may be read after all. It is written down who said so."""
        cu = who["customer_id"]
        with self.records.tx(cu) as b:
            c = b.c; g = c.execute("select * from page where id = %s", (page_id,)).fetchone()
            if g is None: raise Problem(404, "not_found", "There is no such page.")
            pid = g["project_id"]; p = c.execute("select * from project where id = %s for update", (pid,)).fetchone()
            if c.execute("update page set status = 'waiting', tries = tries + 1 where id = %s and status = 'aside'", (page_id,)).rowcount == 0: raise Problem(409, "not_set_aside", "This page is not set aside.")
            b.write(pid, who["login"], "read_anyway", f"page {page_id}", self.rid, p["trace_id"]); notice(c, cu, pid, "progress", self._progress(c, pid))
        return pid

    @staticmethod
    def _inside(folder: Path, name: str) -> Path:
        p = (folder / name).resolve()
        if not p.is_relative_to(folder) or not p.is_file(): raise ValueError("the engine named a picture outside its folder")
        return p

    @staticmethod
    def _refs(c, customer: str, pid: str, kind: str, ids: list[str]) -> None:
        if len(set(ids)) != len(ids): raise Problem(500, "id_clash", f"The engine gave two {kind}s the same id.")
        c.execute("insert into ref (customer_id, kind, id, project_id) select %s, %s, unnest(%s::text[]), %s on conflict do nothing", (customer, kind, ids, pid))
        if c.execute("select 1 from ref where kind = %s and id = any(%s) and project_id <> %s limit 1", (kind, ids, pid)).fetchone():
            raise Problem(500, "id_clash", f"The engine used a {kind} id that belongs to another project.")

    def read(self, customer: str, pid: str, page_id: str) -> str:
        """One page through the model, or from the store if this picture was read by this release before. Returns the key of the saved reading."""
        project = self.project(customer, pid)
        with self.store.tx(customer) as c: g = c.execute("select * from page where id = %s", (page_id,)).fetchone()
        step = self.release["step_ids"]["read"]; key = sha(f"{g['image_sha']}|{step}")
        with span("read", project["trace_id"], customer=customer, project=pid, page=page_id, lane=g["lane"], release=self.rid) as sp:
            have = self.store.saved(customer, "read", key); sp.set_attribute("milaan.saved", have is not None)
            if have is None:
                page = read_after_all(g["body"]).model_copy(update={"image_url": str(self.blobs.path(g["image_blob"])), "original_url": str(self.blobs.path(g["original_blob"]))}); t = time.time()
                more = {"cache": CallCache(self, customer, pid, key, project["trace_id"])} if self.takes_cache else {}
                got = self.engine.read(page, g["lane"] == "urgent", **more); seconds = time.time() - t
                tokens = sum(int(r.get("tokens") or 0) for r in got.reads); sp.set_attribute("milaan.seconds", round(seconds, 3)); sp.set_attribute("milaan.tokens", tokens)
                self.store.save(customer, "read", key, project=pid, release=self.rid, input={"page": page_id, "image": g["image_sha"], "step": step}, output=dumps(got), seconds=seconds, tokens=tokens, trace=project["trace_id"])
        return key

    def mark(self, customer: str, pid: str, page_id: str, key: str | None, problem: str | None = None) -> int | None:
        """Notes that a page is read, or that it could not be. Returns the point to solve when nothing of this upload is left to read."""
        with self.records.tx(customer) as b:
            c = b.c; p = c.execute("select * from project where id = %s for update", (pid,)).fetchone(); g = c.execute("select g.*, f.job_id from page g join file f on f.id = g.file_id where g.id = %s", (page_id,)).fetchone()
            if g["status"] == "waiting":
                c.execute("update page set status = %s, read_key = %s, problem = %s where id = %s", ("read" if key else "failed", key, problem, page_id))
                c.execute("update project set input_seq = input_seq + 1 where id = %s", (pid,))
                after = key and c.execute("select output_sha from step_run where step = 'read' and key = %s", (key,)).fetchone()["output_sha"]
                b.write(pid, "patram", "read" if key else "read_failed", f"page {page_id}", self.rid, p["trace_id"], after=after)
                if problem: notice(c, customer, pid, "problem", {"text": problem})
                notice(c, customer, pid, "progress", self._progress(c, pid))
            return self._ready(c, pid, g["job_id"])

    def file_failed(self, customer: str, pid: str, fid: str) -> int | None:
        with self.records.tx(customer) as b:
            c = b.c; p = c.execute("select * from project where id = %s for update", (pid,)).fetchone(); f = c.execute("select * from file where id = %s", (fid,)).fetchone()
            if f["status"] == "waiting":
                text = f"{f['name']} could not be opened. Add it again, or scan it again."
                c.execute("update file set status = 'failed', problem = %s where id = %s", (text, fid)); c.execute("update project set input_seq = input_seq + 1 where id = %s", (pid,))
                b.write(pid, "milaan", "read_failed", f"file {fid}", self.rid, p["trace_id"]); notice(c, customer, pid, "problem", {"text": text}); notice(c, customer, pid, "progress", self._progress(c, pid))
            return self._ready(c, pid, f["job_id"])

    @staticmethod
    def _ready(c, pid: str, job: str) -> int | None:
        r = c.execute("select input_seq, solved_seq, exists (select 1 from file where job_id = %(j)s and status = 'waiting') or exists (select 1 from page g join file f on f.id = g.file_id where f.job_id = %(j)s and g.status = 'waiting') busy from project where id = %(p)s", {"p": pid, "j": job}).fetchone()
        return None if r["busy"] or r["input_seq"] <= r["solved_seq"] else r["input_seq"]

    # ---- solve. Four steps, each saved, each found again by the hash of what went in

    def _run(self, customer: str, project: dict, step: str, input: dict, work) -> str:
        key = sha(dumps([step, self.release["hash"], input]))
        with span(step, project["trace_id"], customer=customer, project=project["id"], release=self.rid) as sp:
            have = self.store.saved(customer, step, key); sp.set_attribute("milaan.saved", have is not None)
            if have is None:
                t = time.time(); out = dumps(work())
                self.store.save(customer, step, key, project=project["id"], release=self.rid, input=input, output=out, seconds=time.time() - t, trace=project["trace_id"])
        return key

    def _out(self, customer: str, step: str, key: str, c=None):
        raw = self.store.saved(customer, step, key, c)
        if raw is None: raise ValueError(f"no saved {step}")
        return json.loads(raw)

    def snapshot(self, customer: str, pid: str) -> dict:
        """Everything the solver may look at, taken in one moment."""
        with self.store.tx(customer) as c:
            p = c.execute("select * from project where id = %s for share", (pid,)).fetchone()
            pages = c.execute("select g.id, g.read_key, g.body, g.status from page g join file f on f.id = g.file_id where g.project_id = %s and g.status not in ('waiting', 'out') order by f.at, f.id, g.number", (pid,)).fetchall()
            answers = c.execute("select distinct on (figure_id) figure_id, text, who, at, seq from answer where project_id = %s and kind = 'answer' order by figure_id, seq desc", (pid,)).fetchall()
        data = {"pack": p["pack"], "pages": [[g["id"], g["read_key"], sha(g["body"])] for g in pages], "answers": [{k: a[k] for k in ("figure_id", "text", "who", "at")} for a in sorted(answers, key=lambda a: a["seq"])]}
        return {"seq": p["input_seq"], "key": self._run(customer, p, "snapshot", {"project": pid, "seq": p["input_seq"]}, lambda: data)}

    def assemble(self, customer: str, pid: str, snap: str) -> str:
        p = self.project(customer, pid); s = self._out(customer, "snapshot", snap)
        def work():
            with self.store.tx(customer) as c: rows = {r["id"]: r["body"] for r in c.execute("select id, body from page where project_id = %s", (pid,))}
            pages = [read_after_all(rows[i]) if k else Page(**json.loads(rows[i])) for i, k, _ in s["pages"]]
            reads = [self.reads(customer, i, k) for i, k, _ in s["pages"]]
            return put_right(self.engine.assemble(pid, s["pack"], pages, reads, [PersonAnswer(**a) for a in s["answers"]]), pages)
        return self._run(customer, p, "assemble", {"project": pid, "pack": s["pack"], "pages": s["pages"], "answers": s["answers"]}, work)

    def reads(self, customer: str, page_id: str, key: str | None) -> PageReads:
        if key is None: return PageReads(page_id=page_id, release=self.rid)
        def rename(x):   # the same picture may have been read first under another page's name
            if isinstance(x, dict): return {k: page_id if k == "page_id" else rename(v) for k, v in x.items()}
            return [rename(v) for v in x] if isinstance(x, list) else x
        return PageReads(**rename(self._out(customer, "read", key)))

    def check(self, customer: str, pid: str, papers_key: str) -> str:
        p = self.project(customer, pid)
        return self._run(customer, p, "check", {"pack": p["pack"], "papers": papers_key}, lambda: self.engine.check(p["pack"], self._papers(customer, papers_key)))

    def ask_people(self, customer: str, pid: str, papers_key: str, check_key: str) -> str:
        p = self.project(customer, pid)
        return self._run(customer, p, "questions", {"papers": papers_key, "check": check_key}, lambda: self.engine.questions(self._papers(customer, papers_key), CheckOut(**self._out(customer, "check", check_key))))

    def _papers(self, customer: str, key: str, c=None) -> list[Paper]:
        return [Paper(**x) for x in self._out(customer, "assemble", key, c)]

    def solved(self, customer: str, st: dict | None, c=None) -> Solved:
        if st is None: return Solved([], CheckOut(), [])
        k = (customer, st["papers_key"], st["check_key"], st["questions_key"])
        with self._lock:
            if k in self._solved: self._solved.move_to_end(k); return self._solved[k]
        got = Solved(self._papers(customer, k[1], c), CheckOut(**self._out(customer, "check", k[2], c)), [Question(**q) for q in self._out(customer, "questions", k[3], c)])
        with self._lock:
            self._solved[k] = got
            while len(self._solved) > 12: self._solved.popitem(last=False)
        return got

    def publish(self, customer: str, pid: str, seq: int, papers_key: str, check_key: str, questions_key: str) -> int:
        """Makes a result the one people see. If a newer one is already shown, this one is dropped: results never go backwards."""
        new = self.solved(customer, {"papers_key": papers_key, "check_key": check_key, "questions_key": questions_key})
        ids = {"paper": [p.id for p in new.papers], "check": [x.id for x in new.out.checks] if new.papers else [], "line": [x.id for x in new.out.lines], "figure": list(new.figures), "question": list(dict.fromkeys([q.id for q in new.questions] + [single(i) for q in new.questions for i in q.applies_to]))}
        with self.records.tx(customer) as b:
            c = b.c; p = c.execute("select * from project where id = %s for update", (pid,)).fetchone(); trace = p["trace_id"]
            if seq <= p["solved_seq"]: return p["state_no"]
            old = self._view(c, customer, p)
            for kind, x in ids.items(): self._refs(c, customer, pid, kind, x)
            if p["release"] != self.rid: b.write(pid, "milaan", "release_changed", f"project {pid}", self.rid, trace, before=p["release"], after=self.rid)
            no = p["state_no"] + 1
            c.execute("insert into state (customer_id, project_id, no, input_seq, release, papers_key, check_key, questions_key) values (%s,%s,%s,%s,%s,%s,%s,%s)", (customer, pid, no, seq, self.rid, papers_key, check_key, questions_key))
            p = c.execute("update project set state_no = %s, solved_seq = %s, release = %s where id = %s returning *", (no, seq, self.rid, pid)).fetchone()
            b.write(pid, "milaan", "solved", f"result {no}", self.rid, trace, after=f"papers:{papers_key} check:{check_key} questions:{questions_key}")
            now = self._view(c, customer, p)
            before = {x.id: x for x in old.lines}
            for x in now.lines:
                y = before.get(x.id)
                if y and y.decision and not x.decision: b.write(pid, "milaan", "reopened", f"line {x.id}", self.rid, trace, before=y.decision, after="the papers changed after the decision")
            auto = self._auto(b, now)
            if auto: now = self._view(c, customer, p)
            self._spot_picks(c, customer, pid, new)
            changed = [x.id for x in now.lines if x != before.get(x.id)] + [i for i in before if i not in {x.id for x in now.lines}]
            if changed or old.checks != now.checks: notice(c, customer, pid, "lines", {"changed": changed, **policy.totals(now.lines, now.checks)})
            if [q.id for q in old.questions()] != [q.id for q in now.questions()]: notice(c, customer, pid, "questions", {"open": len(now.questions())})
            note_down(c, now); notice(c, customer, pid, "progress", now.progress)
        log("solved", customer=customer, project=pid, no=no, seq=seq, count=len(now.lines), lines_auto=len(auto))
        return no

    # ---- what people see

    def _view(self, c, customer: str, p: dict) -> View:
        st = c.execute("select * from state where project_id = %s and no = %s", (p["id"], p["state_no"])).fetchone(); solved = self.solved(customer, st, c)
        made = {r["line_id"]: r for r in c.execute("select distinct on (line_id) * from decision where project_id = %s order by line_id, n desc", (p["id"],))}
        lines = []
        for x in solved.out.lines:
            d = made.get(x.id); ok = d and d["line_hash"] == policy.line_hash(x)
            lines.append(x.model_copy(update={"version": policy.version(x), **({"decided_by": d["who"], "decision": d["decision"], "decision_reason": d["reason"]} if ok else {"decided_by": None, "decision": None, "decision_reason": None})}))
        failed = [r["t"] for r in c.execute("select problem t from file where project_id = %(p)s and status = 'failed' union all select problem from page where project_id = %(p)s and status = 'failed'", {"p": p["id"]})]
        checks = list(solved.out.checks)
        if failed: checks.insert(0, Check(id=f"{p['id']}.page_not_read", rule="page_not_read", stage="running_bill", result=Result.CANNOT_CHECK, title="Some pages could not be read", steps=[*failed[:20], "Nothing on this bill is paid by itself until they are read."]))
        shut = c.execute("select f.name, g.number from page g join file f on f.id = g.file_id where g.project_id = %s and g.status = 'aside' order by f.at, f.id, g.number", (p["id"],)).fetchall()
        if shut: checks.append(Check(id=f"{p['id']}.set_aside", rule="set_aside", stage="running_bill", result=Result.NOTE, title="1 page was set aside unread" if len(shut) == 1 else f"{len(shut)} pages were set aside unread",
                                     steps=[*(f"{g['name']}, page {g['number']}" for g in shut[:20]), "They look like bank or identity papers. Nothing on them was read. Open the page to read it after all."]))
        told = c.execute("select page_id, text, who from remark where project_id = %s and page_id is not null order by at", (p["id"],)).fetchall()
        if told: checks.append(Check(id=f"{p['id']}.person_says", rule="person_says", stage="running_bill", result=Result.NOTE, title="A person left a note on a page" if len(told) == 1 else f"People left {len(told)} notes on pages", steps=[*(f"{r['who']}: {r['text'][:300]}" for r in told[:20]), "Milaan approves nothing on this bill by itself."]))
        prog = self._progress(c, p["id"], p); left = c.execute("select (select count(*) from page where project_id = %(p)s and status = 'waiting') + (select count(*) from file where project_id = %(p)s and status = 'waiting') n", {"p": p["id"]}).fetchone()["n"]
        done = {r["figure_id"] for r in c.execute("select figure_id from answer where project_id = %s and seq > %s and kind = 'answer'", (p["id"], st["input_seq"] if st else 0))}
        said = {r["question_id"]: r for r in c.execute("select distinct on (question_id) question_id, kind, who from answer where project_id = %s order by question_id, seq desc", (p["id"],))}
        apart = {r["figure_id"] for r in c.execute("select figure_id from answer where project_id = %s and kind = 'differs'", (p["id"],))}
        unread = {r["figure_id"]: r for r in c.execute("select * from (select distinct on (figure_id) figure_id, text, who from answer where project_id = %s and kind = 'answer' order by figure_id, seq desc) x where text is null", (p["id"],))}
        return View(p, solved, lines, checks, prog, left, failed, done, st, said, apart, unread)

    def view(self, customer: str, pid: str) -> View:
        with self.store.tx(customer) as c:
            p = c.execute("select * from project where id = %s", (pid,)).fetchone()
            if p is None: raise Problem(404, "not_found", "There is no such project file.")
            return self._view(c, customer, p)

    def full(self, v: View) -> Project:
        return Project(**v.summary(), checklist=v.solved.out.checklist, papers=v.solved.papers)

    # ---- people

    def answer(self, who: dict, qid: str, text: str | None) -> dict:
        """Stores one answer. The first person to answer counts; the same person, or an engineer, may correct it."""
        from datetime import datetime, timezone
        cu = who["customer_id"]; pid = self.owner(cu, "question", qid)
        with self.records.tx(cu) as b:
            c = b.c; p = self.awake(c.execute("select * from project where id = %s for update", (pid,)).fetchone()); v = self._view(c, cu, p)
            q = next((q for q in v.questions() + v.solved.questions + v.given_up() if q.id == qid), None)
            last = c.execute("select * from answer where project_id = %s and question_id = %s order by seq desc limit 1", (pid, qid)).fetchone()
            if last:
                if last["who"] == who["login"] and last["text"] == text: return {"project": pid, "seq": last["seq"], "before_no": last["before_no"], "kind": last["kind"]}   # the same click twice
                if last["kind"] == "waits" and last["who"] == who["login"] and who["role"] != "engineer": raise Problem(409, "needs_other_person", "You answered this one already. A second person must look at it.")
                looked_at = q is not None and (last["seq"] <= p["solved_seq"] or last["kind"] != "answer" or last["text"] is None)   # solved with that answer, and the figure is still open
                if last["who"] != who["login"] and who["role"] != "engineer" and not looked_at: raise Problem(409, "already_answered", f"{last['who']} has already answered this. An engineer can correct it.")
            elif q is None: raise Problem(409, "question_closed", "This question is no longer open.")
            many = (q.applies_to or [q.figure_id]) if q else [r["figure_id"] for r in c.execute("select distinct figure_id from answer where project_id = %s and question_id = %s", (pid, qid))]
            kind = "answer"; at = datetime.now(timezone.utc).isoformat()
            if q and q.options and text == DIFFERS and len(many) > 1: kind = "differs"
            elif q and q.labels and text is not None:             # which item? The list shows those that wait; any other item of the bill can be typed
                text = next((x.item_no for x in v.lines if x.item_no and norm_item(x.item_no) == norm_item(text)), None)
                if text is None: raise Problem(422, "no_such_item", "There is no such item on this bill.")
            elif q and q.options and text is not None and text not in q.options: raise Problem(422, "not_an_option", "Choose one of: " + ", ".join(q.options) + ".")
            elif who["role"] != "engineer" and not (q and q.options) and policy.fights(v.solved.figures.get(many[0], (None,))[0], text) and not (last and last["kind"] == "waits" and policy.same_text(last["text"], text)): kind = "waits"
            seq = c.execute("update project set input_seq = input_seq + %s, answered_seq = input_seq + %s where id = %s returning input_seq", (len(many), len(many), pid)).fetchone()["input_seq"]
            for n, fid in enumerate(many, seq - len(many) + 1): c.execute("insert into answer (customer_id, project_id, seq, question_id, figure_id, text, who, at, before_no, kind) values (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)", (cu, pid, n, qid, fid, text, who["login"], at, p["state_no"], kind))
            told = {"answer": "", "waits": ", does not match the ink, a second person is asked", "differs": ", the rows are not all the same"}[kind]
            b.write(pid, who["login"], "answered", (f"figure {many[0]}" if len(many) == 1 else f"{len(many)} figures from {many[0]}") + f" (answer {seq}{told})", self.rid, p["trace_id"], before=last and (last["text"] or "(can't read)"), after=text if text is not None else "(can't read)")
            notice(c, cu, pid, "questions", {"open": len([x for x in v.questions() if x.id != qid])}); notice(c, cu, pid, "progress", self._progress(c, pid))
        with span("answered", p["trace_id"], customer=cu, project=pid, question=qid, seq=seq): pass
        return {"project": pid, "seq": seq, "before_no": p["state_no"], "kind": kind}

    def settled(self, customer: str, a: dict, login: str) -> dict:
        """What changed on the screens since just before this answer."""
        v = self.view(customer, a["project"]); done = (State.ACCEPT, State.CANNOT_READ, State.BLANK)
        with self.store.tx(customer) as c: st = c.execute("select * from state where project_id = %s and no = %s", (a["project"], a["before_no"])).fetchone(); mine = {r["figure_id"] for r in c.execute("select figure_id from answer where project_id = %s and who = %s", (a["project"], login))}
        old = self.solved(customer, st); was = {x.id: policy.line_hash(x) for x in old.out.lines}
        got = [i for i, (f, _, _) in v.solved.figures.items() if f.state in done and (i not in old.figures or old.figures[i][0].state not in done)]
        return {"second_person": a.get("kind") == "waits", "settled": got, "next": next((q for q in v.questions() if q.figure_id not in mine or a.get("kind") == "differs"), None), "changed_lines": [x for x in v.lines if was.get(x.id) != policy.line_hash(x)]}

    def decide(self, who: dict, line_id: str, wish: str, reason: str | None, seen: str | None = None) -> BillLine:
        cu = who["customer_id"]; pid = self.owner(cu, "line", line_id)
        with self.records.tx(cu) as b:
            c = b.c; p = self.awake(c.execute("select * from project where id = %s for update", (pid,)).fetchone()); v = self._view(c, cu, p)
            x = next((x for x in v.lines if x.id == line_id), None)
            if x is None: raise Problem(404, "not_found", "This line is no longer on the bill.")
            made, reason = policy.decide(x, wish, reason, who["role"])
            if seen and seen != x.version: raise Problem(409, "line_changed", "This line has changed since you opened it. Look at it again, then decide.")
            if v.open_pages or p["input_seq"] > p["solved_seq"]: raise Problem(409, "still_reading", "Some pages are still being read. Decide when they are done.")
            x = self._store_decision(b, p, x, made, reason, who["login"])
            v.lines = [x if y.id == x.id else y for y in v.lines]; note_down(c, v)
            notice(c, cu, pid, "decision", {"line_id": line_id}); notice(c, cu, pid, "lines", {"changed": [line_id], **policy.totals(v.lines, v.checks)})
        with span("decided", p["trace_id"], customer=cu, project=pid, line=line_id, role=who["role"]): pass
        return x

    def _store_decision(self, b, p: dict, x: BillLine, made: str, reason: str | None, who: str) -> BillLine:
        n = b.c.execute("insert into decision (customer_id, project_id, line_id, decision, reason, who, line_hash) values (%s,%s,%s,%s,%s,%s,%s) returning n", (b.customer, p["id"], x.id, made, reason, who, policy.line_hash(x))).fetchone()["n"]
        b.write(p["id"], who, "decided", f"line {x.id} (decision {n})", self.rid, p["trace_id"], before=x.decision or x.result.value, after=made + (f": {reason}" if reason else ""))
        return x.model_copy(update={"decided_by": who, "decision": made, "decision_reason": reason})

    # ---- paying without an engineer: shadow mode, cap, stop rule

    def rules_of(self, c) -> dict:
        return c.execute("select * from customer_setting order by n desc limit 1").fetchone() or {"mode": "shadow", "auto_cap": policy.ZERO, "auto_accept": False}

    def _auto(self, b, v: View) -> list[BillLine]:
        r = self.rules_of(b.c); p = v.project
        if v.open_pages or v.failed or any(x.rule == "person_says" for x in v.checks) or not r["auto_accept"] or p["input_seq"] > p["solved_seq"]: return []
        free = policy.auto_pay(v.lines, r["auto_cap"])
        if not free: return []
        if r["mode"] == "live":
            for x in free: self._store_decision(b, p, x, "paid", f"All papers agree, and the bill stays under the limit of {r['auto_cap']:f} for paying without an engineer.", policy.AUTO)
            return free
        b.write(p["id"], policy.AUTO, "shadow", f"result {p['state_no']}", self.rid, p["trace_id"], after=f"would have paid {len(free)} lines, {sum(x.claimed_amount for x in free):f}")
        return []

    def set_rules(self, customer: str, who: str, why: str, **change) -> dict:
        with self.records.tx(customer) as b:
            b.c.execute("select pg_advisory_xact_lock(hashtextextended(%s, 0))", ("setting/" + customer,)); old = self.rules_of(b.c); new = {k: change.get(k, old[k]) for k in ("mode", "auto_cap", "auto_accept")}
            b.c.execute("insert into customer_setting (customer_id, mode, auto_cap, auto_accept, why, who) values (%s,%s,%s,%s,%s,%s)", (customer, new["mode"], new["auto_cap"], new["auto_accept"], why, who))
            show = lambda r: f"mode {r['mode']}, limit {r['auto_cap']:f}, auto-accept {'on' if r['auto_accept'] else 'off'}"
            b.write("customer", who, "setting", why, self.rid, "0" * 31 + "1", before=show(old), after=show(new))
        return new

    # ---- standing spot check

    def _spot_picks(self, c, customer: str, pid: str, s: Solved) -> None:
        for g in c.execute("select id, image_sha from page where project_id = %s and status = 'read'", (pid,)).fetchall():
            if policy.share(self.s.spot_salt, self.rid, g["image_sha"]) >= self.s.spot_rate: continue
            f = policy.pick(s.papers, g["id"], self.s.spot_salt)
            if f: c.execute("insert into spot_check (customer_id, id, project_id, page_id, figure_id, machine_text, release) values (%s,%s,%s,%s,%s,%s,%s) on conflict do nothing",
                            (customer, "spot_" + sha(f"{customer}|{g['id']}|{self.rid}")[:20], pid, g["id"], f.id, f.text, self.rid))

    def _spots(self, c, only: str | None = None) -> list[dict]:
        rows = c.execute("select * from spot_check s where (%(i)s::text is null or id = %(i)s) and not exists (select 1 from project p where p.id = s.project_id and p.gone_at is not null) order by at desc, id limit %(n)s", {"i": only, "n": self.s.spot_window * 3}).fetchall(); by: dict[str, list] = {}
        for a in c.execute("select * from spot_answer where check_id = any(%s) order by at", ([r["id"] for r in rows],)): by.setdefault(a["check_id"], []).append(a)
        return [{**r, "answers": by.get(r["id"], []), "verdict": policy.judge(r["machine_text"], by.get(r["id"], []))} for r in rows]

    def spot_next(self, who: dict) -> list[dict]:
        with self.store.tx(who["customer_id"]) as c: rows = self._spots(c)
        mine = [r for r in rows if who["login"] not in [a["who"] for a in r["answers"]] and (r["verdict"] == "waiting" or (r["verdict"] == "split" and who["role"] == "engineer"))]
        return [{"id": r["id"], "figure_id": r["figure_id"], "text": in_ring(r["figure_id"].rsplit(".", 1)[-1])} for r in mine[:50]]

    def spot_answer(self, who: dict, sid: str, text: str | None) -> dict:
        cu = who["customer_id"]
        with self.records.tx(cu) as b:
            r = next(iter(self._spots(b.c, sid)), None)
            if r is None: raise Problem(404, "not_found", "There is no such spot check.")
            b.c.execute("select pg_advisory_xact_lock(hashtextextended(%s, 0))", ("spot/" + sid,)); r = self._spots(b.c, sid)[0]
            if who["login"] in [a["who"] for a in r["answers"]]: raise Problem(409, "already_answered", "You have already checked this one. The second look must be another person's.")
            if r["verdict"] not in ("waiting", "split") or (r["verdict"] == "split" and who["role"] != "engineer"): raise Problem(409, "check_closed", "Two people have already checked this one.")
            b.c.execute("insert into spot_answer (customer_id, check_id, who, is_engineer, text) values (%s,%s,%s,%s,%s)", (cu, sid, who["login"], who["role"] == "engineer", text))
            b.write("customer", who["login"], "spot_checked", f"figure {r['figure_id']}", r["release"], "0" * 31 + "1", after=text if text is not None else "(can't read)")
        st = self.spot_status(cu)
        if st["auto_accept"] and policy.stop_rule(st["wrong"], st["checked"], self.s.spot_limit):
            self.set_rules(cu, policy.AUTO, f"spot check: {st['wrong']} of {st['checked']} accepted lines were wrong", auto_accept=False); st = self.spot_status(cu); log("auto_accept_off", customer=cu, count=st["wrong"])
        return st

    def spot_status(self, customer: str) -> dict:
        """Counts only this release, and only since auto-accept was last switched on, so old mistakes don't stop a repaired reader."""
        with self.store.tx(customer) as c:
            r = self.rules_of(c); since = c.execute("select max(s.at) t from customer_setting s where auto_accept and not coalesce((select o.auto_accept from customer_setting o where o.n < s.n order by o.n desc limit 1), false)").fetchone()["t"]
            v = [x["verdict"] for x in self._spots(c) if x["release"] == self.rid and x["verdict"] in ("right", "wrong", "unclear") and (since is None or x["answers"][-1]["at"] >= since)][:self.s.spot_window]
        return {"auto_accept": r["auto_accept"], "mode": r["mode"], "auto_cap": r["auto_cap"], "checked": v.count("right") + v.count("wrong"), "wrong": v.count("wrong"), "unclear": v.count("unclear"), "stop_reason": None if r["auto_accept"] else r.get("why")}

    # ---- asking the file, costs

    def ask(self, customer: str, pid: str, question: str) -> Answer:
        v = self.view(customer, pid)
        if v.state is None: raise Problem(409, "not_ready", "The papers are still being read. Ask again in a moment.")
        with self.store.tx(customer) as c: rows = c.execute("select id, read_key from page where project_id = %s and status = 'read' order by id", (pid,)).fetchall()
        key = self._run(customer, v.project, "ask", {"papers": v.state["papers_key"], "reads": [[r["id"], r["read_key"]] for r in rows], "question": question},
                        lambda: self.engine.ask(v.solved.papers, [self.reads(customer, r["id"], r["read_key"]) for r in rows], question))
        return Answer(**self._out(customer, "ask", key))

    def costs(self, customer: str, pid: str) -> dict:
        """Machine time is the time during which at least one page was being read, so pages read side by side are not counted twice. Pages found in the store cost nothing."""
        self.project(customer, pid)
        with self.store.tx(customer) as c:
            total = c.execute("select count(*) n from page where project_id = %s and status = 'read'", (pid,)).fetchone()["n"]
            rows = c.execute("select extract(epoch from at)::float8 - seconds a, extract(epoch from at)::float8 b, seconds, tokens from step_run where step = 'read' and project_id = %s order by 1", (pid,)).fetchall()
        busy = end = 0.0; n = len(rows); per = lambda x, d: round(x / n, d) if n else None
        for r in rows: busy += max(0.0, r["b"] - max(r["a"], end)); end = max(end, r["b"])
        return {"pages": total, "pages_reused": max(0, total - n), "seconds_per_page": per(sum(r["seconds"] for r in rows), 3), "machine_seconds_per_page": per(busy, 3), "tokens_per_page": per(sum(r["tokens"] for r in rows), 0),
                "cost_per_page": per(busy * self.s.machine_cost_per_hour / 3600, 6), "currency": self.s.currency}


class CallCache:
    """Handed to an engine that asks for it: every single model call is kept, so a crash repeats only the calls in flight."""
    def __init__(self, flow: Flow, customer: str, pid: str, page_key: str, trace: str): self.f, self.cu, self.pid, self.pk, self.trace = flow, customer, pid, page_key, trace

    def get(self, key: str) -> dict | None:
        raw = self.f.store.saved(self.cu, "model_call", sha(f"{self.pk}|{key}")); return None if raw is None else json.loads(raw)

    def put(self, key: str, value: dict) -> None:
        self.f.store.save(self.cu, "model_call", sha(f"{self.pk}|{key}"), project=self.pid, release=self.f.rid, input={"page_read": self.pk, "call": key}, output=dumps(value), seconds=float(value.get("seconds") or 0), tokens=int(value.get("tokens") or 0), trace=self.trace)
