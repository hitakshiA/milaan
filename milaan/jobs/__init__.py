"""The job runner: DBOS on the same Postgres. Jobs are small and hold ids only. Our own tables say what is left to do; a job that vanishes is simply started again.

Lanes: urgent and bulk each have their own places, so a big file can never fill the places kept for an urgent page.
New code: a job keeps the version it was started with. When no live process of that version is left, the job is dropped and started again on the new code. Nothing is paid twice, because every finished step is found by its key.
"""
from __future__ import annotations
import threading, time
from datetime import datetime, timezone
import psycopg
from dbos import DBOS, SetWorkflowID
from dbos._error import DBOSMaxStepRetriesExceeded
from ..settings import Settings
from ..store import alchemy, sha
from ..store.watch import fault, log
from .flow import Flow
from .policy import Problem

LIVE = ("ENQUEUED", "PENDING", "DELAYED")
FLOW: Flow
QUEUES: dict = {}
SOLVE = "solve"
LEFT_BEHIND = 3.0     # seconds without a job before saved work counts as left behind


class StepFailed(Exception):
    """Carries where it broke, never the message: messages can quote a page, and DBOS stores errors."""


def _safe(name: str, work, **ids):
    try: return work()
    except Exception as e:
        f = fault(e); log("step_failed", step=name, **f, **ids)
        raise StepFailed(f"{name}: {f['error']} at {f['where']}") from None


def _tries(s: Settings, n: int) -> dict:
    return {"retries_allowed": True, "max_attempts": n, "interval_seconds": s.retry_seconds, "backoff_rate": 2.0, "max_interval_seconds": 60.0}


# ---- jobs

@DBOS.workflow(name="prepare_file")
def prepare_file(customer: str, project: str, file: str) -> None:
    s = FLOW.s
    try: pages = DBOS.run_step(_tries(s, 3) | {"name": "prepare"}, lambda: _safe("prepare", lambda: FLOW.prepare(customer, project, file), project=project, file=file))
    except DBOSMaxStepRetriesExceeded:
        seq = DBOS.run_step({"name": "file_failed"}, lambda: FLOW.file_failed(customer, project, file)); pages = []
        if seq: start_solve(customer, project, seq)
    if pages: start_reads(customer, project)
    elif seq := DBOS.run_step({"name": "nothing_to_read"}, lambda: FLOW.ready(customer, file)): start_solve(customer, project, seq)


@DBOS.workflow(name="read_page")
def read_page(customer: str, project: str, page: str) -> None:
    key, problem = None, None
    try: key = DBOS.run_step(_tries(FLOW.s, FLOW.s.read_tries) | {"name": "read"}, lambda: _safe("read", lambda: FLOW.read(customer, project, page), project=project, page=page))
    except DBOSMaxStepRetriesExceeded: problem = "A page could not be read, even after several tries. Add its file again to try once more."
    seq = DBOS.run_step({"name": "mark"}, lambda: FLOW.mark(customer, project, page, key, problem))
    if seq: start_solve(customer, project, seq)


@DBOS.workflow(name="solve_project")
def solve_project(customer: str, project: str) -> bool:
    try:
        t = _tries(FLOW.s, 3)
        def step(name, work): return DBOS.run_step(t | {"name": name}, lambda: _safe(name, work, project=project))
        snap = step("snapshot", lambda: FLOW.snapshot(customer, project))
        papers = step("assemble", lambda: FLOW.assemble(customer, project, snap["key"]))
        check = step("check", lambda: FLOW.check(customer, project, papers))
        questions = step("questions", lambda: FLOW.ask_people(customer, project, papers, check))
        step("publish", lambda: FLOW.publish(customer, project, snap["seq"], papers, check, questions))
        return True
    except DBOSMaxStepRetriesExceeded:
        DBOS.run_step({"name": "solve_failed"}, lambda: tell(customer, project, "The bill could not be checked. Nothing is lost. It is tried again after the next change.")); return False


def tell(customer: str, project: str, text: str) -> None:
    from ..store import notice
    with FLOW.store.tx(customer) as c: notice(c, customer, project, "problem", {"text": text})


# ---- starting jobs. The id names the work, so starting twice is the same as starting once. Called from a job or from outside, never from a step: DBOS forbids it

def _start(queue: str, wid: str, job, *args) -> None:
    with SetWorkflowID(wid): QUEUES[queue].enqueue(job, *args)


def file_id(f: dict) -> str: return f"prepare:{f['id']}:{f['tries']}"
def page_id(g: dict) -> str: return f"read:{g['id']}:{g['tries']}"
def solve_id(project: str, seq: int) -> str: return f"solve:{project}:{seq}:{FLOW.release['hash'][:8]}"


def start_files(customer: str, project: str) -> None:
    for f in FLOW.waiting(customer, project)[0]: _start(f"prepare-{f['lane']}", customer + "/" + file_id(f), prepare_file, customer, project, f["id"])


