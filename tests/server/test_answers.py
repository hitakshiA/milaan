"""Several people at once, and decisions that meet new facts."""
import threading


def both(*jobs):
    out = [None] * len(jobs); gate = threading.Barrier(len(jobs))
    def run(i, j): gate.wait(); out[i] = j()
    t = [threading.Thread(target=run, args=x) for x in enumerate(jobs)]; [x.start() for x in t]; [x.join() for x in t]; return out


def test_two_answers_at_once_are_both_kept(clerk, clerk2):
    for _ in range(3):
        pid = clerk.full(); qs = clerk.get(f"/projects/{pid}/questions"); depth = next(q for q in qs if q["options"]); pipe = next(q for q in qs if q["figure_id"].endswith("pipe_no")); size = next(q for q in qs if q["figure_id"].endswith("length"))
        r = both(lambda: clerk.http.post(f"/questions/{depth['id']}/answer", json={"text": "0.10"}), lambda: clerk2.http.post(f"/questions/{pipe['id']}/answer", json={"text": "6905"}), lambda: clerk.http.post(f"/questions/{size['id']}/answer", json={"text": "25.00"}))
        assert [x.status_code for x in r] == [200] * 3, [x.text[:200] for x in r]
        assert depth["figure_id"] in r[0].json()["settled"] and pipe["figure_id"] in r[1].json()["settled"] and size["figure_id"] in r[2].json()["settled"]
        assert clerk.get(f"/projects/{pid}/questions") == [] and clerk.lines(pid)["2"]["result"] == "pass" and clerk.get(f"/projects/{pid}/record")["sealed"]


def test_two_people_answer_the_same_question(server, clerk, clerk2, engineer):
    pid = clerk.full(); q = next(q for q in clerk.get(f"/projects/{pid}/questions") if q["options"]); say = lambda who, t: who.http.post(f"/questions/{q['id']}/answer", json={"text": t})
    r = both(lambda: say(clerk, "0.07"), lambda: say(clerk2, "0.10")); assert sorted(x.status_code for x in r) == [200, 409] and next(x for x in r if x.status_code == 409).json()["code"] == "already_answered"
    assert server.sql("select count(distinct (who, text)) from answer where project_id = %s", pid) == [(1,)]
    first = clerk if r[0].status_code == 200 else clerk2; mine = "0.07" if first is clerk else "0.10"
    assert say(first, mine).status_code == 200 and server.sql("select count(distinct (who, text)) from answer where project_id = %s", pid) == [(1,)]   # the same click again adds nothing
    fixed = "0.10" if mine == "0.07" else "0.07"; assert say(engineer, fixed).status_code == 200 and clerk.lines(pid)["2"]["result"] == ("pass" if fixed == "0.10" else "hold")
    e = [x for x in clerk.get(f"/projects/{pid}/record")["events"] if x["what"] == "answered"]; assert [(x["before"], x["after"]) for x in e] == [(None, mine), (mine, fixed)]


def test_an_answer_runs_only_the_later_steps(server, clerk):
    pid = clerk.full(); n = len(server.calls()); steps = lambda: dict(server.sql("select step, count(*) from step_run where project_id = %s and step <> 'model_call' group by 1", pid)); a = steps()
    q = clerk.get(f"/projects/{pid}/questions")[0]; clerk.post(f"/questions/{q['id']}/answer", {"text": "6905"}); b = steps()
    assert len(server.calls()) == n and {k for k in b if b[k] != a.get(k)} == {"snapshot", "assemble", "check", "questions"} and all(b[k] == a[k] + 1 for k in ("snapshot", "assemble", "check", "questions"))


def test_a_decision_does_not_outlive_the_facts(clerk, engineer):
    pid = clerk.full(); x = clerk.lines(pid); engineer.post(f"/lines/{x['2']['id']}/decision", {"decision": "accept", "reason": "looks fine"}); engineer.post(f"/lines/{x['5']['id']}/decision", {"decision": "pay"})
    q = next(q for q in clerk.get(f"/projects/{pid}/questions") if q["options"]); clerk.post(f"/questions/{q['id']}/answer", {"text": "0.07"}); y = clerk.lines(pid)
    assert y["2"]["result"] == "hold" and y["2"]["decision"] is None and y["5"]["decision"] == "paid"
    assert [e["before"] for e in clerk.get(f"/projects/{pid}/record")["events"] if e["what"] == "reopened"] == ["accepted_with_reason"]


