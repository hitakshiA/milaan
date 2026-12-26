"""Everyday work around the bills: the list and its search, names, done and bin, pages a person puts right, notes, one zip with everything, the state of the machine.

Nothing here decides about a figure or about money. Whatever a person does is written into the sealed history.
"""
from __future__ import annotations
import csv, io, json, os, re, secrets, shutil, tempfile, time, zipfile
from datetime import datetime, timezone
from pathlib import Path
from PIL import Image
from .by_person import TYPED, NotANumber, typed_row
from .export import note as make_note, workbook
from .inbox import trouble
from .jobs.flow import Flow
from .jobs.gist import note_down
from .jobs.policy import Problem, totals
from .links import norm_item
from .store import dumps, notice, plain, sha
from .settings import VERSION
from .store.watch import fault, log
from .types import PaperKind, Progress

ORDER = {"new": "p.at desc", "old": "p.at", "name": "lower(p.name)", "money": "coalesce((p.summary::jsonb->>'claimed')::numeric, 0) desc", "questions": "coalesce((p.summary::jsonb->>'questions')::int, 0) desc"}
NEEDS = {"person": "(p.summary::jsonb->>'questions')::int > 0", "paper": "(p.summary::jsonb->>'waiting_paper')::numeric > 0", "engineer": "(p.summary::jsonb->>'undecided')::int > 0"}      # what a bill waits for
STARTED = time.time()


