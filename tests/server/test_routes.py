"""Every route of docs/API.md, with the shapes of types.py."""
import io, json, re
from decimal import Decimal
from pathlib import Path
import pytest
from openpyxl import load_workbook
from PIL import Image
from conftest import until
from milaan.fake_engine import demo_files
from milaan.types import Answer, BillLine, Check, Event, Figure, Page, Paper, Project, Quality, Question, Row

DOC = Path(__file__).parents[2] / "docs" / "API.md"


def no_floats(x, path=""):
    """Money and quantities must be strings. Only shares of the page and probabilities may be floats."""
    if isinstance(x, dict):
        for k, v in x.items(): no_floats(v, f"{path}.{k}")
    elif isinstance(x, list): [no_floats(v, path) for v in x]
    elif isinstance(x, float): assert path.rsplit(".", 1)[-1] in ("x0", "y0", "x1", "y1", "p"), path


def test_document_and_server_say_the_same(server):
    """No route without a line in docs/API.md, no line without a route."""
    bare = lambda p: re.sub(r"{\w+}", "{}", p.split("?")[0])
    have = {(m, bare(r.path)) for r in server.app.routes if hasattr(r, "methods") and r.path.startswith("/api/") for m in r.methods - {"HEAD", "OPTIONS"}}
    told = {(m, "/api" + bare(p)) for m, p in re.findall(r"^\| `(GET|POST|DELETE) (/[^ `]+)", DOC.read_text(), re.M)}
    assert told == have, {"not in the document": sorted(have - told), "no such route": sorted(told - have)}


def test_quality(clerk):
    if not (DOC.parents[1] / "results" / "quality.json").exists(): pytest.skip("results/build.py has not run on this machine")
    Quality(**clerk.get("/quality"))


def test_projects(clerk, ward):
    p = clerk.get(f"/projects/{ward}"); Project(**p); no_floats(p)
    assert p["progress"] == {"stage": "done", "done": 26, "total": 26} and len(p["papers"]) == 11 and all(c["state"] == "present" for c in p["checklist"])
    row = next(x for x in clerk.get("/projects") if x["id"] == ward); assert set(row) == {"id", "name", "pack", "claimed", "payable", "held", "held_by_person", "waiting", "waiting_paper", "unsure", "unsure_lines", "progress", "questions", "undecided", "draft", "open_points", "cover", "pages", "lines", "at", "done_at", "gone_at"} and row["questions"] == len(clerk.get(f"/projects/{ward}/questions")) and row["pages"] == 26
    assert row["claimed"] == "1036562.86" and Decimal(row["claimed"]) == Decimal(row["payable"]) + Decimal(row["held"]) + Decimal(row["waiting"])


def test_bill_finds_the_planted_mistakes(clerk, ward):
    b = clerk.get(f"/projects/{ward}/bill"); no_floats(b); [BillLine(**x) for x in b["lines"]]; [Check(**x) for x in b["checks"]]
    got = {x["item_no"]: x["result"] for x in b["lines"]}
    assert got == {"1": "hold", "2": "ask", "3": "hold", "4": "hold", "5": "pass", "6": "hold", "7": "hold", "8": "hold", "9": "pass", "10": "hold"}


def test_line_with_proof(clerk, ward):
    lid = clerk.lines(ward)["1"]["id"]; x = clerk.get(f"/lines/{lid}"); no_floats(x); BillLine(**x["line"]); [Check(**c) for c in x["checks"]]; [Figure(**f) for f in x["figures"].values()]; [Page(**p) for p in x["pages"].values()]
    assert {f["box"]["page_id"] for f in x["figures"].values()} == set(x["pages"]) and all(i in x["figures"] for c in x["checks"] for i in c["figures"])


def test_paper_page_and_pictures(clerk, ward):
    mb = next(p for p in clerk.get(f"/projects/{ward}")["papers"] if p["kind"] == "measurement_book"); paper = clerk.get(f"/papers/{mb['id']}"); Paper(**{k: v for k, v in paper.items() if k != "pages"}); assert len(paper["pages"]) == 12
    pid = paper["page_ids"][3]; page = clerk.get(f"/pages/{pid}"); Page(**page["page"]); [Row(**r) for r in page["rows"]]; assert len(page["rows"]) == 4 and page["page"]["marks"][0]["kind"] == "stamp" and "/tmp" not in json.dumps(page)
    full = Image.open(io.BytesIO(clerk.get(page["page"]["image_url"].removeprefix("/api")).content)); small = Image.open(io.BytesIO(clerk.get(f"/pages/{pid}/image?w=300").content)); assert full.width == page["page"]["width"] and small.width == 300
    assert Image.open(io.BytesIO(clerk.get(page["page"]["original_url"].removeprefix("/api")).content)).size == full.size
    f = page["rows"][0]["figures"]["length"]; crop = Image.open(io.BytesIO(clerk.get(f"/figures/{f['id']}/crop?pad=0").content)); wide = Image.open(io.BytesIO(clerk.get(f"/figures/{f['id']}/crop?row=1").content))
    assert crop.width < 220 and wide.width > 700 and crop.convert("L").getextrema()[0] < 110   # there is ink in it
    clerk.get(f"/pages/{pid}/image?w=9999999", 422); clerk.get("/figures/none/crop", 404)