def start_reads(customer: str, project: str) -> None:
    for g in DBOS.run_step({"name": "left_to_read"}, lambda: FLOW.waiting(customer, project)[1]): _start(f"read-{g['lane']}", customer + "/" + page_id(g), read_page, customer, project, g["id"])


def start_solve(customer: str, project: str, seq: int) -> str:
    wid = customer + "/" + solve_id(project, seq); _start(SOLVE, wid, solve_project, customer, project); return wid


def solve_now(customer: str, project: str, seq: int, wait: float = 60.0) -> bool | None:
    """Solves and waits. None: it takes longer than we want to hold the request."""
    wid = start_solve(customer, project, seq); end = time.time() + wait; pause = 0.02
    while time.time() < end:
        w = DBOS.list_workflows(workflow_ids=[wid], load_input=False)
        if w and w[0].status not in LIVE: return w[0].status == "SUCCESS" and bool(w[0].output)
        time.sleep(pause); pause = min(pause * 1.4, 0.25)
    return None


def reading_now(customer: str, pages: list[dict]) -> set[str]:
    """The pages a model is looking at this moment. Waiting in the queue does not count."""
    ids = {customer + "/" + page_id(g): g["id"] for g in pages}
    if not ids: return set()
    with FLOW.store.pool.connection() as c: return {ids[r["i"]] for r in c.execute("select workflow_uuid i from dbos.workflow_status where status = 'PENDING' and workflow_uuid = any(%s)", (list(ids),))}


def reading() -> dict:
    """Can papers be read right now? Processes that read, how long the oldest page has waited, and when the last one was finished. Each reading process holds one connection under its name, so a dead one is gone from here at once."""
    with FLOW.store.pool.connection() as c:
        r = c.execute("select (select count(*) from pg_stat_activity where datname = current_database() and (application_name like 'milaan:worker:%%' or application_name like 'milaan:all:%%')) readers, "
                      "(select min(created_at) from dbos.workflow_status where name = 'read_page' and status in ('ENQUEUED','PENDING','DELAYED')) oldest, (select max(updated_at) from dbos.workflow_status where name = 'read_page' and status = 'SUCCESS') latest").fetchone()
    return {"readers": r["readers"], "waiting_seconds": r["oldest"] and max(0, round(time.time() - r["oldest"] / 1000)), "last_read": r["latest"] and datetime.fromtimestamp(r["latest"] / 1000, timezone.utc).isoformat()}


def queue_length() -> dict[str, int]:
    out = {q: 0 for q in QUEUES}
    with FLOW.store.pool.connection() as c:
        for r in c.execute("select queue_name q, count(*) n from dbos.workflow_status where status in ('ENQUEUED','PENDING','DELAYED') and queue_name is not null group by 1"): out[r["q"]] = r["n"]
    return out


# ---- staying alive: who is running, and whose jobs need a new home

class Alive:
    """A lock in Postgres for this process and its version. It goes away by itself when the process dies."""
    def __init__(self, url: str, executor: str, role: str = "all"): self.url, self.executor, self.role, self.c, self.unowned = url, executor, role, None, {}

    @staticmethod
    def _key(kind: str, name: str) -> int: return int(sha(f"milaan/{kind}/{name}")[:15], 16)

    def hold(self, version: str, wait: float = 30.0) -> None:
        end = time.time() + wait
        c = psycopg.connect(self.url, autocommit=True, keepalives_idle=10, application_name=f"milaan:{self.role}:{self.executor}"[:60])
        while not c.execute("select pg_try_advisory_lock(%s)", (self._key("executor", self.executor),)).fetchone()[0]:
            if time.time() > end: c.close(); raise SystemExit(f"Another running process already has the name '{self.executor}'. Give each one its own MILAAN_EXECUTOR_ID.")
            time.sleep(0.3)
        c.execute("select pg_advisory_lock_shared(%s)", (self._key("version", version),)); self.c = c; self.version = version

    def dead(self, kind: str, name: str) -> bool:
        k = self._key(kind, name)
        if self.c.execute("select pg_try_advisory_lock(%s)", (k,)).fetchone()[0]: self.c.execute("select pg_advisory_unlock(%s)", (k,)); return True
        return False

    def check(self) -> None:
        try: self.c.execute("select 1")
        except psycopg.Error: self.hold(self.version)

    def close(self) -> None:
        if self.c: self.c.close()