def test_an_answer_that_fights_the_ink_needs_a_second_person(server, clerk, clerk2, engineer):
    pid = clerk.full(); q = next(q for q in clerk.get(f"/projects/{pid}/questions") if q["figure_id"].endswith("length")); say = lambda who, t, s=200: who.post(f"/questions/{q['id']}/answer", {"text": t}, s)
    before = clerk.lines(pid); r = say(clerk, "7.31"); assert r["second_person"] and r["settled"] == [] and r["changed_lines"] == [] and clerk.lines(pid) == before      # kept, not used
    mine = next(x for x in clerk2.get(f"/projects/{pid}/questions") if x["id"] == q["id"]); assert mine["second_person"] and mine["first_answer_by"] == clerk.login and "7.31" not in str(mine)
    assert say(clerk, "25.00", 409)["code"] == "needs_other_person"
    r = say(clerk2, "25.00"); assert not r["second_person"] and q["figure_id"] in r["settled"] and all(x["id"] != q["id"] for x in clerk.get(f"/projects/{pid}/questions"))
    e = [x for x in clerk.get(f"/projects/{pid}/record")["events"] if x["what"] == "answered"]; assert "second person" in e[0]["about"] and [x["after"] for x in e] == ["7.31", "25.00"]


def test_two_people_who_read_the_same_are_believed(clerk, clerk2):
    pid = clerk.full(); q = next(q for q in clerk.get(f"/projects/{pid}/questions") if q["figure_id"].endswith("length"))
    assert clerk.post(f"/questions/{q['id']}/answer", {"text": "7.31"})["second_person"]; r = clerk2.post(f"/questions/{q['id']}/answer", {"text": "7.31"}); assert not r["second_person"] and q["figure_id"] in r["settled"]


def test_an_open_figure_leaves_the_server_without_our_guess(clerk):
    pid = clerk.full(); open_ = {q["figure_id"] for q in clerk.get(f"/projects/{pid}/questions")}; p = clerk.get(f"/projects/{pid}"); F = {f["id"]: f for x in p["papers"] for f in [*x["fields"].values(), *(f for r in x["rows"] for f in r["figures"].values())]}
    assert open_ and all(F[i]["text"] is None and F[i]["value"] is None and F[i]["candidates"] == [] for i in open_)
    for x in p["papers"]: assert all(f["text"] is None for r in clerk.get(f"/papers/{x['id']}")["rows"] for f in r["figures"].values() if f["id"] in open_)
    for x in clerk.lines(pid).values(): assert all(f["text"] is None for i, f in clerk.get(f"/lines/{x['id']}")["figures"].items() if i in open_)


def test_the_rows_of_a_page_question_are_not_all_the_same(server, clerk):
    pid = clerk.full(); q = next(q for q in clerk.get(f"/projects/{pid}/questions") if q["options"]); assert len(q["applies_to"]) > 1
    r = clerk.post(f"/questions/{q['id']}/answer", {"text": "not all the same"}); now = clerk.get(f"/projects/{pid}/questions")
    assert r["settled"] == [] and all(x["id"] != q["id"] for x in now) and set(q["applies_to"]) <= {x["figure_id"] for x in now if not x["options"]} and r["next"]
    one = next(x for x in now if x["figure_id"] == q["applies_to"][1]); assert one["figure_id"] in clerk.post(f"/questions/{one['id']}/answer", {"text": "0.10"})["settled"]


def test_one_answer_to_a_page_question_is_kept_for_every_row(server, clerk):
    pid = clerk.full(); q = next(q for q in clerk.get(f"/projects/{pid}/questions") if q["options"]); clerk.post(f"/questions/{q['id']}/answer", {"text": "0.10"})
    assert {x[0] for x in server.sql("select figure_id from answer where project_id = %s", pid)} == set(q["applies_to"])


def test_neither_a_reason_nor_the_proof_of_a_neighbour_names_our_reading():
    """The Excel file was checked for this first. The app showed the same guesses: in the reason why a figure is open, and in the product that proves the figure beside it."""
    from milaan.api import closed
    from milaan.types import Figure, Paper, Row
    row = Row(id="r", paper_id="p", page_id="g", order=1, kind="bill_line", figures={"quantity": Figure(id="r.q", field="quantity", text="78.50", value="78.50", state="review", blocker="two readings of it are possible"),
        "rate": Figure(id="r.r", field="rate", text="8600.00", value="8600.00", state="accept", proofs=[{"kind": "row_product", "text": "8600.00 x 78.50 = 675100"}])})
    out = closed(Paper(id="p", project_id="x", kind="running_bill", title="Bill", page_ids=["g"], rows=[row])).rows[0].figures
    assert out["rate"].proofs[0].text == "8600.00 x (open) = 675100" and out["quantity"].text is None and "78.50" not in out["quantity"].model_dump_json() + out["rate"].model_dump_json()
    assert row.figures["rate"].proofs[0].text == "8600.00 x 78.50 = 675100"      # what is kept inside does not change
