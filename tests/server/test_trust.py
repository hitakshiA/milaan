"""Shadow mode, the rupee cap, the spot check with its stop rule, and the numbered release."""
import json, random
from decimal import Decimal
import pytest
from conftest import N
from milaan import release
from milaan.jobs import policy
from milaan.jobs.policy import judge, same_text, stop_rule
from milaan.rules.ask import in_ring
from milaan.settings import Settings
from milaan.types import Box, Figure, Paper, Row, State


def test_shadow_mode_only_says_what_it_would_pay(server):
    c = server.as_(f"clerk@{server.customer('shadow', '999999')}"); pid = c.full(); assert {x["decision"] for x in c.lines(pid).values()} == {None}
    e = [x for x in c.get(f"/projects/{pid}/record")["events"] if x["what"] == "shadow"]; assert [x["after"] for x in e] == ["would have paid 2 lines, 69870.40"]


@pytest.mark.parametrize("cap, paid", [("0", set()), ("18699.99", set()), ("18700", {"9"}), ("69870.39", {"9"}), ("69870.40", {"9", "5"})])
def test_one_bill_never_pays_more_than_the_cap_by_itself(server, cap, paid):
    c = server.as_(f"clerk@{server.customer('live', cap)}"); pid = c.full(); x = c.lines(pid); assert {i for i, v in x.items() if v["decision"]} == paid and all(x[i]["decided_by"] == "milaan" for i in paid)
    q = next(q for q in c.get(f"/projects/{pid}/questions") if q["options"]); c.post(f"/questions/{q['id']}/answer", {"text": "0.10"}); y = c.lines(pid)   # one more line passes now, and the sum still counts
    assert sum(Decimal(v["claimed_amount"]) for v in y.values() if v["decided_by"] == "milaan") <= Decimal(cap)


def test_a_spot_check_asks_only_for_a_number_that_stands_in_its_ring():
    """An item number is read from the heading and marked over the whole row, so nobody could find it in the ring."""
    box = lambda a, b: Box(page_id="g", x0=a, y0=.4, x1=b, y1=.43); fig = lambda k, t, b: Figure(id=f"r.{k}", field=k, text=t, box=b, state=State.ACCEPT)
    row = lambda *F: [Paper(id="p", project_id="x", kind="measurement_book", title="Book", page_ids=["g"], rows=[Row(id="r", paper_id="p", page_id="g", order=1, kind="measurement", figures={f.field: f for f in F})])]
    whole, cell = fig("item_no", "12", box(.02, .98)), fig("quantity", "21.69", box(.7, .78))
    assert policy.pick(row(whole), "g", "salt") is None and {policy.pick(row(whole, cell), "g", str(n)).id for n in range(20)} == {"r.quantity"}
    assert in_ring("quantity") == "What quantity is written in the ring?" and in_ring("breadth") == "What width is written in the ring?" and in_ring("upto_amount") == "What is written in the ring?"


def spot_all(server, cu, wrong=()):
    """Two clerks look at everything there is; `wrong` says which of the checks they read differently from the machine."""
    a, b = server.as_(f"clerk@{cu}"), server.as_(f"clerk2@{cu}"); st = None
    for n, x in enumerate(a.get("/spot-checks")):
        truth = server.sql("select machine_text from spot_check where id = %s", x["id"])[0][0]; t = "77.77" if n in wrong else truth
        assert truth not in json.dumps(x).split(x["id"])[1].split("figures")[0] and a.http.get(x["crop_url"].removeprefix("/api")).status_code == 200
        st = a.post(f"/spot-checks/{x['id']}/answer", {"text": t})
        if not st["auto_accept"]: return st
        assert a.http.post(f"/spot-checks/{x['id']}/answer", json={"text": t}).json()["code"] == "already_answered"   # the second look is another person's
        st = b.post(f"/spot-checks/{x['id']}/answer", {"text": t})
        if not st["auto_accept"]: return st
    return st