def sweep(alive: Alive) -> None:
    """Finds jobs whose process is gone and work that has no job. Work counts as left behind only when no live job of any version is still busy with its file or its bill, and when it has had no job for a few seconds: a file that was just saved gets its job a moment later. Only the work that was left behind is started, never the rest of its bill: another server may be handing that out at this moment."""
    alive.check(); me, version = alive.executor, alive.version
    jobs = DBOS.list_workflows(status=list(LIVE), load_input=False, load_output=False)
    gone = {v for v in {w.app_version for w in jobs} if v and v != version and alive.dead("version", v)}
    old = [w.workflow_id for w in jobs if w.app_version in gone]
    if old: DBOS.delete_workflows(old); log("old_jobs_taken_over", adopted=len(old), version=version)
    lost = {w.executor_id for w in jobs if w.status == "PENDING" and w.app_version == version and w.executor_id and w.executor_id != me and alive.dead("executor", w.executor_id)}
    if lost: DBOS.recover_workflows(sorted(lost)); log("lost_jobs_taken_over", recovered=len(lost), version=version)
    before, alive.unowned, now = alive.unowned, {}, time.time()
    for customer in FLOW.store.customers():
        files, pages, solve = FLOW.waiting(customer)
        if not (files or pages or solve): continue
        busy = {i.removeprefix(customer + "/").rsplit(":", 1)[0] for i in (w.workflow_id for w in DBOS.list_workflows(status=list(LIVE), load_input=False, load_output=False)) if i.startswith(customer + "/")}      # asked after waiting(): a job that ended before this has already made the next ones
        pages = [g for g in pages if f"prepare:{g['file_id']}" not in busy]; solve = [p for p in solve if not any(b.startswith(f"solve:{p['project_id']}:") for b in busy)]
        want = {customer + "/" + file_id(f): (f"prepare-{f['lane']}", prepare_file, f["project_id"], f["id"]) for f in files} | {customer + "/" + page_id(g): (f"read-{g['lane']}", read_page, g["project_id"], g["id"]) for g in pages} | {customer + "/" + solve_id(p["project_id"], p["input_seq"]): (SOLVE, solve_project, p["project_id"]) for p in solve}
        if not want: continue
        have = {w.workflow_id: w.status for w in DBOS.list_workflows(workflow_ids=list(want), load_input=False, load_output=False)}
        broken = [i for i, st in have.items() if st not in LIVE and not i.split("/", 1)[1].startswith("solve:")]   # ended, yet the work is still marked as open
        if broken: files, pages, _ = FLOW.waiting(customer); left = {customer + "/" + i for i in [*map(file_id, files), *map(page_id, pages)]}; broken = [i for i in broken if i in left]     # asked once more: a job that ended a moment ago has done its work
        if broken: DBOS.delete_workflows(broken)
        for wid, (queue, job, *what) in want.items():
            if wid in have and wid not in broken: continue
            if wid not in broken and now - before.get(wid, now) < LEFT_BEHIND: alive.unowned[wid] = before.get(wid, now); continue
            _start(queue, wid, job, customer, *what)


class Runner:
    def __init__(self, flow: Flow):
        global FLOW
        FLOW = flow; s = flow.s; self.stop_event = threading.Event(); self.alive = Alive(s.db_url, s.executor_id, s.role)
        cfg = {"name": "milaan", "system_database_url": alchemy(s.db_url), "executor_id": s.executor_id, "run_migrations": False, "log_level": "ERROR", "enable_otlp": False, "sys_db_pool_size": 12}
        self.version = cfg["application_version"] = s.jobs_version or f"{DBOS_version()}-{sha(s.engine)[:6]}"   # two servers with different readers on one database leave each other's jobs alone
        DBOS(config=cfg)
        if s.role == "api": DBOS.listen_queues([SOLVE])
        self.alive.hold(self.version)   # before launch: from here on nobody takes this version's jobs away
        DBOS.launch()
        limits = {"prepare-urgent": 1, "prepare-bulk": s.prepare_bulk, "read-urgent": s.read_urgent, "read-bulk": s.read_bulk, SOLVE: 4}
        for name, n in limits.items():
            if n < 1: raise SystemExit(f"The queue {name} needs at least one place.")
            QUEUES[name] = DBOS.register_queue(name, global_concurrency=n, polling_interval_sec=s.poll_seconds)
        flow.records.catch_up()
        self.thread = threading.Thread(target=self._loop, daemon=True, name="milaan-sweep"); self.thread.start()
        log("started", role=s.role, version=self.version, executor=s.executor_id, release=flow.rid, engine=s.engine)

    def _loop(self) -> None:
        while not self.stop_event.is_set():
            try: sweep(self.alive)
            except Exception as e: log("sweep_failed", **fault(e))
            self.stop_event.wait(min(FLOW.s.sweep_seconds, 2.0) if self.alive.unowned else FLOW.s.sweep_seconds)

    def close(self) -> None:
        self.stop_event.set(); self.thread.join(5); DBOS.destroy(workflow_completion_timeout_sec=10); self.alive.close()


def DBOS_version() -> str:
    """The hash DBOS itself makes from the source of the jobs above: it changes when a job changes shape, and only then."""
    from dbos._dbos import _get_or_create_dbos_registry
    return _get_or_create_dbos_registry().compute_app_version("milaan")
