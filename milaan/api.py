"""The web server and the command line. Every route of docs/API.md, and nothing that decides: that is in jobs/."""
from __future__ import annotations
import argparse, asyncio, io, json, os, secrets, sys, threading, time, urllib.request
from collections import defaultdict
from contextlib import asynccontextmanager
from decimal import Decimal
from pathlib import Path
from typing import Literal
import psycopg
from fastapi import Depends, FastAPI, File, Query, Request, UploadFile
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse, Response, StreamingResponse
from fastapi.staticfiles import StaticFiles
from PIL import Image
from pydantic import BaseModel, Field, model_validator
from starlette.concurrency import run_in_threadpool
from starlette.exceptions import HTTPException
from . import jobs, release as releases, samples
from .export import note as make_note, workbook
from .jobs.flow import Flow
from .jobs.policy import Problem
from .record import Outside, Records
from .settings import Settings, settings
from .store import Store, add_customer, add_person, migrate, plain, sha
from .store.blobs import TYPES, Blobs
from .store.watch import fault, log
from .rules import plan_site_checks
from .story import story
from .types import Figure, Page, Paper, State


class NewProject(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    pack: Literal["construction", "freight"] = "construction"


class Said(BaseModel):
    text: str | None = Field(default=None, max_length=200)
    cannot_read: bool = False

    @model_validator(mode="after")
    def one_of_two(self):
        t = (self.text or "").strip()
        if self.cannot_read == bool(t): raise ValueError("Send the text you see, or cannot_read: true.")
        if not t.isprintable(): raise ValueError("The text has characters that can't be typed.")
        self.text = t or None; return self


class Decided(BaseModel):
    decision: str = Field(max_length=40)
    reason: str | None = Field(default=None, max_length=2000)


class Asked(BaseModel):
    question: str = Field(min_length=1, max_length=500)


class Hub:
    """Wakes the open screens when Postgres says a project changed. If this connection drops, screens still look every few seconds."""
    def __init__(self, url: str): self.url, self.waiting, self.stop = url, defaultdict(set), threading.Event(); self.loop = None

    def start(self, loop) -> None: self.loop = loop; threading.Thread(target=self._listen, daemon=True, name="milaan-hub").start()

    def _listen(self) -> None:
        while not self.stop.is_set():
            try:
                with psycopg.connect(self.url, autocommit=True) as c:
                    c.execute("listen milaan")
                    while not self.stop.is_set():
                        for n in c.notifies(timeout=1.0): self.loop.call_soon_threadsafe(self._wake, n.payload)
            except (psycopg.Error, RuntimeError): self.stop.wait(1)

    def _wake(self, name: str) -> None:
        for e in self.waiting.get(name, ()): e.set()


FRONT = ("measurement_book", "lorry_receipt")      # what a file is known by on the list of files: its handwritten pages


def shut(f: Figure) -> Figure:
    """A figure that is not accepted leaves the server without our guess, so nobody who still has to read the ink can see it first."""
    return f if f.state in (State.ACCEPT, State.BLANK, State.PAPER_MISSING) else f.model_copy(update={"text": None, "value": None, "candidates": []})


def closed(p: Paper) -> Paper:
    return p.model_copy(update={"fields": {k: shut(f) for k, f in p.fields.items()}, "rows": [r.model_copy(update={"figures": {k: shut(f) for k, f in r.figures.items()}}) for r in p.rows]})


def answer(x, status: int = 200, **headers) -> Response:
    return Response(json.dumps(plain(x), ensure_ascii=False, allow_nan=False), status, media_type="application/json", headers=headers)


def create_app(s: Settings) -> FastAPI:
    store = Store(s.db_url, s.db_pool); records = Records(store, Outside(s.seal_file)); engine = s.load_engine(); rel = releases.current(engine, s)
    flow = Flow(s, store, records, Blobs(s.blobs, s.data_dir, s.kms_key), engine, rel); hub = Hub(s.db_url)

    @asynccontextmanager
    async def life(app):
        runner = await run_in_threadpool(jobs.Runner, flow); hub.start(asyncio.get_running_loop()); yield
        hub.stop.set(); await run_in_threadpool(runner.close); store.close()

    app = FastAPI(title="Milaan", lifespan=life, openapi_url="/api/openapi.json", docs_url=None, redoc_url=None); app.state.flow = flow

    # ---- who is asking

    def person(r: Request) -> dict:
        """demo: the X-Person header is believed. token: a secret per person. Only a GET may use a cookie or, in the demo, ?person=, so another web page can never act for somebody."""
        get = r.method == "GET"; who = None
        if s.auth == "demo":
            login = r.headers.get("x-person") or (get and (r.query_params.get("person") or r.cookies.get("milaan_person"))) or ""
            who = store.whoami(login=login) if login else None
        else:
            kind, _, token = r.headers.get("authorization", "").partition(" ")
            token = token if kind.lower() == "bearer" else (r.cookies.get("milaan_token") or "") if get else ""
            who = store.whoami(token=token) if token else None
        if who is None: raise Problem(401, "who_are_you", "Say who you are: the X-Person header is missing or unknown." if s.auth == "demo" else "Please sign in.")
        r.state.who = who; return who

    Who = Depends(person)

    @app.middleware("http")
    async def watch(r: Request, go):
        t = time.time(); out = await go(r); route = r.scope.get("route"); who = getattr(r.state, "who", None)
        log("request", method=r.method, route=getattr(route, "path", "?"), status=out.status_code, seconds=round(time.time() - t, 3), customer=who and who["customer_id"], who=who and who["login"])
        out.headers["X-Content-Type-Options"] = "nosniff"; return out

    def wrong(status: int, code: str, text: str) -> JSONResponse: return JSONResponse({"error": text, "code": code}, status)

    @app.exception_handler(Problem)
    async def _p(r, e: Problem): return wrong(e.status, e.code, e.text)

    @app.exception_handler(RequestValidationError)
    async def _v(r, e: RequestValidationError):
        x = e.errors()[0]; at = ".".join(str(p) for p in x["loc"] if p not in ("body", "query", "path")); return wrong(422, "bad_request", (f"{at}: " if at else "") + x["msg"].removeprefix("Value error, "))

    @app.exception_handler(HTTPException)
    async def _h(r, e: HTTPException): return wrong(e.status_code, {404: "not_found", 405: "wrong_method"}.get(e.status_code, "bad_request"), {404: "There is nothing at this address.", 405: "This address does not take that kind of request."}.get(e.status_code, "The request could not be understood."))

    @app.exception_handler(Exception)
    async def _x(r, e: Exception): log("request_failed", route=getattr(r.scope.get("route"), "path", "?"), **fault(e)); return wrong(500, "server_error", "Something went wrong on our side. Nothing was changed. Please try again.")

    # ---- projects

    def whole(v): p = flow.full(v); return p.model_copy(update={"papers": [closed(x) for x in p.papers]})

    @app.get("/api/projects")
    def list_projects(who=Who):
        cu = who["customer_id"]; out = []
        with store.tx(cu) as c:
            ids = [r["id"] for r in c.execute("select id from project order by at desc")]; pages = defaultdict(list)
            for g in c.execute("select g.id, g.project_id p from page g join file f on f.id = g.file_id order by f.at, f.id, g.number"): pages[g["p"]].append(g["id"])
        for i in ids:
            v = flow.view(cu, i); kept = {g for p in v.solved.papers for g in p.page_ids}; first = [g for p in sorted(v.solved.papers, key=lambda p: p.kind not in FRONT) for g in p.page_ids] or pages[i]
            out.append({**{k: x for k, x in v.summary().items() if k != "release"}, "questions": len(v.questions()), "pages": len(kept) or len(pages[i]), "cover": [f"/api/pages/{g}/image" for g in first[:3]]})
        return answer(out)

    @app.post("/api/projects")
    def new_project(b: NewProject, who=Who): return answer(whole(flow.view(who["customer_id"], flow.new_project(who, b.name.strip(), b.pack))), 201)

    @app.get("/api/samples")
    def list_samples(who=Who): return answer([{k: x.get(k) for k in ("id", "name", "pack", "about", "real", "credit", "source", "pages", "ready")} for x in samples.listed(s.samples)])

    @app.post("/api/samples/{id}")
    def open_sample(id: str, who=Who):
        """A new file made from papers that are already on this machine."""
        got = samples.papers(id, s.samples)
        if got is None: raise Problem(404, "no_sample", "These sample papers are not on this machine yet. Run samples/fetch.py first.")
        x, files = got; pid = flow.new_project(who, x["name"], x["pack"]); flow.upload(who, pid, files, "bulk"); jobs.start_files(who["customer_id"], pid); jobs.start_reads(who["customer_id"], pid)
        return answer(whole(flow.view(who["customer_id"], pid)), 201)

    @app.get("/api/projects/{pid}")
    def get_project(pid: str, who=Who): return answer(whole(flow.view(who["customer_id"], pid)))

    @app.get("/api/projects/{pid}/pages")
    def pages(pid: str, who=Who):
        """Every page of the file with its state, for the screen that shows the reading as it happens."""
        cu = who["customer_id"]; flow.project(cu, pid)
        with store.tx(cu) as c: G = c.execute("select g.id, g.number, g.tries, g.body, g.status, f.name from page g join file f on f.id = g.file_id where g.project_id = %s order by f.at, f.id, g.number", (pid,)).fetchall()
        now = jobs.reading_now(cu, [g for g in G if g["status"] == "waiting"])
        return answer([{"id": g["id"], "number": g["number"], "name": g["name"], "state": "reading" if g["id"] in now else g["status"], "image_url": f"/api/pages/{g['id']}/image", **{k: json.loads(g["body"])[k] for k in ("width", "height")}} for g in G])

    @app.post("/api/projects/{pid}/files")
    def add_files(pid: str, files: list[UploadFile] = File(), lane: Literal["urgent", "bulk"] = "bulk", who=Who):
        cu = who["customer_id"]; flow.project(cu, pid)
        if len(files) > s.max_files: raise Problem(413, "too_many_files", f"Add at most {s.max_files} files at a time.")
        got = []; room = 4 * s.max_file_mb << 20
        for f in files:
            name = "".join(ch for ch in os.path.basename((f.filename or "").replace("\\", "/")) if ch.isprintable())[:200] or "file"
            data = f.file.read((s.max_file_mb << 20) + 1); room -= len(data)
            if len(data) > s.max_file_mb << 20: raise Problem(413, "file_too_large", f"{name} is larger than {s.max_file_mb} MB.")
            if room < 0: raise Problem(413, "file_too_large", "These files are too large together. Add them in smaller groups.")
            if not data: raise Problem(422, "file_empty", f"{name} is empty.")
            got.append((name, data))
        out = flow.upload(who, pid, got, lane); jobs.start_files(cu, pid); jobs.start_reads(cu, pid); return answer(out, 202)

    @app.get("/api/projects/{pid}/events")
    async def events(pid: str, r: Request, who=Who, after: int | None = None):
        cu = who["customer_id"]; p = await run_in_threadpool(flow.project, cu, pid); last = r.headers.get("last-event-id") or ""
        seen = int(last) if last.isdecimal() else after if after is not None else None; key = f"{cu}/{pid}"

        def fresh(n: int):
            with store.tx(cu) as c: return c.execute("select seq, kind, body from notice where project_id = %s and seq > %s order by seq limit 500", (pid, n)).fetchall()

        async def stream():
            nonlocal seen
            e = asyncio.Event(); hub.waiting[key].add(e); quiet = time.time()
            try:
                yield "retry: 2000\n\n"
                if seen is None:   # a new screen gets where things stand now, then only what changes
                    v = await run_in_threadpool(flow.view, cu, pid); seen = v.project["notice_seq"]; yield f"id: {seen}\nevent: progress\ndata: {json.dumps(plain(v.progress))}\n\n"
                while not hub.stop.is_set():
                    e.clear()
                    for x in await run_in_threadpool(fresh, seen): seen = x["seq"]; quiet = time.time(); yield f"id: {x['seq']}\nevent: {x['kind']}\ndata: {x['body']}\n\n"
                    try: await asyncio.wait_for(e.wait(), 3)
                    except TimeoutError: pass
                    if time.time() - quiet > 15: quiet = time.time(); yield ": still here\n\n"
            finally:
                hub.waiting[key].discard(e)
                if not hub.waiting[key]: hub.waiting.pop(key, None)
        return StreamingResponse(stream(), media_type="text/event-stream", headers={"Cache-Control": "no-store", "X-Accel-Buffering": "no", "X-Trace-Id": p["trace_id"]})

    # ---- bill and decisions

    @app.get("/api/projects/{pid}/bill")
    def bill(pid: str, who=Who): v = flow.view(who["customer_id"], pid); return answer({"lines": v.lines, "checks": v.checks})

    @app.get("/api/lines/{lid}")
    def line(lid: str, who=Who):
        cu = who["customer_id"]; v = flow.view(cu, flow.owner(cu, "line", lid)); x = next((x for x in v.lines if x.id == lid), None)
        if x is None: raise Problem(404, "not_found", "This line is no longer on the bill.")
        return answer(proof(cu, v, x, [c for c in v.checks if c.line_id == lid]))

    def proof(cu: str, v, x, checks: list) -> dict:
        figs = {i: shut(v.solved.figures[i][0]) for c in checks for i in c.figures if i in v.solved.figures}
        return {"line": x, "checks": checks, "figures": figs, "pages": {i: page_of(cu, i)[0] for i in {f.box.page_id for f in figs.values() if f.box}}}

    @app.get("/api/checks/{id}")
    def check(id: str, who=Who):
        """The proof of a check on the whole bill, in the same shape as the proof of a line."""
        cu = who["customer_id"]; v = flow.view(cu, flow.owner(cu, "check", id)); c = next((c for c in v.checks if c.id == id), None)
        if c is None: raise Problem(404, "not_found", "This check is no longer on the bill.")
        return answer(proof(cu, v, next((x for x in v.lines if x.id == c.line_id), None), [c]))

    @app.get("/api/projects/{pid}/site-plan")
    def site_plan(pid: str, who=Who):
        """Where to measure again on site: the riskiest rows, and some by chance. It never says that the work was done."""
        v = flow.view(who["customer_id"], pid); return answer(plan_site_checks(v.solved.papers, v.solved.out, seed=pid))

    @app.post("/api/lines/{lid}/decision")
    def decision(lid: str, b: Decided, who=Who): return answer(flow.decide(who, lid, b.decision, b.reason))

    # ---- questions

    def show(q):
        if q.crop_url.startswith("/api/pages/"): return q                                  # nobody knows where it stands: the whole page is the picture
        return q.model_copy(update={"crop_url": f"/api/figures/{q.figure_id}/crop?pad=0.02", "context_url": f"/api/figures/{q.figure_id}/crop?pad=0.02&row=1"})

    @app.get("/api/projects/{pid}/questions")
    def questions(pid: str, who=Who): return answer([show(q) for q in flow.view(who["customer_id"], pid).questions()])

    @app.post("/api/questions/{qid}/answer")
    def give_answer(qid: str, b: Said, who=Who):
        cu = who["customer_id"]; a = flow.answer(who, qid, b.text); ok = jobs.solve_now(cu, a["project"], a["seq"])
        if ok is None: return answer({"settled": [], "next": None, "changed_lines": [], "pending": True, "second_person": a["kind"] == "waits"}, 202)
        if not ok: raise Problem(500, "solve_failed", "Your answer is saved, but the bill could not be checked again yet.")
        out = flow.settled(cu, a, who["login"]); out["next"] = out["next"] and show(out["next"]); return answer(out)

    # ---- papers and pictures

    def page_of(cu: str, page_id: str) -> tuple[Page, dict]:
        with store.tx(cu) as c: g = c.execute("select * from page where id = %s", (page_id,)).fetchone()
        if g is None: raise Problem(404, "not_found", "There is no such page.")
        b = json.loads(g["body"]); opened = {"quality": "ok", "quality_reason": None} if b.get("quality") == "private" and g["status"] != "aside" else {}
        return Page(**{**b, **opened, "image_url": f"/api/pages/{page_id}/image", "original_url": f"/api/pages/{page_id}/image?original=1"}), g

    @app.get("/api/papers/{id}")
    def paper(id: str, who=Who):
        cu = who["customer_id"]; v = flow.view(cu, flow.owner(cu, "paper", id)); p = next((p for p in v.solved.papers if p.id == id), None)
        if p is None: raise Problem(404, "not_found", "This paper is no longer in the file.")
        return answer({**plain(closed(p)), "pages": [page_of(cu, i)[0] for i in p.page_ids]})

    @app.get("/api/pages/{id}")
    def page(id: str, who=Who):
        cu = who["customer_id"]; pg, g = page_of(cu, id); v = flow.view(cu, g["project_id"]); return answer({"page": pg, "rows": [r for p in v.solved.papers for r in closed(p).rows if r.page_id == id]})

    @app.post("/api/pages/{id}/open")
    def open_page(id: str, who=Who):
        """Reads a page that was set aside as a bank or identity paper."""
        pid = flow.open_page(who, id); jobs.start_reads(who["customer_id"], pid); return answer({"id": id, "state": "waiting"}, 202)

    @app.get("/api/pages/{id}/reading")
    def reading(id: str, who=Who):
        """How this page was read, step by step, and what every look at a figure said."""
        cu = who["customer_id"]; pg, g = page_of(cu, id)
        if g["read_key"] is None: raise Problem(409, "not_read", "This page has not been read yet.")
        return answer(story(pg, flow.reads(cu, id, g["read_key"]), flow.view(cu, g["project_id"]).solved.papers))

    def picture(im: Image.Image, fmt: str = "PNG") -> Response:
        b = io.BytesIO(); im.convert("RGB").save(b, fmt, **({"quality": 85} if fmt == "JPEG" else {})); return Response(b.getvalue(), media_type=f"image/{fmt.lower()}", headers={"Cache-Control": "private, max-age=600", "Vary": "X-Person, Authorization, Cookie"})

    @app.get("/api/pages/{id}/image")
    def image(id: str, w: int | None = Query(None, ge=50, le=6000), original: bool = False, who=Who):
        _, g = page_of(who["customer_id"], id); p = flow.blobs.path(g["original_blob" if original else "image_blob"])
        with Image.open(p) as im:
            if g["status"] == "aside":                       # covered: 24 dots along the longer side, no letter survives that
                k = 24 / max(im.size); return picture(im.convert("RGB").resize((max(1, round(im.width * k)), max(1, round(im.height * k))), Image.BOX).resize((900 * im.width // max(im.size), 900 * im.height // max(im.size)), Image.BICUBIC), "JPEG")
            if (w is None or w >= im.width) and p.suffix in (".png", ".jpg", ".webp"): return Response(p.read_bytes(), media_type=TYPES[p.suffix], headers={"Cache-Control": "private, max-age=600", "Vary": "X-Person, Authorization, Cookie"})
            w = min(w or im.width, im.width); return picture(im.resize((w, max(1, round(im.height * w / im.width)))), "JPEG")

    @app.get("/api/figures/{id}/crop")
    def crop(id: str, pad: float = Query(0.02, ge=0, le=0.5), row: bool = False, who=Who):
        cu = who["customer_id"]; v = flow.view(cu, flow.owner(cu, "figure", id)); f, r, _ = v.solved.figures.get(id, (None, None, None))
        if f is None or f.box is None: raise Problem(404, "no_box", "We don't know where on the page this figure is.")
        boxes = [x.box for x in r.figures.values() if x.box and x.box.page_id == f.box.page_id] if row and r else [f.box]
        _, g = page_of(cu, f.box.page_id)
        with Image.open(flow.blobs.path(g["image_blob"])) as im:
            a = [max(0, min(b.x0 for b in boxes) - pad) * im.width, max(0, min(b.y0 for b in boxes) - pad) * im.height, min(1, max(b.x1 for b in boxes) + pad) * im.width, min(1, max(b.y1 for b in boxes) + pad) * im.height]
            if a[2] - a[0] < 1 or a[3] - a[1] < 1: raise Problem(404, "no_box", "The box of this figure is empty.")
            return picture(im.crop([int(x) for x in a]))

    # ---- ask, what goes out, record

    @app.post("/api/projects/{pid}/ask")
    def ask(pid: str, b: Asked, who=Who): return answer(flow.ask(who["customer_id"], pid, b.question.strip()))

    def sent_out(who: dict, v, what: str) -> None:
        with records.tx(who["customer_id"]) as b: b.write(v.project["id"], who["login"], "exported", f"result {v.project['state_no']}", flow.rid, v.project["trace_id"], after=what)

    @app.get("/api/projects/{pid}/export.xlsx")
    def export(pid: str, who=Who):
        v = flow.view(who["customer_id"], pid); data = workbook(v, s.public_url); sent_out(who, v, "Excel file")
        return Response(data, media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", headers={"Content-Disposition": f'attachment; filename="milaan-{pid}.xlsx"', "Cache-Control": "no-store"})

    @app.get("/api/projects/{pid}/note")
    def note(pid: str, who=Who): return answer(make_note(flow.view(who["customer_id"], pid)))      # a look at it; nothing is sent

    @app.post("/api/projects/{pid}/note/sent")
    def note_sent(pid: str, who=Who):
        """The screen says so when the note is copied or printed. The record keeps which text it was."""
        v = flow.view(who["customer_id"], pid); n = make_note(v); sent_out(who, v, f"note to the contractor sha256:{sha(n['text'])}"); return answer(n)

    @app.get("/api/projects/{pid}/record")
    def record(pid: str, who=Who):
        flow.project(who["customer_id"], pid); ev, problem = records.events(who["customer_id"], pid); return answer({"events": ev, "sealed": problem is None, "problem": problem})

    @app.get("/api/projects/{pid}/costs")
    def costs(pid: str, who=Who): return answer(flow.costs(who["customer_id"], pid))

    # ---- spot checks

    @app.get("/api/spot-checks")
    def spots(who=Who): return answer([{"id": x["id"], "text": x["text"], "crop_url": f"/api/figures/{x['figure_id']}/crop?pad=0.02", "context_url": f"/api/figures/{x['figure_id']}/crop?pad=0.02&row=1"} for x in flow.spot_next(who)])

    @app.get("/api/spot-checks/status")
    def spot_status(who=Who): return answer(flow.spot_status(who["customer_id"]))

    @app.post("/api/spot-checks/{sid}/answer")
    def spot_answer(sid: str, b: Said, who=Who): return answer(flow.spot_answer(who, sid, b.text))

    # ---- the machine itself

    @app.get("/api/release")
    def get_release(who=Who): return answer(rel)

    @app.get("/api/quality")
    def get_quality():
        """What the tests of this release measured. Read from the file every time, so a new test run shows at once."""
        if not s.results.exists(): raise Problem(404, "not_measured", "No test results came with this copy.")
        return answer(json.loads(s.results.read_text()))

    @app.get("/api/people")
    def people():
        """Demo only: who can be chosen on this machine without signing in. With real sign-in the list is empty."""
        return answer([{k: w[k] for k in ("login", "name", "role")} for x in (s.demo_people if s.auth == "demo" else []) if (w := store.whoami(login=x))])

    @app.post("/api/session")
    def session(who=Who, r: Request = None):
        out = answer({"login": who["login"], "name": who["name"], "role": who["role"]}); opts = {"httponly": True, "samesite": "strict", "path": "/api", "secure": s.public_url.startswith("https")}
        if s.auth == "demo": out.set_cookie("milaan_person", who["login"], **opts)
        else: out.set_cookie("milaan_token", r.headers["authorization"].partition(" ")[2], max_age=12 * 3600, **opts)
        return out

    @app.delete("/api/session")
    def sign_out():
        out = Response(status_code=204)
        for name in ("milaan_token", "milaan_person"): out.delete_cookie(name, path="/api", httponly=True, samesite="strict", secure=s.public_url.startswith("https"))
        return out

    @app.get("/api/health")
    def health():
        out = {"status": "ok", "database": True, "models": [], "queue": {}, "release": rel["id"]}
        try: out["queue"] = jobs.queue_length()
        except Exception as e: log("health_database", **fault(e)); return answer({**out, "status": "down", "database": False}, 503)
        for u in s.model_urls:
            try:
                with urllib.request.urlopen(u.rstrip("/") + "/health", timeout=1.5) as r: ok = r.status == 200
            except Exception: ok = False
            out["models"].append({"name": f"model {len(out['models']) + 1}", "ok": ok})
        if not all(m["ok"] for m in out["models"]): out["status"] = "degraded"   # pages wait, screens and answers still work
        return answer(out)

    return app


# ---- command line

def serve(s: Settings, host: str, port: int, web: Path | None = None) -> None:
    import uvicorn
    app = create_app(s)
    if web: app.mount("/", StaticFiles(directory=web, html=True), name="web")
    uvicorn.run(app, host=host, port=port, access_log=False, log_level="warning", timeout_graceful_shutdown=5)


def demo(port: int, host: str, web: Path | None = None) -> None:
    """Everything on this machine: its own small Postgres, saved readings of the sample papers in place of a graphics card, two invented customers."""
    import pixeltable_pgserver as pg
    folder = Path(os.environ.get("MILAAN_DATA_DIR") or Path.home() / ".cache" / "milaan-demo").resolve(); folder.mkdir(parents=True, exist_ok=True); admin = pg.get_server(str(folder / "pg")).get_uri()
    migrate(admin)
    for cu in ("demo", "other"):
        add_customer(admin, cu, cu.title(), "shadow", Decimal(0))
        for who, name, role in (("clerk", "Clerk", "clerk"), ("clerk2", "Second clerk", "clerk"), ("engineer", "Engineer", "engineer")): add_person(admin, cu, f"{who}@{cu}", name, role)
    given = {k: v for k, v in os.environ.items() if k.startswith("MILAAN_")}
    s = Settings.from_env({"MILAAN_DB_URL": admin.replace("postgres:@", "milaan_app:@"), "MILAAN_ENGINE": "milaan.saved_engine:SavedEngine", "MILAAN_AUTH": "demo", "MILAAN_EXECUTOR_ID": "demo", "MILAAN_DATA_DIR": str(folder), "MILAAN_SEAL_FILE": str(folder / "seals.jsonl"), "MILAAN_PUBLIC_URL": f"http://localhost:{port}", **given})
    web = web or next((w for w in (releases.HERE.parent / "web" / "dist",) if (w / "index.html").exists()), None)
    print(f"Milaan runs on http://{host}:{port}{'' if web else '/api'}  people: clerk@demo, clerk2@demo, engineer@demo  data: {folder}", file=sys.stderr); serve(s, host, port, web)


def main(argv: list[str] | None = None) -> None:
    a = argparse.ArgumentParser(prog="milaan"); sub = a.add_subparsers(dest="do", required=True)
    for name, text in (("serve", "run the server (MILAAN_ROLE=api, worker or all)"), ("demo", "try everything on this machine, without a graphics card")):
        p = sub.add_parser(name, help=text); p.add_argument("--host", default="127.0.0.1"); p.add_argument("--port", type=int, default=8000)
        p.add_argument("--web", type=Path, help="folder with the built screens")
    sub.add_parser("migrate", help="make the roles and tables (MILAAN_ADMIN_URL, MILAAN_APP_PASSWORD)")
    p = sub.add_parser("customer", help="add a customer, or change its mode and limit"); p.add_argument("id"); p.add_argument("--name"); p.add_argument("--mode", choices=["shadow", "live"]); p.add_argument("--cap", type=Decimal); p.add_argument("--auto-accept", choices=["on", "off"]); p.add_argument("--who", default="admin"); p.add_argument("--why", default="changed by the administrator")
    p = sub.add_parser("person", help="add a person; prints the token once"); p.add_argument("login"); p.add_argument("--customer", required=True); p.add_argument("--name", required=True); p.add_argument("--role", choices=["clerk", "engineer"], required=True)
    p = sub.add_parser("release", help="number the running code, rules and weights"); p.add_argument("--note", default="")
    sub.add_parser("queue", help="how many jobs are waiting or running (used to stop the GPU machine when idle)")
    p = sub.add_parser("demo-files", help="write the invented papers of the fake engine to a folder"); p.add_argument("folder", type=Path)
    o = a.parse_args(argv)
    if o.do == "demo": return demo(o.port, o.host, o.web)
    if o.do == "demo-files":
        from .fake_engine import PACKS, demo_files
        for pack in PACKS:
            for name, data in demo_files(pack): (o.folder / pack).mkdir(parents=True, exist_ok=True); (o.folder / pack / name).write_bytes(data)
        return print(o.folder)
    s = settings()
    if o.do == "serve":
        if s.auth == "demo" and o.host not in ("127.0.0.1", "localhost", "::1"): raise SystemExit("MILAAN_AUTH=demo believes anybody. It only runs on 127.0.0.1. Use MILAAN_AUTH=token.")
        return serve(s, o.host, o.port, o.web)
    if o.do == "migrate": migrate(s.admin_url, s.app_password); return print("The database is ready.")
    if o.do == "release": return releases.main(["--note", o.note])
    if o.do == "person":
        token = secrets.token_urlsafe(32); add_person(s.admin_url, o.customer, o.login, o.name, o.role, token); return print(token)
    if o.do == "queue":
        with psycopg.connect(s.db_url) as c: return print(c.execute("select count(*) from dbos.workflow_status where status in ('ENQUEUED','PENDING','DELAYED')").fetchone()[0])
    if o.do == "customer":
        if s.admin_url: add_customer(s.admin_url, o.id, o.name or o.id, s.mode, s.auto_cap)
        change = {k: v for k, v in (("mode", o.mode), ("auto_cap", o.cap), ("auto_accept", o.auto_accept and o.auto_accept == "on")) if v is not None}
        if change:
            store = Store(s.db_url, 2); eng = s.load_engine(); f = Flow(s, store, Records(store, Outside(s.seal_file)), Blobs(s.blobs, s.data_dir), eng, releases.current(eng, s)); print(json.dumps(plain(f.set_rules(o.id, o.who, o.why, **change)))); store.close()


if __name__ == "__main__": main()
