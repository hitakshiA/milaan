"""The four answers, and what proof means."""
from fractions import Fraction
from decimal import Decimal as D
import pytest
from hypothesis import given, strategies as st
from milaan.rules.judge import Effect, Judge, Op
from milaan.rules.settings import DEFAULT
from milaan.types import Candidate, Figure, Result as R, State
from milaan.types import Proof, ProofKind
from .build import PROOF, figure

ALIKE = [Proof(kind=ProofKind.ALIKE, text="typed, and 4 separate looks all read it")]


def judge(a, b=None, price=100):
    """Is a more than b, at a price?"""
    ops = {"a": Op(a, "a"), "b": Op(b or figure("x.b", "10"), "b")}
    return Judge(ops, lambda v: Effect(D(int(v["a"] - v["b"])), D(int(v["a"] - v["b"])) * price), DEFAULT, D(1000))


def open_(*c, state=State.REVIEW, **k):
    return Figure(id="x.a", field="a", text=c[0][0] if c else None, state=state, candidates=[Candidate(text=t, p=p) for t, p in c], **k)


def test_proved_figures():
    assert judge(figure("x.a", "10")).run().result == R.PASS
    assert judge(figure("x.a", "12")).run().result == R.HOLD
    assert judge(figure("x.a", "9")).run().result == R.NOTE            # the payer's favour
    assert judge(figure("x.a", "11"), price=50).run().result == R.NOTE  # at the money limit
    assert judge(figure("x.a", "11"), price=51).run().result == R.HOLD


def test_an_open_figure_that_matters_is_asked():
    v = judge(open_(("10", .8), ("16", .2))).run()
    assert v.result == R.ASK and v.open == ["a"] and v.risk == 600


def test_an_open_figure_that_cannot_matter_is_not_asked():
    v = judge(open_(("10", .8), ("9", .2))).run()
    assert v.result == R.NOTE and v.open == [] and v.idle == ["a"]


def test_no_hold_without_proof():
    """Every likely reading holds. A figure from the wrong place has no right reading, so a person looks first."""
    v = judge(open_(("15", .6), ("16", .4)), price=30).run()
    assert v.result == R.ASK and v.effect.money == 150 and v.open == ["a"] and v.firm
    v = judge(open_(("15", .6), ("75", .4)), price=30).run()
    assert v.result == R.ASK and v.effect.money == 150 and v.open == ["a"]
    assert judge(open_(("15", .6), ("75", .4)), price=30).run({"a": Fraction(15)}).result == R.HOLD


@pytest.mark.parametrize("f", [open_(("10", 1.0)), open_(("10", .5), ("9", .3)), open_(), open_(("10", .6), ("9", .4), state=State.CANNOT_READ),
                               Figure(id="x.a", field="a", text="10", value=D(10), state=State.ACCEPT),                    # accepted, but no proof is named
                               Figure(id="x.a", field="a", text="10", value=D(10), state=State.ACCEPT, proofs=ALIKE),      # the looks agree, nothing else speaks for it
                               Figure(id="x.a", field="a", text="16", value=D(16), state=State.ACCEPT, proofs=ALIKE),
                               Figure(id="x.a", field="a", text="16", value=D(10), state=State.ACCEPT, proofs=PROOF)],     # somebody repaired the value
                         ids=["sure model", "list too short", "nothing", "can't read", "no proof", "only the looks agree, pass", "only the looks agree, hold", "value is not what is written"])
def test_not_proof(f):
    assert judge(f).run().result == R.ASK


@pytest.mark.parametrize("f", [None, open_(state=State.BLANK), open_(state=State.PAPER_MISSING), open_(state=State.CANNOT_READ, read_by="person")], ids=["not there", "blank", "missing", "a person tried"])
def test_cannot_check(f):
    v = judge(f).run()
    assert v.result == R.CANNOT_CHECK and v.blocked and not v.open


def test_a_blank_beats_a_question():
    """Asking can't help when another box is empty."""
    assert judge(open_(("10", .5), ("16", .5)), open_(state=State.BLANK)).run().result == R.CANNOT_CHECK


@given(st.lists(st.tuples(st.integers(1, 40), st.floats(0, 1)), max_size=6))
def test_no_candidate_list_ever_gives_a_pass(cands):
    """Whatever the model says and however sure it is, an open figure is not a pass."""
    v = judge(open_(*[(str(n), p) for n, p in cands])).run()
    assert v.result != R.PASS


def test_too_many_combinations_always_ask():
    ops = {f"a{i}": Op(open_(("1", .5), ("1.0001", .5)), f"a{i}") for i in range(14)}
    j = Judge(ops, lambda v: Effect(sum((D(int(v[n])) for n in ops), D(0)) - 14), DEFAULT, D(10))
    assert j.run().result == R.ASK
    assert j.gain("a0")[0] >= 0
