"""What is still open must show in everything that goes out: no letter before there is a result, no "decided" while a row is missing, no "finished" without a reason. And a person can type what Milaan left out."""
import io, json, zipfile
from decimal import Decimal
import pytest
from milaan import rules
from milaan.rules.ask import questions


@pytest.fixture(autouse=True)
def the_real_rules(server, monkeypatch):
    """The papers come from the stand-in reader, the bill is checked by the rules that a real installation has."""
    e = server.app.state.flow.engine; monkeypatch.setattr(e, "check", lambda pack, papers: rules.check(pack, papers)); monkeypatch.setattr(e, "questions", lambda papers, out: questions(papers, out))


def bill_of(p): return next(x for x in p["papers"] if x["kind"] == "running_bill")
def kinds(p): return {g["kind"]: g for g in p["gaps"]}


def settle(clerk, engineer, pid) -> None:
    """Every question answered with the truth that a person would type, every line decided."""
    for x in engineer.get(f"/projects/{pid}/bill")["lines"]:
        if x["decision"] is None: engineer.post(f"/lines/{x['id']}/decision", {"decision": "held", "reason": "looked at"})


def test_nothing_goes_out_before_there_is_a_result(server, clerk):
    pid = clerk.project(); p = clerk.get(f"/projects/{pid}"); assert p["draft"] and p["gaps"][0]["kind"] == "reading"
    assert clerk.get(f"/projects/{pid}/note", 409)["code"] == "not_ready" and clerk.http.get(f"/projects/{pid}/export.xlsx").status_code == 409 and clerk.post(f"/projects/{pid}/note/sent", {}, 409)
    with zipfile.ZipFile(io.BytesIO(clerk.http.get(f"/projects/{pid}/bundle.zip").content)) as z: assert "RESULT PENDING.txt" in z.namelist() and "history.json" in z.namelist() and not [n for n in z.namelist() if n.startswith(("note", "result."))]


def test_a_missing_row_keeps_a_decided_bill_a_draft(clerk, engineer):
    pid = clerk.full(); settle(clerk, engineer, pid); note = lambda: clerk.get(f"/projects/{pid}/note")["text"]
    b = bill_of(clerk.get(f"/projects/{pid}")); clerk.post(f"/pages/{b['page_ids'][0]}", {"rows_missing": True}, None); p = clerk.done(pid); settle(clerk, engineer, pid); p = clerk.get(f"/projects/{pid}")
    assert "undecided" not in kinds(p) and p["draft"] and kinds(p)["row_missing"]["page_id"] == b["page_ids"][0]
    assert "DRAFT." in note() and "A row is missing" in note() and "Decided." not in note()
    assert next(x for x in clerk.get("/projects") if x["id"] == pid)["draft"]
    clerk.post(f"/pages/{b['page_ids'][0]}", {"rows_missing": False}, None); clerk.done(pid); settle(clerk, engineer, pid); p = clerk.get(f"/projects/{pid}")
    if "amount_unread" not in kinds(p): assert not p["draft"] and "DRAFT" not in note()