class Office:
    def __init__(self, flow: Flow): self.f = flow

    # ---- the list

    def bills(self, customer: str, show: str = "open", q: str = "", order: str = "new", needs: str = "", skip: int = 0, most: int = 1000) -> list[dict]:
        with self.f.store.tx(customer) as c: bare = [r["id"] for r in c.execute("select id from project where (summary is null or summary::jsonb->'open_points' is null) and state_no > 0")]
        for pid in bare:                                                    # solved before the list kept its own notes
            v = self.f.view(customer, pid)
            with self.f.store.tx(customer) as c: note_down(c, v)
        where = {"open": "p.gone_at is null and p.done_at is null", "done": "p.gone_at is null and p.done_at is not null", "bin": "p.gone_at is not null and p.name <> '(deleted)'"}[show]
        say = {f"w{i}": "%" + re.sub(r"([%_\\])", r"\\\1", w) + "%" for i, w in enumerate(q.lower().split()[:8])}
        sql = f"""select p.*, (select count(*) from file f where f.project_id = p.id) files, (select count(*) from file f where f.project_id = p.id and f.status <> 'waiting') files_done,
                  (select count(*) from page g where g.project_id = p.id and g.status <> 'out') sheets, (select count(*) from page g where g.project_id = p.id and g.status not in ('waiting','out')) sheets_done
                  from project p where {where} {"".join(f" and lower(p.name) || ' ' || p.words like %({k})s" for k in say)} {"and " + NEEDS[needs] if needs else ""} order by {ORDER.get(order, "p.at desc")}, p.id limit %(most)s offset %(skip)s"""
        with self.f.store.tx(customer) as c: rows = c.execute(sql, {**say, "most": most, "skip": skip}).fetchall()
        out = []
        for p in rows:
            s = json.loads(p["summary"]) if p["summary"] else {**totals([], []), "questions": 0, "undecided": 0, "draft": True, "open_points": [], "pages": 0, "lines": 0, "cover": []}
            if not s["cover"]:
                with self.f.store.tx(customer) as c: s["cover"] = [r["id"] for r in c.execute("select g.id from page g join file f on f.id = g.file_id where g.project_id = %s and g.status <> 'out' order by f.at, f.id, g.number limit 3", (p["id"],))]
            prog = Progress(stage="read", done=p["sheets_done"], total=p["sheets"]) if p["sheets_done"] < p["sheets"] else Progress(stage="prepare", done=p["files_done"], total=p["files"]) if p["files_done"] < p["files"] else Progress(stage="solve", done=0, total=1) if p["input_seq"] > p["solved_seq"] else Progress(stage="done", done=p["sheets"], total=p["sheets"])
            out.append({"id": p["id"], "name": p["name"], "pack": p["pack"], "progress": prog, **s, "pages": s["pages"] or p["sheets"], "cover": [f"/api/pages/{g}/image" for g in s["cover"]], "at": p["at"].isoformat(), "done_at": p["done_at"] and p["done_at"].isoformat(), "gone_at": p["gone_at"] and p["gone_at"].isoformat()})
        return out

    def counts(self, customer: str) -> dict:
        with self.f.store.tx(customer) as c:
            return c.execute("select count(*) filter (where gone_at is null and done_at is null) open, count(*) filter (where gone_at is null and done_at is not null) done, count(*) filter (where gone_at is not null and name <> '(deleted)') bin from project").fetchone()

    # ---- one bill

    def _say(self, who: dict, pid: str, what: str, before: str | None, after: str | None, sql: str, *args) -> None:
        with self.f.records.tx(who["customer_id"]) as b:
            p = b.c.execute("select * from project where id = %s for update", (pid,)).fetchone()
            if p is None: raise Problem(404, "not_found", "There is no such project file.")
            if b.c.execute(sql, args).rowcount: b.write(pid, who["login"], what, f"project {pid}", self.f.rid, p["trace_id"], before=before or p["name"], after=after); notice(b.c, who["customer_id"], pid, "progress", self.f._progress(b.c, pid))

    def rename(self, who: dict, pid: str, name: str) -> None: self._say(who, pid, "renamed", None, name, "update project set name = %s where id = %s and name <> %s", name, pid, name)

    def finish(self, who: dict, pid: str, done: bool, why: str | None = None) -> None:
        """Done or taken up again. A bill with open points is finished only with a reason, and both go into the history: "finished" on the list must not hide that a row is missing."""
        after = None
        if done and (p := self.f.project(who["customer_id"], pid))["gone_at"] is None and p["done_at"] is None and (gaps := self.f.view(who["customer_id"], pid).gaps()):
            if gaps[0].kind == "reading" and gaps[0].n: raise Problem(409, "still_reading", "Some pages are still being read. Finish this bill when they are done.")
            told = " ".join(g.text for g in gaps); why = " ".join((why or "").split())
            if not why: raise Problem(409, "still_open", f"{told} To finish this bill anyway, write down why.")
            after = f"{why} (still open: {told})"; self.remark(who, pid, f"Finished with open points: {why}")
        self._say(who, pid, "finished" if done else "taken_up_again", None, after, f"update project set done_at = {'now()' if done else 'null'} where id = %s and gone_at is null and done_at is {'null' if done else 'not null'}", pid)

    def bin(self, who: dict, pid: str) -> None: self._say(who, pid, "put_in_bin", None, None, "update project set gone_at = now(), gone_by = %s where id = %s and gone_at is null", who["login"], pid)

    def restore(self, who: dict, pid: str) -> None: self._say(who, pid, "taken_from_bin", None, None, "update project set gone_at = null, gone_by = null where id = %s and gone_at is not null", pid)

    def purge(self, who: dict, pid: str) -> int:
        """Deletes a bill in the bin for good: pages, readings, figures, answers. Its sealed history stays, without a picture or a reading."""
        cu = who["customer_id"]; p = self.f.project(cu, pid)
        if p["gone_at"] is None: raise Problem(409, "not_in_bin", "Move this bill to the bin first.")
        with self.f.records.tx(cu) as b:
            mine = {x for r in b.c.execute("select blob a, blob b from file where project_id = %(p)s union select image_blob, original_blob from page where project_id = %(p)s", {"p": pid}) for x in (r["a"], r["b"])}
            b.write(pid, who["login"], "deleted_for_good", f"project {pid}", self.f.rid, p["trace_id"], before=p["name"]); b.c.execute("select purge_project(%s)", (pid,))
            left = {r["b"] for r in b.c.execute("select blob b from file where blob = any(%(m)s) union select image_blob from page where image_blob = any(%(m)s) union select original_blob from page where original_blob = any(%(m)s)", {"m": list(mine)})}
        for x in mine - left: self.f.blobs.remove(x)
        with self.f._lock:
            for k in [k for k in self.f._solved if k[0] == cu]: self.f._solved.pop(k)
        return len(mine - left)

    def empty_bin(self) -> int:
        """Bills that have lain in the bin long enough. Called by the clock of the server."""
        n = 0
        for cu in self.f.store.customers():
            with self.f.store.tx(cu) as c: old = [r["id"] for r in c.execute("select id from project where gone_at < now() - make_interval(days => %s) and name <> '(deleted)'", (self.f.s.bin_days,))]
            for pid in old: self.purge({"customer_id": cu, "login": "milaan"}, pid); n += 1
        return n

    # ---- pages a person puts right

    def fix_page(self, who: dict, page_id: str, turn: int = 0, kind: str | None = None, out: bool | None = None, whole: bool = False, missing: bool | None = None, add: dict | None = None, drop: str | None = None, item: dict | None = None) -> dict:
        """Turn a page, say which paper it is, leave it out, type a row that Milaan missed, or say which item a row belongs to. Returns what has to happen next: read it again, or only solve again."""
        cu = who["customer_id"]
        if kind and kind not in set(PaperKind): raise Problem(422, "no_such_kind", "There is no such kind of paper.")
        with self.f.store.tx(cu) as c: g = c.execute("select * from page where id = %s", (page_id,)).fetchone()
        if g is None: raise Problem(404, "not_found", "There is no such page.")
        pid = g["project_id"]; many = [page_id]
        if whole: many = next((p.page_ids for p in self.f.view(cu, pid).solved.papers if page_id in p.page_ids), many)
        if turn and g["status"] in ("aside", "waiting"): raise Problem(409, "page_busy", "This page can't be turned now. Wait until it is read." if g["status"] == "waiting" else "This page is set aside. Read it first.")
        new = self._turned(cu, g, turn) if turn else None; typed = None; mine = []
        if add or item:
            v = self.f.view(cu, pid); paper = next((p for p in v.solved.papers if page_id in p.page_ids), None); mine = [r for r in paper.rows if r.page_id == page_id] if paper else []
            if paper is None or not v.ready: raise Problem(409, "still_reading", "This page has no result yet. Wait until it is read.")
        if add:
            if paper.kind not in TYPED: raise Problem(422, "no_rows_here", "A row can't be typed on this kind of paper. Say first which paper this is.")
            old = json.loads(g["body"]).get("typed_rows") or []; n = max([int(x["id"].rpartition(".p")[2]) for x in old], default=0) + 1
            if len(old) >= 60: raise Problem(422, "too_many_rows", "This page has 60 typed rows already. Add a sharper picture of it instead.")
            try: typed = typed_row(page_id, paper.kind, n, who["login"], **{k: add.get(k) or d for k, d in (("item_no", ""), ("description", ""), ("unit", ""), ("figures", {}), ("box", None))})
            except NotANumber as e: raise Problem(422, "not_a_number", f"Type a number for {str(e).replace('_', ' ')}, as it is written on the page.") from None
        if item:
            row = next((r for r in mine if r.id == item["row_id"]), None)
            if row is None or row.kind not in ("bill_line", "measurement"): raise Problem(404, "not_found", "There is no such row on this page.")
            if item["item_no"] and norm_item(item["item_no"]) not in {norm_item(r.item_no) for p in v.solved.papers if p.kind in (PaperKind.AGREEMENT, PaperKind.RUNNING_BILL) for r in p.rows if r.item_no and r.kind in ("rate_line", "bill_line")}: raise Problem(422, "no_such_item", "Neither the agreement nor the bill has such an item. If its row is missing on the page of the agreement, type it there first.")
        with self.f.records.tx(cu) as b:
            c = b.c; p = self.f.awake(c.execute("select * from project where id = %s for update", (pid,)).fetchone()); rows = c.execute("select * from page where id = any(%s) order by number", (many,)).fetchall()
            def write(what, x, before=None, after=None): b.write(pid, who["login"], what, f"page {x['id']}", self.f.rid, p["trace_id"], before=before, after=after)
            for x in rows:
                if new and x["id"] == page_id:
                    c.execute("update page set image_sha = %s, image_blob = %s, original_blob = %s, body = %s, status = 'waiting', read_key = null, problem = null, tries = tries + 1, lane = 'urgent' where id = %s", (*new, page_id)); write("page_turned", x, after=f"{turn} degrees")
                if kind is not None:
                    body = json.loads(x["body"]); was = body.get("said_kind")
                    if was != (kind or None): body["said_kind"] = kind or None; c.execute("update page set body = %s where id = %s", (dumps(body), x["id"])); write("paper_named", x, before=was, after=kind or "Milaan decides")
                if missing is not None and x["id"] == page_id and bool((body := json.loads(x["body"])).get("rows_missing")) != missing:
                    body["rows_missing"] = missing; c.execute("update page set body = %s where id = %s", (dumps(body), page_id)); write("row_missing" if missing else "rows_complete", x)
                if x["id"] == page_id and (typed or drop or item):
                    body = json.loads(c.execute("select body from page where id = %s", (page_id,)).fetchone()["body"]); T = body.get("typed_rows") or []; I = body.get("said_items") or {}
                    if typed: T = [*T, typed.model_dump()]; write("row_typed", x, after=" ".join([f"item {typed.item_no}:" if typed.item_no else "", typed.description, *(f"{k.replace('_', ' ')} {t}" for k, t in typed.figures.items())]).strip())
                    if drop:
                        gone = next((t for t in T if t["id"] == drop), None)
                        if gone is None: raise Problem(404, "not_found", "There is no such typed row on this page.")
                        T = [t for t in T if t is not gone]; I.pop(drop, None); write("row_taken_out", x, before=" ".join([f"item {gone.get('item_no')}:" if gone.get("item_no") else "", gone.get("description", ""), *(f"{k.replace('_', ' ')} {t}" for k, t in gone["figures"].items())]).strip())
                    if item:
                        was = (I.pop(item["row_id"], None) or [None])[0]
                        if item["item_no"]: I[item["row_id"]] = [item["item_no"].strip(), who["login"]]
                        write("item_named", x, before=was, after=f"row {[r.id for r in mine].index(row.id) + 1}{f', {row.description[:60].strip()}' if row.description.strip() else ''}: " + (f"item {item['item_no'].strip()}" if item["item_no"] else "Milaan decides"))
                    body["typed_rows"], body["said_items"] = T, I; c.execute("update page set body = %s where id = %s", (dumps(body), page_id))
                if out is not None and (x["status"] == "out") != out and x["status"] != "waiting":
                    back = "aside" if json.loads(x["body"]).get("quality") == "private" and not x["read_key"] else "read" if x["read_key"] else "failed" if x["problem"] else "waiting"
                    c.execute("update page set status = %s where id = %s", ("out" if out else back, x["id"])); write("page_left_out" if out else "page_put_back", x)
            seq = c.execute("update project set input_seq = input_seq + 1 where id = %s returning input_seq", (pid,)).fetchone()["input_seq"]; notice(c, cu, pid, "progress", self.f._progress(c, pid))
        return {"project": pid, "seq": seq, "read": bool(turn) or out is False}

    def _turned(self, cu: str, g: dict, turn: int) -> tuple[str, str, str, str]:
        if turn not in (90, 180, 270): raise Problem(422, "bad_turn", "A page can be turned by 90, 180 or 270 degrees.")
        how = {90: Image.Transpose.ROTATE_270, 180: Image.Transpose.ROTATE_180, 270: Image.Transpose.ROTATE_90}[turn]; kept = {}      # clockwise, as on the screen
        for name in ("image_blob", "original_blob"):
            p = self.f.blobs.path(g[name]); b = io.BytesIO()
            with Image.open(p) as im: up = im.transpose(how); up.save(b, im.format, **({"quality": 95} if im.format == "JPEG" else {})); kept[name] = (self.f.blobs.put(cu, b.getvalue(), p.suffix), up.size, sha(b.getvalue()))
        w, h = kept["image_blob"][1]; body = {**json.loads(g["body"]), "width": w, "height": h, "quality": "ok", "quality_reason": None, "said_items": {}}      # after another reading the rows are other rows
        for t in body.get("typed_rows") or []: t["box"] = None
        return kept["image_blob"][2], kept["image_blob"][0], kept["original_blob"][0], dumps(body)

    # ---- notes

    def remarks(self, customer: str, pid: str) -> list[dict]:
        self.f.project(customer, pid)
        with self.f.store.tx(customer) as c: return [{**r, "at": r["at"].isoformat()} for r in c.execute("select id, line_id, page_id, text, who, at from remark where project_id = %s order by at", (pid,))]

    def remark(self, who: dict, pid: str, text: str, line: str | None = None, page: str | None = None) -> dict:
        cu = who["customer_id"]; p = self.f.awake(self.f.project(cu, pid)); rid = "note_" + secrets.token_hex(8)
        if line and self.f.owner(cu, "line", line) != pid: raise Problem(404, "not_found", "There is no such line on this bill.")
        if page and self.f.owner(cu, "page", page) != pid: raise Problem(404, "not_found", "There is no such page in this bill.")
        with self.f.records.tx(cu) as b:
            r = b.c.execute("insert into remark (customer_id, id, project_id, line_id, page_id, text, who) values (%s,%s,%s,%s,%s,%s,%s) returning at", (cu, rid, pid, line, page, text.strip(), who["login"])).fetchone()
            b.write(pid, who["login"], "noted", f"line {line}" if line else f"page {page}" if page else f"project {pid}", self.f.rid, p["trace_id"], after=text.strip()); notice(b.c, cu, pid, "progress", self.f._progress(b.c, pid))
        return {"id": rid, "line_id": line, "page_id": page, "text": text.strip(), "who": who["login"], "at": r["at"].isoformat()}

    # ---- everything about one bill, for an auditor or another program

    def bundle(self, who: dict, pid: str, covered: bool = False) -> Path:
        """A zip: the files as they came in, the Excel file, the note, every figure, and the sealed history. A file with a page that was set aside (a bank or identity paper) stays out, unless an administrator asks for it."""
        if covered and not who["is_admin"]: raise Problem(403, "not_admin", "Only an administrator can take covered pages out of Milaan.")
        cu = who["customer_id"]; v = self.f.view(cu, pid); events, problem = self.f.records.events(cu, pid); n = make_note(v) if v.ready else None
        with self.f.store.tx(cu) as c: files = c.execute("select name, blob, sha, exists (select 1 from page g where g.file_id = f.id and g.status = 'aside') hidden from file f where project_id = %s order by at, id", (pid,)).fetchall()
        fd, tmp = tempfile.mkstemp(suffix=".zip"); taken: set[str] = set(); lines = io.StringIO(); w = csv.writer(lines)
        w.writerow(["paper", "row", "figure", "text", "state", "read by", "proved by"])
        for f, r, p in v.solved.figures.values(): w.writerow([p.title, r.description if r else "", f.field, f.text if f.state == "accept" else "", f.state, f.read_by, "; ".join(x.kind for x in f.proofs)])
        with os.fdopen(fd, "wb") as out, zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
            kept_back = [f["name"] for f in files if f["hidden"] and not covered]
            if kept_back: z.writestr("papers/NOT IN HERE.txt", "These files hold a page that looks like a bank or identity paper, so they are not in this zip. They are still in Milaan, and an administrator can take them out.\n\n" + "\n".join(kept_back) + "\n")
            for f in files:
                if f["hidden"] and not covered: continue
                stem, dot, end = f["name"].rpartition("."); name, k = f["name"], 2
                while name.lower() in taken: name, k = f"{stem or end} ({k}){dot and '.' + end}", k + 1
                taken.add(name.lower()); z.write(self.f.blobs.path(f["blob"]), f"papers/{name}")
            if n is None: z.writestr("RESULT PENDING.txt", v.gaps()[0].text + " This zip holds the papers as they came in and the history so far. Take it out again when the bill is checked.\n")
            else: z.writestr("result.xlsx", workbook(v, self.f.s.public_url)); z.writestr("note to the contractor.html", n["html"]); z.writestr("note to the contractor.txt", n["text"]); z.writestr("figures.csv", "\ufeff" + lines.getvalue())
            z.writestr("history.json", json.dumps({"bill": v.project["name"], "sealed": problem is None, "problem": problem, "events": events}, ensure_ascii=False, indent=1))
            if n: z.writestr("result.json", json.dumps(plain({"lines": v.lines, "checks": v.checks, **totals(v.lines, v.checks), "open_points": v.gaps()}), ensure_ascii=False, indent=1))
        return Path(tmp)

    # ---- the office and its machine

    def rules(self, customer: str) -> dict:
        with self.f.store.tx(customer) as c: r = self.f.rules_of(c); name = c.execute("select name from customer").fetchone()["name"]
        return {"id": customer, "name": name, "mode": r["mode"], "auto_cap": r["auto_cap"], "auto_accept": r["auto_accept"], "why": r.get("why"), "bin_days": self.f.s.bin_days, "public_url": self.f.s.public_url, "inbox": self.f.s.inbox_name or str(self.f.s.inbox or ""), "inbox_problem": trouble(self.f.s.inbox) if self.f.s.inbox else None}

    def rename_office(self, who: dict, name: str) -> None:
        with self.f.records.tx(who["customer_id"]) as b:
            was = b.c.execute("select name from customer").fetchone()["name"]; b.c.execute("update customer set name = %s", (name.strip(),)); b.write("customer", who["login"], "office_renamed", f"office {who['customer_id']}", self.f.rid, "0" * 31 + "1", before=was, after=name.strip())

    def machine(self, customer: str) -> dict:
        """What an administrator looks at when something seems slow."""
        s = self.f.s; disk = shutil.disk_usage(s.data_dir if Path(s.data_dir).exists() else "/"); mark = Path(s.data_dir) / "last_backup"
        with self.f.store.tx(customer) as c:
            n = c.execute("select (select count(*) from project where name <> '(deleted)') bills, (select count(*) from page) pages, (select count(*) from page where status = 'read') read, (select count(*) from page where status = 'waiting') waiting, (select count(*) from page where status = 'failed') failed, (select coalesce(sum(bytes), 0) from file)::bigint bytes").fetchone()
            t = c.execute("select count(*) n, percentile_cont(0.5) within group (order by seconds) middle from (select seconds from step_run where step = 'read' order by at desc limit 200) x").fetchone(); db = c.execute("select pg_database_size(current_database())::bigint n, version() v").fetchone()
        return {**n, "seconds_per_page": t["middle"] and round(t["middle"], 1), "database_bytes": db["n"], "database": db["v"].split(" on ")[0], "disk_free": disk.free, "disk_total": disk.total, "up_since": datetime.fromtimestamp(STARTED, timezone.utc).isoformat(),
                "last_backup": mark.read_text().strip() if mark.exists() else None, "version": VERSION, "release": self.f.rid, "auth": s.auth, "engine": s.engine}


def look_after(flow: Flow, office: Office, stop) -> None:
    """The slow clock of the server, at the start and once an hour: the bin is emptied of what is old, and pictures that a killed worker left behind are removed."""
    while True:
        for what, do in (("bin_emptied", office.empty_bin), ("leftovers_removed", flow.blobs.sweep)):
            try:
                if n := do(): log(what, count=n)
            except Exception as e: log("cleaning_failed", what=what, **fault(e))
        if stop.wait(3600): return