def test_question_and_answer(clerk):
    pid = clerk.full(); qs = clerk.get(f"/projects/{pid}/questions"); [Question(**q) for q in qs]; assert len(qs) == 3 and [Decimal(q["rupees"]) for q in qs] == sorted((Decimal(q["rupees"]) for q in qs), reverse=True)
    assert "25.00" not in json.dumps(qs), "a question must not show our guess"
    clerk.get(qs[0]["crop_url"].removeprefix("/api")); clerk.get(qs[0]["context_url"].removeprefix("/api"))
    page = next(q for q in qs if q["options"]); clerk.post(f"/questions/{page['id']}/answer", {"text": "0.5"}, 422)
    a = clerk.post(f"/questions/{page['id']}/answer", {"text": "0.10"}); no_floats(a)
    assert len(a["settled"]) == 4 and [x["item_no"] for x in a["changed_lines"]] == ["2"] and a["changed_lines"][0]["result"] == "pass" and a["next"]["id"] == qs[0]["id"]
    b = clerk.post(f"/questions/{qs[0]['id']}/answer", {"cannot_read": True}); assert b["settled"] == [qs[0]["figure_id"]]
    for bad in ({}, {"text": "  "}, {"text": "1", "cannot_read": True}, {"text": "a\u0000b"}, {"text": "x" * 300}): assert clerk.post(f"/questions/{qs[1]['id']}/answer", bad, 422)["code"] == "bad_request"


def test_decisions(clerk, engineer):
    pid = clerk.full(); x = clerk.lines(pid); say = lambda who, item, body, status=200: who.post(f"/lines/{x[item]['id']}/decision", body, status)
    assert say(clerk, "5", {"decision": "pay"}, 403)["code"] == "engineer_only"
    assert say(engineer, "5", {"decision": "pay"})["decision"] == "paid"
    assert say(engineer, "1", {"decision": "pay"}, 409)["code"] == "line_not_passed" and say(engineer, "2", {"decision": "pay"}, 409)["code"] == "line_not_passed"
    for r in (None, "", "   "): assert say(engineer, "1", {"decision": "accept", "reason": r}, 422)["code"] == "reason_needed"
    before = clerk.get(f"/projects/{pid}"); got = say(engineer, "1", {"decision": "accept", "reason": "Checked at site, extra depth ordered"}); after = clerk.get(f"/projects/{pid}")
    assert (got["decision"], got["decided_by"], got["decision_reason"]) == ("accepted_with_reason", "engineer@demo", "Checked at site, extra depth ordered") and Decimal(after["payable"]) - Decimal(before["payable"]) == Decimal("11780.00")
    assert say(engineer, "9", {"decision": "hold"})["decision"] == "held" and say(engineer, "9", {"decision": "maybe"}, 422)["code"] == "unknown_decision"


def test_ask(clerk, ward):
    a = Answer(**clerk.post(f"/projects/{ward}/ask", {"question": "Where else is pipe 6897?"})); assert len(a.found) == 3 and not a.not_found and a.found[0].box
    assert clerk.post(f"/projects/{ward}/ask", {"question": "pipe 1234?"})["not_found"] is True
    empty = clerk.project(); assert clerk.post(f"/projects/{empty}/ask", {"question": "pipe 6897"}, 409)["code"] == "not_ready"


def test_what_goes_out_and_the_record(clerk, ward):
    wb = load_workbook(io.BytesIO(clerk.get(f"/projects/{ward}/export.xlsx").content)); assert wb.sheetnames == ["Summary", "Bill", "Checks", "Figures", "Open questions"]
    n = clerk.get(f"/projects/{ward}/note"); assert set(n) == {"html", "text"} and "not the goods or the work itself" in n["text"] and n["text"].count(" held\n") == 8
    r = clerk.get(f"/projects/{ward}/record"); assert r["sealed"] is True; [Event(**{k: v for k, v in e.items() if k != "trace"}) for e in r["events"]]
    assert {"opened", "added", "read", "solved", "exported"} <= {e["what"] for e in r["events"]}


