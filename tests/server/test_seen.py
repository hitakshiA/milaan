"""What was on the screen, what goes out, and whether anybody is reading at all."""


def test_a_decision_on_an_old_screen_is_refused(clerk, engineer):
    pid = clerk.full(); old = clerk.lines(pid)["5"]; assert len(old["version"]) == 16
    x = engineer.post(f"/lines/{old['id']}/decision", {"decision": "pay", "seen": old["version"]}); assert x["decision"] == "paid" and x["version"] == old["version"], "a decision does not change what the papers say"
    assert engineer.post(f"/lines/{old['id']}/decision", {"decision": "hold", "seen": "0" * 16}, 409)["code"] == "line_changed"
    assert clerk.lines(pid)["5"]["decision"] == "paid" and engineer.post(f"/lines/{old['id']}/decision", {"decision": "hold"})["decision"] == "held", "a program that sends no version is served as before"


def test_the_list_is_sorted_and_cut_by_the_database(clerk):
    a, b = clerk.full(), clerk.project(); got = [x["id"] for x in clerk.get("/projects?order=money&most=1000")]; assert got.index(a) < got.index(b)
    assert len(clerk.get("/projects?most=1")) == 1 and clerk.get("/projects?most=1&skip=1") != clerk.get("/projects?most=1")
    for needs, key in (("person", "questions"), ("paper", "waiting_paper"), ("engineer", "undecided")):
        some = clerk.get(f"/projects?needs={needs}&most=1000"); assert all(float(x[key]) > 0 for x in some) and b not in [x["id"] for x in some]
    assert a in [x["id"] for x in clerk.get("/projects?needs=person&most=1000")]


def test_what_goes_out_says_draft_and_is_kept_by_its_hash(clerk, engineer):
    from hashlib import sha256
    pid = clerk.full(); n = len(clerk.lines(pid)); r = clerk.http.get(f"/projects/{pid}/export.xlsx"); assert "exported" in [e["what"] for e in clerk.get(f"/projects/{pid}/record")["events"]]
    assert sha256(r.content).hexdigest() in clerk.get(f"/projects/{pid}/record")["events"][-1]["after"]
    assert f"DRAFT. An engineer has decided none of {n} lines." in clerk.get(f"/projects/{pid}/note")["text"]
    for x in clerk.lines(pid).values(): engineer.post(f"/lines/{x['id']}/decision", {"decision": "hold"})
    assert "DRAFT" not in clerk.get(f"/projects/{pid}/note")["text"]


def test_health_says_whether_papers_can_be_read(clerk):
    h = clerk.http.get("/health", headers={"X-Person": ""}).json(); assert h["can_read"] and h["readers"] >= 1 and "waiting_seconds" in h and "last_read" in h
