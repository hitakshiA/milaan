"""The process is really killed, new code is really started, and the pages are counted."""
import collections, re, time
from conftest import until
from milaan.fake_engine import demo_files, story

WANT = sum(len(p) for s, pages in story().items() if s not in ("rate-contract", "lorry-receipts", "freight-bill") for p in pages)   # model calls for the whole file


def sent(p) -> collections.Counter: return collections.Counter(tuple(x.split()[1:3]) for x in p.calls())
def shows(p, pid): return {k: v["result"] for k, v in p.as_("clerk@demo").lines(pid).items()}


def test_killed_in_the_middle_loses_nothing(proc):
    p = proc(FAKE_SECONDS="0.05", READ_BULK="6").start(); c = p.as_("clerk@demo"); pid = c.project(); c.add(pid, demo_files()); until(lambda: len(p.calls()) >= WANT // 2, every=0.01); p.kill(); before = len(p.calls())
    p.start(); c = p.as_("clerk@demo"); c.done(pid); n = sent(p); twice = sum(v - 1 for v in n.values())
    print(f"killed after {before} of {WANT} model calls; lost {WANT - len(n)}, sent twice {twice}"); assert before < WANT and len(n) == WANT and twice <= 6   # at most the calls in flight
    assert shows(p, pid)["9"] == "pass" and len(c.get(f"/projects/{pid}")["papers"]) == 11 and c.get(f"/projects/{pid}/record")["sealed"]
    reads = [e["about"] for e in c.get(f"/projects/{pid}/record")["events"] if e["what"] == "read"]; assert len(reads) == len(set(reads)) == 26


def test_killed_again_and_again(proc):
    p = proc(FAKE_SECONDS="0.03", READ_BULK="6").start(); c = p.as_("clerk@demo"); pid = c.project(); c.add(pid, demo_files())
    for _ in range(4): time.sleep(0.7); p.kill(); p.start()
    c.done(pid); n = sent(p); print("sent twice after 4 kills:", sum(v - 1 for v in n.values())); assert len(n) == WANT and sum(v - 1 for v in n.values()) <= 24 and p.sql("select 1 from dbos.workflow_status where status = 'ERROR'") == []
    until(lambda: p.sql("select 1 from dbos.workflow_status where status = 'PENDING'") == [])      # the last job writes its own end a moment after its result can be seen


def test_killed_right_after_an_answer(proc):
    p = proc(FAKE_SECONDS="0.001").start(code="import milaan.fake_engine as f, time\nold = f.FakeEngine.assemble\ndef slow(self, i, k, pages, reads, answers):\n    if answers: time.sleep(5)\n    return old(self, i, k, pages, reads, answers)\nf.FakeEngine.assemble = slow")
    c = p.as_("clerk@demo"); pid = c.full(); q = next(q for q in c.get(f"/projects/{pid}/questions") if q["options"])
    import httpx, threading
    def go():
        try: c.http.post(f"/questions/{q['id']}/answer", json={"text": "0.10"})
        except httpx.HTTPError: pass   # the server dies on us
    t = threading.Thread(target=go); t.start(); until(lambda: p.sql("select 1 from answer")); time.sleep(0.5); p.kill(); t.join(); p.start(); c = p.as_("clerk@demo"); until(lambda: c.lines(pid)["2"]["result"] == "pass")
    assert p.sql("select count(distinct (who, text)), count(*) = count(distinct figure_id) from answer") == [(1, True)]


def next_version(folder):
    """A changed copy of the package, as a real deploy brings it: read_page gets one more step, in front."""
    import shutil; from pathlib import Path; import milaan
    shutil.copytree(Path(milaan.__file__ or milaan.__path__[0]).parent if milaan.__file__ else Path(list(milaan.__path__)[0]), folder / "milaan", ignore=shutil.ignore_patterns("__pycache__")); f = folder / "milaan" / "jobs" / "__init__.py"; t = f.read_text()
    old = "    key, problem = None, None\n"; assert t.count(old) == 1; f.write_text(t.replace(old, old + "    DBOS.run_step({'name': 'look_first'}, lambda: None)\n")); return folder


def test_new_code_in_the_middle_of_a_job(proc, tmp_path):
    """The new version has another shape and another process name, as after a real deploy. Nothing may be stranded."""
    p = proc(FAKE_SECONDS="0.1", READ_BULK="6").start(); c = p.as_("clerk@demo"); pid = c.project(); c.add(pid, demo_files()); until(lambda: len(p.calls()) >= WANT // 4, every=0.01); p.kill()
    left = p.sql("select application_version, count(*) from dbos.workflow_status where status in ('ENQUEUED','PENDING') group by 1"); assert len(left) == 1 and left[0][1] > 2      # something was really left behind
    p.start(EXECUTOR_ID="two", source=next_version(tmp_path / "new")); c.done(pid); now = p.sql("select distinct application_version from dbos.workflow_status where status = 'SUCCESS'"); assert len(now) == 2, "the two versions must differ, or this test shows nothing"
    n = sent(p); print("new code: lost", WANT - len(n), "sent twice", sum(v - 1 for v in n.values())); assert len(n) == WANT and sum(v - 1 for v in n.values()) <= 6 and "old_jobs_taken_over" in (p.folder / "server.log").read_text()
    assert p.sql("select count(*) from dbos.workflow_status where status in ('ENQUEUED','PENDING')") == [(0,)]


def test_old_and_new_code_side_by_side(proc, tmp_path):
    """A rolling deploy: the new process leaves the old one's jobs alone while it lives, and takes them when it is gone. The old one reads slowly, so it still has work when the new one is up, on a slow machine too."""
    from conftest import Proc
    p = proc(FAKE_SECONDS="0.6", READ_BULK="4").start(); c = p.as_("clerk@demo"); pid = c.project(); c.add(pid, demo_files()); until(lambda: len(p.calls()) >= 20, every=0.01)
    (tmp_path / "b").mkdir(); q = Proc(p.admin, p.app_url, tmp_path / "b", DATA_DIR=p.folder, FAKE_SECONDS="0.2", READ_BULK="4", EXECUTOR_ID="two").start(source=next_version(tmp_path / "new"))
    try:
        time.sleep(2.5); assert "taken_over" not in (tmp_path / "b" / "server.log").read_text() and p.sql("select count(*) from dbos.workflow_status where status = 'PENDING'")[0][0]; p.kill(); q.as_("clerk@demo").done(pid); n = sent(p) + sent(q); print("side by side: old sent", sum(sent(p).values()), "new sent", sum(sent(q).values())); assert sent(q) and len(n) == WANT and sum(v - 1 for v in n.values()) <= 4
    finally: q.kill()


def test_one_of_two_equal_processes_dies(proc, tmp_path):
    from conftest import Proc
    p = proc(FAKE_SECONDS="0.05", READ_BULK="4").start(); (tmp_path / "b").mkdir(); q = Proc(p.admin, p.app_url, tmp_path / "b", DATA_DIR=p.folder, FAKE_SECONDS="0.05", READ_BULK="4", EXECUTOR_ID="two").start(); c = p.as_("clerk@demo"); pid = c.project(); c.add(pid, demo_files())
    try: until(lambda: len(p.calls()) >= 20, every=0.01); p.kill(); q.as_("clerk@demo").done(pid, 30); n = sent(p) + sent(q); assert len(n) == WANT and sum(v - 1 for v in n.values()) <= 4
    finally: q.kill()


def test_a_server_with_another_reader_leaves_the_pages_alone(proc, tmp_path):
    """Two servers on one database with different readers, for example a test server someone forgot: the pages go to the one that took the file in, also those that are saved but have no job yet."""
    from conftest import Proc
    p = proc(FAKE_SECONDS="0.05", READ_BULK="2").start(); (tmp_path / "b").mkdir(); q = Proc(p.admin, p.app_url, tmp_path / "b", DATA_DIR=p.folder, READ_BULK="8", EXECUTOR_ID="two", ENGINE="milaan.fake_engine:FakeEngine").start()
    try: c = p.as_("clerk@demo"); pid = c.project(); c.add(pid, demo_files()); c.done(pid); assert not sent(q) and len(sent(p)) == WANT
    finally: q.kill()


def test_only_work_left_behind_is_started(monkeypatch):
    """Three pages are open when a server looks round. The job of one ends at that moment, the job of the second broke, and another server has just saved the third and is about to give it a job. Only the second one is started here."""
    from types import SimpleNamespace as New
    from milaan import jobs
    page = lambda id: {"id": id, "project_id": "p", "file_id": "file_" + id, "lane": "bulk", "tries": 0}; ended, broken, fresh = map(page, ("ended", "broken", "fresh")); have = {"demo/read:ended:0": "SUCCESS", "demo/read:broken:0": "ERROR"}; asked, started, dropped = [], [], []
    monkeypatch.setattr(jobs, "FLOW", New(store=New(customers=lambda: ["demo"]), waiting=lambda customer: ([], asked.pop(0), [])), raising=False)
    monkeypatch.setattr(jobs, "DBOS", New(list_workflows=lambda workflow_ids=(), **_: [New(workflow_id=i, status=have[i]) for i in workflow_ids if i in have], delete_workflows=dropped.extend)); monkeypatch.setattr(jobs, "_start", lambda queue, wid, job, *what: started.append((queue, wid, what)))
    me = New(check=lambda: None, executor="two", version="v", unowned={}); asked[:] = [[ended, broken], [broken, fresh]]; jobs.sweep(me); assert dropped == ["demo/read:broken:0"] and started == [("read-bulk", "demo/read:broken:0", ("demo", "p", "broken"))]
    started.clear(); asked[:] = [[fresh]]; jobs.sweep(me); assert not started and list(me.unowned) == ["demo/read:fresh:0"]                        # a moment without a job is normal
    me.unowned["demo/read:fresh:0"] -= jobs.LEFT_BEHIND; asked[:] = [[fresh]]; jobs.sweep(me); assert [w for _, w, _ in started] == ["demo/read:fresh:0"] and not me.unowned      # a few seconds are not


def test_same_name_twice_is_refused(proc):
    import pytest
    p = proc().start()
    import subprocess, sys, os
    env = {**{k: v for k, v in os.environ.items() if not k.startswith("MILAAN_")}, "MILAAN_DB_URL": p.app_url}
    r = subprocess.run([sys.executable, "-c", "from milaan.jobs import Alive; import os; Alive(os.environ['MILAAN_DB_URL'], 'one').hold('v', wait=1)"], env=env, capture_output=True, text=True); assert r.returncode != 0 and "already has the name 'one'" in r.stderr


def test_urgent_page_does_not_wait_behind_a_big_file(proc):
    """Bulk alone would take about 20 s here. The urgent page has its own places."""
    p = proc(FAKE_SECONDS="0.25", READ_BULK="4", READ_URGENT="2").start(); c = p.as_("clerk@demo"); big = c.project(); c.add(big, demo_files()); until(lambda: len(p.calls()) > 10)
    small = c.project(); t = time.time(); c.add(small, [f for f in demo_files() if f[0] == "ra-2.pdf"], lane="urgent"); c.done(small); took = time.time() - t; g = c.get(f"/projects/{big}")["progress"]
    print(f"urgent bill solved after {took:.1f} s while the big file was at {g['done']} of {g['total']}"); assert took < 6 and g["done"] < g["total"]
    at = sorted(float(x.split()[3]) for x in p.calls() if x.startswith("bulk")); most = max(sum(1 for y in at if x <= y < x + 0.24) for x in at); assert most <= 4, "more bulk pages at once than allowed"


def test_urgent_page_moves_an_unfinished_file_to_the_fast_lane(proc):
    p = proc(FAKE_SECONDS="0.2", READ_BULK="1", READ_URGENT="4").start(); c = p.as_("clerk@demo"); pid = c.project(); f = demo_files(); c.add(pid, f); until(lambda: len(p.calls()) > 3); c.add(pid, [x for x in f if x[0] == "ra-3.pdf"], lane="urgent")
    until(lambda: any(x.startswith("urgent") and "ra-3" in x for x in p.calls()), 30); assert sum(1 for x in p.calls() if x.startswith("bulk")) < WANT / 2


def test_a_file_made_urgent_while_its_pages_are_made(proc):
    """The pages come out a moment after the clerk sent the file again as urgent. They go to the fast lane too."""
    p = proc(FAKE_SECONDS="0.01").start(code="import milaan.fake_engine as f, time\nold = f.FakeEngine.prepare\ndef slow(self, *a):\n    made = list(old(self, *a)); time.sleep(2); return made\nf.FakeEngine.prepare = slow")
    c = p.as_("clerk@demo"); pid = c.project(); one = [x for x in demo_files() if x[0] == "ra-3.pdf"]; c.add(pid, one); until(lambda: p.sql("select 1 from dbos.workflow_status where name = 'prepare_file' and status = 'PENDING'")); assert not p.sql("select 1 from page")
    c.add(pid, one, lane="urgent"); c.done(pid); assert p.calls() and all(x.startswith("urgent") for x in p.calls())


def test_api_process_does_not_read(proc, tmp_path):
    """On AWS the small web box runs with role api; reading waits for the GPU machine."""
    from conftest import Proc
    p = proc(ROLE="api").start(); c = p.as_("clerk@demo"); pid = c.project(); c.add(pid, demo_files()); time.sleep(2); assert p.calls() == [] and c.get("/health")["queue"]["prepare-bulk"] == 11
    (tmp_path / "w").mkdir(); w = Proc(p.admin, p.app_url, p.folder, ROLE="worker", EXECUTOR_ID="gpu").start()
    try: c.done(pid); q = next(q for q in c.get(f"/projects/{pid}/questions") if q["options"]); assert c.post(f"/questions/{q['id']}/answer", {"text": "0.10"})["changed_lines"]
    finally: w.kill()


def test_a_result_published_while_a_bill_is_looked_at_does_not_call_the_old_one_done():
    """Seen in a test run: the bill was read before a result was published and its progress after it, so the bill said "done" and had no papers."""
    from milaan.jobs.flow import Flow
    class Now:                                                                             # the database as it is a moment later: everything read and solved
        def execute(self, sql, args): self.sql = sql; return self
        def fetchone(self): return {"input_seq": 3, "solved_seq": 3} if "from project" in self.sql else {"total": 43, "done": 43}
    assert Flow._progress(Now(), "p", {"input_seq": 3, "solved_seq": 2}).stage == "solve" and Flow._progress(Now(), "p").stage == "done"
