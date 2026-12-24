"""Things that must hold for any project file, not just the ones we thought of."""
import os
import random
from decimal import Decimal as D
from hypothesis import HealthCheck, given, settings, strategies as st
from milaan.rules import check, money, questions
from milaan.types import Candidate, PaperKind, Result as R, State
from .build import cents, every, make, spec, unsure

FAST = settings(max_examples=int(os.environ.get("EXAMPLES", 40)), deadline=None, suppress_health_check=list(HealthCheck))
BAD = (R.HOLD, R.CANNOT_CHECK)


class Project(list):
    """Papers that print as the slips that were made, not as 100 kB."""
    slips: list

    def __repr__(self):
        return f"<project with {self.slips}>"


def differ(a, b, at=""):
    if isinstance(a, dict) and isinstance(b, dict):
        return [x for k in {**a, **b} for x in differ(a.get(k), b.get(k), f"{at}.{k}")]
    if isinstance(a, list) and isinstance(b, list) and len(a) == len(b):
        return [x for i, (c, d) in enumerate(zip(a, b)) for x in differ(c, d, f"{at}.{i}")]
    return [] if a == b else [f"{at}: {a} -> {b}"]


@st.composite
def projects(draw):
    """The clean project with a random handful of slips."""
    s = spec()
    for b in s["book"]:
        for r in b["rows"]:
            if draw(st.integers(0, 9)) == 0:
                r["quantity"] = max(D(0), cents(D(str(r["quantity"])) + D(draw(st.integers(-300, 300))) / 100))
        if b["bf"] and draw(st.integers(0, 7)) == 0:
            b["bf"] = str(draw(st.integers(1, 20000)) / D(100))
        if draw(st.integers(0, 9)) == 0:
            b["total"] = str(draw(st.integers(1, 20000)) / D(100))
    if draw(st.booleans()):
        s["book"][8]["rows"][draw(st.integers(0, 4))]["pipe_no"] = draw(st.sampled_from(["6101", "6107", "9999"]))
    for name, values in (("rate", ["240.00", "420.00", "24.00"]), ("previous", ["100.00", "10.00", "0"]), ("claimed", ["103.48", "130", "0"]), ("upto", ["203.48", "300"]), ("amount", ["24835.20", "99999", "0"])):
        if draw(st.integers(0, 3)) == 0:
            s[name]["1"] = draw(st.sampled_from(values))
    if draw(st.booleans()):
        s["last_invoices"].append(draw(st.sampled_from(["KP/311", "KP/329", "SS-90", "X1"])))
    s["invoices"][1]["qty"] = draw(st.sampled_from(["4", "3", "0", "40"]))
    if draw(st.booleans()):
        s["tests"].pop(draw(st.integers(0, 3)))
    if draw(st.booleans()):
        s["items"]["1"][2] = draw(st.sampled_from(["50", "150", "203.47"]))
    out = Project(make(s))
    out.slips = differ(spec(), s)
    return out


@given(projects())
@FAST
def test_money_is_explained_and_never_counted_twice(p):
    out = check("construction", p)
    assert not [c.steps for c in out.checks if c.title == "This check stopped"]
    for l in out.lines:
        mine = [c for c in out.checks if c.line_id == l.id]
        assert all(c.rupees >= 0 for c in mine) and all(c.rupees == 0 for c in mine if c.result != R.HOLD)
        held = sum(c.rupees for c in mine)
        assert held <= l.claimed_amount
        if l.payable_amount is not None:
            assert l.payable_amount == l.claimed_amount - held
        assert (l.result == R.HOLD) == any(c.result == R.HOLD for c in mine)
        if l.result == R.PASS:
            assert all(c.result == R.PASS for c in mine)
    x = money(out)
    assert x["claimed"] == x["payable"] + x["held"] + x["waiting"] and min(x.values()) >= 0


@given(projects())
@FAST
def test_removing_a_paper_never_turns_a_hold_into_a_pass(p):
    before = check("construction", p)
    was = {l.id: l.result for l in before.lines}
    whole = {c.rule: c.result for c in before.checks if c.line_id is None and c.result in BAD}
    for gone in p:
        if gone.kind == PaperKind.RUNNING_BILL:
            continue
        after = check("construction", [x for x in p if x is not gone])
        for l in after.lines:
            assert not (was[l.id] in BAD and l.result == R.PASS), (gone.id, l.item_no, was[l.id])
        for c in after.checks:
            assert not (c.line_id is None and c.rule in whole and c.result == R.PASS and c.id in {x.id for x in before.checks if x.result in BAD}), (gone.id, c.rule)


@given(projects(), st.integers(0, 10**6))
@FAST
def test_the_order_of_papers_and_rows_does_not_matter(p, seed):
    first = check("construction", p)
    r = random.Random(seed)
    q = [x.model_copy(deep=True) for x in p]
    r.shuffle(q)
    for x in q:
        r.shuffle(x.rows)
    assert check("construction", q) == first


@given(projects(), st.data())
@FAST
def test_relabelling_candidates_never_proves_a_figure(p, data):
    """Open one figure of a line, then let the "model" say anything about it, as sure as it likes. That line never passes."""
    ids = sorted(i for i in every(p) if i.startswith("b.") and i.split(".")[2] in ("quantity", "rate", "amount", "previous_quantity", "upto_quantity"))
    id = data.draw(st.sampled_from(ids))
    truth = every(p)[id].text
    texts = data.draw(st.lists(st.sampled_from([truth, "1.00", "999.99", "240.00"]), max_size=4))
    unsure(p, id)
    every(p)[id].candidates = [Candidate(text=t, p=data.draw(st.floats(0, 1))) for t in texts]
    every(p)[id].text = truth
    every(p)[id].state = data.draw(st.sampled_from([State.REVIEW, State.CANNOT_READ, State.ACCEPT]))      # accepted without a named proof counts as open too
    out = check("construction", p)
    line = next(l for l in out.lines if l.id == ".".join(id.split(".")[:2]))
    assert line.result != R.PASS or line.claimed_amount == 0
    for c in out.checks:
        assert not (c.result == R.PASS and id in c.figures), c


@given(projects(), st.data())
@FAST
def test_only_figures_that_matter_are_asked(p, data):
    ids = sorted(every(p))
    for id in data.draw(st.lists(st.sampled_from(ids), max_size=4, unique=True)):
        t = every(p)[id].text
        unsure(p, id, (t, .7), (t[:-1] + ("1" if t[-1] != "1" else "7"), .3))
    out = check("construction", p)
    q = questions(p, out)
    open_ids = {i for i, f in every(p).items() if f.state != State.ACCEPT}
    assert {x.figure_id for x in q} <= open_ids
    assert bool(q) or not any(c.result == R.ASK for c in out.checks)
    assert questions(p[::-1], out) == q


@given(projects())
@FAST
def test_the_engine_changes_no_figure(p):
    before = [x.model_dump_json() for x in p]
    questions(p, check("construction", p))
    assert [x.model_dump_json() for x in p] == before