def test_spot_check_two_people_then_the_stop_rule(server):
    flow = server.app.state.flow; old = flow.s.spot_rate; flow.s.spot_rate = 1.0
    try:
        cu = server.customer("live", "999999"); c, boss = server.as_(f"clerk@{cu}"), server.as_(f"engineer@{cu}"); c.full(); n = len(c.get("/spot-checks")); assert 15 <= n <= 26   # at most one from each page
        st = spot_all(server, cu); assert (st["checked"], st["wrong"], st["auto_accept"]) == (n, 0, True)
        cu = server.customer("live", "999999"); c = server.as_(f"clerk@{cu}"); first = c.full(); assert c.lines(first)["9"]["decision"] == "paid"
        st = spot_all(server, cu, wrong={0}); assert st["auto_accept"] is False and st["wrong"] == 1 and "spot check: 1 of 1" in st["stop_reason"]
        assert {x["decision"] for x in c.lines(c.full()).values()} == {None}, "after the stop nothing is paid without an engineer"
        flow.set_rules(cu, "admin", "reader repaired", auto_accept=True); st = c.get("/spot-checks/status"); assert st["auto_accept"] and st["checked"] == 0
        # two people disagree: an engineer settles it, and nobody else may
        cu = server.customer(); a, b, boss = (server.as_(f"{w}@{cu}") for w in ("clerk", "clerk2", "engineer")); a.full(); sid = a.get("/spot-checks")[0]["id"]; m = server.sql("select machine_text from spot_check where id = %s", sid)[0][0]
        a.post(f"/spot-checks/{sid}/answer", {"text": "1.11"}); st = b.post(f"/spot-checks/{sid}/answer", {"text": m}); assert st["checked"] == 0 and sid in [x["id"] for x in boss.get("/spot-checks")]; assert boss.post(f"/spot-checks/{sid}/answer", {"text": m})["checked"] == 1
    finally: flow.s.spot_rate = old


def test_stop_rule_speed():
    """How many checks until a worse reader is noticed, and how often a good one is stopped for nothing."""
    def run(rate, seed, most):
        r = random.Random(seed); seen = []
        for n in range(1, most + 1):
            seen.append(r.random() < rate); w = seen[-400:]
            if stop_rule(sum(w), len(w), 0.005): return n
        return None
    bad = sorted(run(0.03, s, 3000) or 9999 for s in range(200)); good = sum(run(0.001, s, 400) is not None for s in range(200)); print(f"3% wrong: noticed after {bad[100]} checks (middle), {bad[190]} (95 of 100). 0.1% wrong: stopped in {good} of 200 runs of 400 checks")
    assert bad[100] < 200 and bad[190] < 600 and good < 20
    assert same_text("12.60", "12.6") and same_text("1,250", "1250") and not same_text("12.6", "126") and same_text("MB 12", "mb12") and judge("5", [{"text": None, "is_engineer": False}] * 2) == "unclear"


class E:
    def __init__(self, **k): self.r = {"weights": "w1", "prompts": "p1", "rules": "r1", "tables": "t1", "code": "c1", "tests": {"wrong": 0}, **k}
    def release(self): return self.r


def test_numbered_release(tmp_path):
    s = Settings(release_dir=tmp_path, engine="fake"); assert release.current(E(), s)["numbered"] is False
    a = release.make(E(), s); assert a.name == "0001.json" and release.make(E(), s) == a and release.current(E(), s)["id"] == "r0001"
    for change in ("weights", "prompts", "rules", "tables", "code", "server_flags"):
        assert release.current(E(**{change: {"x": change}}), s)["id"].startswith("dev-"), change
    assert release.current(E(), s.model_copy(update={"model_flags": "--max-num-seqs 8"}))["numbered"] is False and release.current(E(tests={"wrong": 9}), s)["id"] == "r0001"
    assert release.make(E(rules="r2"), s).name == "0002.json" and release.current(E(), s)["id"] == "r0001"   # going back is one switch
    with pytest.raises(SystemExit): release.current(E(rules="r3"), s.model_copy(update={"require_release": True}))