def test_a_row_is_typed_checked_and_taken_out_again(clerk, clerk2):
    pid = clerk.full(); p = clerk.done(pid); b = bill_of(p); g = b["page_ids"][0]; before = Decimal(p["claimed"]); n = len(clerk.get(f"/projects/{pid}/bill")["lines"])
    clerk.post(f"/pages/{g}", {"add_row": {"description": "Safety railing", "figures": {"quantity": "ten"}}}, 422); clerk.post(f"/pages/{g}", {"add_row": {"figures": {"colour": "12"}}}, 422)
    clerk.post(f"/pages/{g}", {"add_row": {"item_no": "99", "description": "Safety railing", "unit": "Rmt", "figures": {"quantity": "10.00", "rate": "1,250.50", "amount": "12,505.00"}, "box": [.1, .9, .9, .93]}}, None)
    p = clerk.done(pid); L = clerk.get(f"/projects/{pid}/bill")["lines"]; assert len(L) == n + 1 and Decimal(p["claimed"]) == before + Decimal("12505")
    x = next(x for x in L if x["item_no"] == "99"); assert x["claimed_amount"] == "12505.00" and x["result"] == "cannot_check"
    row = next(r for r in clerk.get(f"/pages/{g}")["rows"] if r["item_no"] == "99"); assert {f["read_by"] for f in row["figures"].values()} == {"person"} and "clerk@demo typed it" in row["figures"]["amount"]["proofs"][0]["text"] and row["figures"]["amount"]["box"]["page_id"] == g
    clerk2.post(f"/pages/{g}", {"drop_row": row["id"]}, None); p = clerk.done(pid); assert Decimal(p["claimed"]) == before; clerk.post(f"/pages/{g}", {"drop_row": row["id"]}, 404)
    ev = [(e["what"], e["who"]) for e in clerk.get(f"/projects/{pid}/record")["events"]]; assert ("row_typed", "clerk@demo") in ev and ("row_taken_out", "clerk2@demo") in ev and clerk.get(f"/projects/{pid}/record")["sealed"]


def test_a_person_says_which_item_a_row_is(clerk):
    pid = clerk.full(); b = bill_of(clerk.done(pid)); g = b["page_ids"][0]; rate = next(x for x in clerk.get(f"/projects/{pid}/bill")["lines"] if x["agreed_rate"] and x["claimed_rate"])
    clerk.post(f"/pages/{g}", {"add_row": {"figures": {"quantity": "1.00", "rate": rate["agreed_rate"], "amount": rate["agreed_rate"]}}}, None); clerk.done(pid)
    x = next(x for x in clerk.get(f"/projects/{pid}/bill")["lines"] if x["id"].endswith(".p1")); assert x["link"] and x["where"] and not x["item_no"], x
    title = [c["title"] for c in clerk.get(f"/lines/{x['id']}")["checks"] if c["rule"] == "item_in_agreement"]; assert title == ["This line could not be linked to an item of the agreement"]
    clerk.post(f"/pages/{g}", {"item": {"row_id": x["id"], "item_no": "no such"}}, 422); clerk.post(f"/pages/{g}", {"item": {"row_id": "row_x", "item_no": rate["item_no"]}}, 404)
    clerk.post(f"/pages/{g}", {"item": {"row_id": x["id"], "item_no": rate["item_no"]}}, None); clerk.done(pid)
    y = next(y for y in clerk.get(f"/projects/{pid}/bill")["lines"] if y["id"] == x["id"]); assert y["item_no"] == rate["item_no"] and not y["link"] and y["agreed_rate"] == rate["agreed_rate"]
    clerk.post(f"/pages/{g}", {"item": {"row_id": x["id"], "item_no": ""}}, None); clerk.done(pid); assert next(y for y in clerk.get(f"/projects/{pid}/bill")["lines"] if y["id"] == x["id"])["link"]


def test_finishing_with_open_points_needs_a_reason(clerk):
    pid = clerk.full(name="Not settled"); r = clerk.post(f"/projects/{pid}", {"done": True}, 409); assert r["code"] == "still_open" and "write down why" in r["error"]
    clerk.post(f"/projects/{pid}", {"done": True, "why": "  "}, 409); clerk.post(f"/projects/{pid}", {"done": True, "why": "The contractor took the bill back."})
    e = next(e for e in clerk.get(f"/projects/{pid}/record")["events"] if e["what"] == "finished"); assert "took the bill back" in e["after"] and "still open" in e["after"]
    x = next(x for x in clerk.get("/projects", params={"show": "done"}) if x["id"] == pid); assert x["draft"] and x["open_points"]
    assert "Finished with open points: The contractor took the bill back." in [n["text"] for n in clerk.get(f"/projects/{pid}/notes")]


