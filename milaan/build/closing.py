"""Lines of a bill that settle themselves once another paper has settled their price.

The sums of a page are solved before the papers are laid side by side. A line whose quantity times rate gives the amount can stay open there, because the page has no total or the total does not close.
Now the rate is known from the agreement, a separate piece of ink. Then quantity and amount are each other's witness: a misread digit in one of them would have to be matched by exactly the right misread digits in the other.
Counted on the 40 bills of the public works test, typed keys: of the open figures on such lines every one was right, except on one line that had been corrected in pen. Without the agreed rate it was 5 wrong in 100, so those stay open.
What a pen has touched, what only the reading of the whole page has, and what no look has read stays with a person."""
from __future__ import annotations
from decimal import Decimal
from ..types import Figure, Paper, PaperKind as K, Proof, ProofKind, Row, State
from .pens import BESIDE
from .trace import TWICE, UNSEEN

NEVER = (BESIDE, UNSEEN, TWICE, "the sums call for", "nothing could", "it is not in the file")
OTHER_INK = {ProofKind.SECOND_PAPER, ProofKind.PERSON, ProofKind.PDF_TEXT}


def _sure(f: Figure | None) -> bool:
    return f is not None and f.state == State.ACCEPT and bool(f.proofs)


def _chance(f: Figure) -> float:
    """How likely the look at its own place is. "9,64,009.20" and 964009.20 are the same figure."""
    bare = lambda t: (t or "").replace(",", ""); return max((c.p for c in f.candidates if bare(c.text) == bare(f.text)), default=0.)


def _may(f: Figure | None) -> bool:
    """Read at its own place, likely, and nothing speaks against it."""
    if f is None or f.value is None:
        return False
    return _sure(f) or f.state == State.REVIEW and f.read_by != "person" and not (f.blocker or "").startswith(NEVER) and _chance(f) >= .5


def _step(f: Figure) -> Decimal:
    t = (f.text or "").replace(",", ""); return Decimal(1).scaleb(-len(t.split(".")[1])) if "." in t else Decimal(1)


def _fits(q: Figure, rate: Decimal, a: Figure) -> bool:
    gap = abs(q.value * rate - a.value); return gap <= Decimal(".01") or a.value == a.value.to_integral_value() and gap <= Decimal(".5")


def _take(f: Figure, kind: ProofKind, text: str) -> None:
    if not _sure(f):
        f.state = State.ACCEPT; f.blocker = None; f.proofs = [Proof(kind=kind, text=text)]


def _line(r: Row) -> None:
    F = r.figures; q = F.get("qty_this_bill") or F.get("quantity"); rate, a, before, upto, value = (F.get(n) for n in ("rate", "amount", "qty_last_bill", "qty_upto_date", "upto_amount"))
    if q is None:
        return
    if _may(q) and q.value == 0 and (a is None or _may(a) and a.value == 0) and before is not None and upto is not None and before.value is not None and before.value == upto.value and before.value > 0:
        for f in (q, a):                                      # nothing billed this time: three places say so
            if f is not None:
                _take(f, ProofKind.AMOUNT, f"nothing is billed here this time: up to date is {upto.text}, the same as before")
        return
    if not _sure(rate) or not rate.value:
        return
    apart = bool({p.kind for p in rate.proofs} & OTHER_INK); Q, A = F.get("qty_agreement"), F.get("agreed_amount")
    for x, y in ((q, a), (upto, value)):
        again = _sure(Q) and _sure(A) and x is not None and y is not None and x.value == Q.value and y.value == A.value      # the line holds the same quantity and the same amount in its own columns for the agreement, and those are settled
        if not apart and not again:
            continue
        if x is None or y is None or not _may(x) or not _may(y) or not x.value or not _fits(x, rate.value, y):
            continue
        loose = rate.value * _step(x) < (Decimal(1) if y.value == y.value.to_integral_value() else Decimal(".01"))      # 2726.41 x 3.40 in whole rupees: the last digit of the quantity does not show in the amount
        twice = [z for z in (q, upto, F.get("qty_agreement")) if z is not None and z is not x and z.value == x.value]
        added = before is not None and upto is not None and None not in (before.value, upto.value, q.value) and before.value > 0 and before.value + q.value == upto.value
        if loose and not twice and not added and _chance(x) < .9:
            continue
        words = f"{x.text} x {rate.text} = {y.text}, and " + ("another paper gives the same rate" if apart else "the line holds both figures a second time, under the agreement")
        _take(x, ProofKind.AMOUNT, words); _take(y, ProofKind.AMOUNT, words)


def closing(papers: list[Paper]) -> None:
    for p in papers:
        if p.kind not in (K.RUNNING_BILL, K.LAST_BILL):
            continue
        L = [r for r in p.rows if r.kind == "bill_line"]
        for r in L:
            _line(r)
        total = p.fields.get("total"); A = [r.figures.get("amount") for r in L]
        if total is not None and not _sure(total) and _may(total) and len(L) > 1 and all(_sure(a) for a in A) and abs(sum(a.value for a in A) - total.value) <= (Decimal(".01") if total.value != total.value.to_integral_value() else Decimal(".5")):
            _take(total, ProofKind.PAGE_SUM, f"the {len(L)} lines of the bill add up to {total.text}")