def test_release_health_costs(clerk, ward, server):
    r = clerk.get("/release"); assert {"weights", "prompts", "rules", "tables", "server_flags", "code"} <= set(r["parts"]) and r["numbered"] is False and r["id"].startswith("dev-")
    h = clerk.http.get("/health", headers={"X-Person": ""}).json(); assert h["status"] == "ok" and h["database"] and set(h["queue"]) == {"prepare-urgent", "prepare-bulk", "read-urgent", "read-bulk", "solve"}
    c = clerk.get(f"/projects/{ward}/costs"); assert c["pages"] == 26 and c["pages_reused"] + 26 >= 26


def test_events_tell_what_changed_and_go_on_after_a_break(clerk, engineer):
    pid = clerk.project(); got = []
    def listen(headers=None, stop=lambda g: False):
        with clerk.http.stream("GET", f"/projects/{pid}/events", headers=headers or {}, timeout=30) as r:
            assert r.headers["content-type"].startswith("text/event-stream"); ev = {}
            for line in r.iter_lines():
                if line == "":
                    if "event" in ev: got.append(ev)
                    ev = {}
                    if got and stop(got): return
                elif ":" in line and not line.startswith(":"): k, _, v = line.partition(": "); ev[k] = v
    import threading
    t = threading.Thread(target=listen, kwargs={"stop": lambda g: g[-1]["event"] == "progress" and json.loads(g[-1]["data"])["stage"] == "done" and len(g) > 5}); t.start(); until(lambda: got)
    clerk.add(pid, demo_files()); t.join(30); assert not t.is_alive() and {"progress", "lines", "questions"} <= {g["event"] for g in got}
    last = got[-1]["id"]; got.clear(); lid = clerk.lines(pid)["5"]["id"]; engineer.post(f"/lines/{lid}/decision", {"decision": "pay"})   # nobody was listening
    listen({"Last-Event-ID": last}, stop=lambda g: g[-1]["event"] == "lines"); assert [g["event"] for g in got] == ["decision", "lines"] and json.loads(got[0]["data"]) == {"line_id": lid} and int(got[0]["id"]) == int(last) + 1


def test_errors_are_plain_and_carry_a_code(clerk, server):
    for r in (clerk.http.get("/projects/none"), clerk.http.get("/nothing"), clerk.http.post("/projects", json={"name": ""}), clerk.http.post("/projects", content=b"{"), clerk.http.get("/projects", headers={"X-Person": "nobody"}), clerk.http.delete("/projects")):
        assert r.status_code >= 400 and set(r.json()) == {"error", "code"} and " " in r.json()["error"] and " " not in r.json()["code"], r.text


def test_freight_pack(clerk):
    pid = clerk.full("freight"); assert [x["result"] for x in clerk.get(f"/projects/{pid}/bill")["lines"]] == ["pass", "hold", "pass", "pass", "hold", "pass", "hold"]


def test_missing_paper_never_says_pay(clerk):
    pid = clerk.full(skip=("mb.pdf",)); p = clerk.get(f"/projects/{pid}"); x = clerk.lines(pid)
    assert next(c for c in p["checklist"] if c["kind"] == "measurement_book")["state"] == "paper_missing" and "pass" not in {v["result"] for v in x.values()} and x["5"]["result"] == "cannot_check"


def test_a_check_on_the_whole_bill_has_its_own_proof(clerk, ward):
    whole = [c for c in clerk.get(f"/projects/{ward}/bill")["checks"] if c["line_id"] is None]; assert whole
    p = clerk.get(f"/checks/{whole[0]['id']}"); assert p["line"] is None and p["checks"][0]["id"] == whole[0]["id"] and set(p["figures"]) == set(whole[0]["figures"])
    one = next(c for c in clerk.get(f"/projects/{ward}/bill")["checks"] if c["line_id"]); assert clerk.get(f"/checks/{one['id']}")["line"]["id"] == one["line_id"]; clerk.get("/checks/none", 404)


def test_the_site_plan_says_where_to_look(clerk, ward):
    p = clerk.get(f"/projects/{ward}/site-plan"); assert {"lists", "value", "text", "not_priced"} <= set(p) and "does not say the work was done" in p["text"]


def test_a_look_at_the_note_is_not_a_note_sent(clerk):
    pid = clerk.full(); out = lambda: [e["after"] for e in clerk.get(f"/projects/{pid}/record")["events"] if e["what"] == "exported"]
    n = clerk.get(f"/projects/{pid}/note"); assert out() == []; assert clerk.post(f"/projects/{pid}/note/sent") == n and out()[0].startswith("letter to the sender sha256:")