def test_what_one_person_could_not_read_another_can_look_at(clerk, clerk2):
    pid = clerk.full(); q = clerk.get(f"/projects/{pid}/questions")[0]; assert q["field"]
    clerk.post(f"/questions/{q['id']}/answer", {"cannot_read": True}, None); clerk.done(pid)
    U = clerk.get(f"/projects/{pid}/unreadable"); assert U and U[0]["given_up_by"] == "clerk@demo" and "unreadable" in kinds(clerk.get(f"/projects/{pid}"))
    clerk2.post(f"/questions/{U[0]['id']}/answer", {"text": "1.00"}, None); clerk.done(pid); assert U[0]["id"] not in [x["id"] for x in clerk.get(f"/projects/{pid}/unreadable")]


def test_a_sum_over_a_page_that_lacks_a_row_says_so(clerk):
    from milaan.find import worked
    from milaan.types import Paper
    pid = clerk.full(); p = clerk.done(pid); P = [Paper(**x) for x in p["papers"]]; q = "What is the total amount of the bill?"; plan = worked.plan(q, P); a = worked.carry_out(plan, P, q); assert a.worked and not a.worked.part
    for x in P:
        if x.kind == "running_bill": x.short_pages = x.page_ids[:1]
    b = worked.carry_out(plan, P, q); assert b.worked.status == "partly" and "not the whole" in b.worked.part and b.text.startswith("A row is missing")


def test_a_line_held_by_an_engineer_is_not_told_as_a_fault_of_the_contractor(clerk, engineer):
    pid = clerk.full(); x = next((x for x in clerk.get(f"/projects/{pid}/bill")["lines"] if x["result"] in ("ask", "cannot_check") and x["claimed_amount"]), None)
    if x is None: return
    engineer.post(f"/lines/{x['id']}/decision", {"decision": "held", "reason": "wait for the book"}); p = clerk.get(f"/projects/{pid}"); assert Decimal(p["held_by_person"]) > 0 and Decimal(p["held_by_person"]) <= Decimal(p["held"])
    text = clerk.get(f"/projects/{pid}/note")["text"]; assert "No paper contradicts this line." in text and "more:" not in text and "Item , " not in text


def test_a_bill_from_an_older_version_shows_its_open_points_in_the_list(server, clerk):
    """Its summary was written before open points were kept. The list writes it once more, and a finished bill does not look settled."""
    pid = clerk.full(); g = bill_of(clerk.get(f"/projects/{pid}"))["page_ids"][0]; clerk.post(f"/pages/{g}", {"rows_missing": True}, None); clerk.done(pid)
    server.sql("update project set summary = (summary::jsonb - 'open_points' - 'draft')::text where id = %s", pid)
    one = next(p for p in clerk.get("/projects") if p["id"] == pid); assert one["draft"] and any("row is missing" in t for t in one["open_points"])


def test_a_bill_without_a_single_amount_stays_a_draft():
    """A bill whose amounts were not found once went out as "Decided", with a letter about nothing."""
    from types import SimpleNamespace as N
    from milaan.export import state_of
    from milaan.jobs.flow import View
    line = lambda i, amount: N(id=f"l{i}", item_no=str(i), description="Swing", claimed_amount=amount, asks=False, decision=None)
    def of(*amounts):
        v = View.__new__(View); v.__dict__.update(lines=[line(i, a) for i, a in enumerate(amounts, 1)], checks=[], failed=[], solved=N(papers=[], questions=[], figures={}), apart=set(), said={}, answered={}, unread={}, state={"at": 1}, progress=N(stage="done", total=1, done=1), project={"name": "Park"}); return v
    v = of(None, None); assert [g.kind for g in v.gaps()] == ["no_amounts"] and v.gaps()[0].draft and state_of(v).startswith("DRAFT. 2 rows of the bill were read, but no amount")
    assert state_of(of(Decimal(0), Decimal(0))) == "Checked. No line of this bill asks for money."      # it says so itself
