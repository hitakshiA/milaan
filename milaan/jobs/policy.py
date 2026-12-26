"""Money, decisions and trust. Plain functions, no database: agents route, but these rules decide."""
from __future__ import annotations
from decimal import Decimal, InvalidOperation
from math import comb
from ..places import crowded
from ..store import dumps, sha
from ..types import BillLine, Check, Figure, Paper, ProofKind, Result, State

ZERO = Decimal(0)
PASSED = (Result.PASS, Result.NOTE)
AUTO = "milaan"   # who decided, when no person did


class Problem(Exception):
    """Something the person can understand and act on."""
    def __init__(self, status: int, code: str, text: str): super().__init__(code); self.status, self.code, self.text = status, code, text


def money(line: BillLine) -> tuple[Decimal, Decimal, Decimal]:
    """(to pay, held, waiting). They always add up to what was claimed. export.py writes the same rule as Excel formulas."""
    claimed = line.claimed_amount or ZERO
    supported = max(ZERO, min(claimed, claimed if line.payable_amount is None else line.payable_amount)) if claimed >= 0 else claimed
    if line.decision == "accepted_with_reason": return claimed, ZERO, ZERO
    wait = max(ZERO, min(line.waiting_amount, supported))
    if line.decision == "held": pay = supported - wait if line.result == Result.HOLD and line.payable_amount is not None else ZERO; return pay, claimed - pay, ZERO
    if line.payable_amount is None and line.result in (Result.ASK, Result.CANNOT_CHECK): return ZERO, ZERO, claimed
    if line.payable_amount is None and line.result == Result.HOLD: return ZERO, claimed, ZERO
    return supported - wait, claimed - supported, wait


def asks(line: BillLine) -> bool:
    """Does the bill ask for money on this line, as far as anybody can tell? A row without an amount and without a quantity needs no decision about money."""
    return bool(line.claimed_amount) if line.claimed_amount is not None else line.asks


def by_person(line: BillLine) -> bool:
    """Held by an engineer, although no paper contradicts it."""
    return line.decision == "held" and line.result != Result.HOLD


def totals(lines: list[BillLine], checks: list[Check]) -> dict[str, Decimal]:
    pay = held = wait = paper = mine = ZERO
    for x in lines: p, h, w = money(x); pay += p; held += h; wait += w; paper += w if x.waits_for == "paper" else ZERO; mine += h if by_person(x) else ZERO
    whole = min(max(pay, ZERO), sum((c.rupees for c in checks if c.line_id is None and c.result == Result.HOLD), ZERO))   # an advance not recovered, for example
    unsure = [x.read_amount for x in lines if x.claimed_amount is None and x.read_amount and x.read_amount > 0]
    return {"claimed": pay + held + wait, "payable": pay - whole, "held": held + whole, "held_by_person": mine, "waiting": wait, "waiting_paper": paper, "unsure": sum(unsure, ZERO), "unsure_lines": len(unsure)}


def line_hash(x: BillLine) -> str:
    """What the engineer saw when deciding. If any of it changes, the decision no longer counts."""
    return sha(dumps([x.id, x.item_no, x.unit, x.claimed_qty, x.measured_qty, x.claimed_rate, x.agreed_rate, x.claimed_amount, x.payable_amount, x.waiting_amount, x.result, x.reason]))


def version(x: BillLine) -> str: return line_hash(x)[:16]


def decide(line: BillLine, wish: str, reason: str | None, role: str) -> tuple[str, str | None]:
    """The wish of a person -> what is stored."""
    if role != "engineer": raise Problem(403, "engineer_only", "Only an engineer can decide about money.")
    reason = (reason or "").strip() or None
    wish = {"paid": "pay", "held": "hold", "accepted_with_reason": "accept"}.get(wish, wish)
    if wish == "hold": return "held", reason
    if line.result in PASSED and wish in ("pay", "accept"): return "paid", reason
    if wish == "pay":
        what = "is held" if line.result == Result.HOLD else "still has an open question" if line.result == Result.ASK else "could not be checked"
        raise Problem(409, "line_not_passed", f"This line {what}. To pay it in full, accept it and give a reason.")
    if wish != "accept": raise Problem(422, "unknown_decision", "The decision must be pay, hold or accept.")
    if not reason: raise Problem(422, "reason_needed", "Write down why this line is accepted. It goes into the record.")
    return "accepted_with_reason", reason


def auto_pay(lines: list[BillLine], cap: Decimal) -> list[BillLine]:
    """Lines that may be paid without an engineer: everything agrees, and all of them together stay under the cap. Smallest first."""
    spent = sum((x.claimed_amount or ZERO for x in lines if x.decision == "paid" and x.decided_by == AUTO), ZERO); out = []
    free = [x for x in lines if x.result == Result.PASS and x.decision is None and x.claimed_amount is not None and x.claimed_amount > 0 and x.payable_amount == x.claimed_amount]
    for x in sorted(free, key=lambda x: (x.claimed_amount, x.id)):
        if spent + x.claimed_amount > cap: break
        spent += x.claimed_amount; out.append(x)
    return out


# standing spot check

def share(*parts: str) -> float:
    """The same number between 0 and 1 for the same words, so a repeat picks the same pages."""
    return int(sha("|".join(parts))[:13], 16) / 16 ** 13


def pick(papers: list[Paper], page_id: str, salt: str) -> Figure | None:
    """One figure on this page that was accepted without a person. It has a place of its own, so that the ring holds this number and no other: an item number is often read from the heading above its rows."""
    free = [f for p in papers for r in p.rows if r.page_id == page_id for f in r.figures.values()
            if f.state == State.ACCEPT and f.text and f.box and f.read_by not in ("person", "pdf") and not any(q.kind in (ProofKind.PERSON, ProofKind.PDF_TEXT) for q in f.proofs)
            and f.box.x1 - f.box.x0 < .3 and not crowded(f, list(r.figures.values()))]
    return min(free, key=lambda f: share(salt, f.id), default=None)


def same_text(a: str | None, b: str | None) -> bool:
    if a is None or b is None: return a is b
    try: return Decimal(a.replace(",", "").strip()) == Decimal(b.replace(",", "").strip())
    except InvalidOperation: return "".join(a.split()).casefold() == "".join(b.split()).casefold()


def judge(machine: str, answers: list[dict]) -> str:
    """right, wrong, unclear (nobody can read it), split (two people disagree, an engineer looks), waiting."""
    if len(answers) < 2: return "waiting"
    a, b = answers[0], answers[1]
    if same_text(a["text"], b["text"]): truth = a["text"]
    else:
        third = next((x for x in answers[2:] if x["is_engineer"]), None)
        if third is None: return "split"
        truth = third["text"]
    return "unclear" if truth is None else "right" if same_text(truth, machine) else "wrong"


def fights(f: Figure | None, text: str | None) -> bool:
    """A typed figure that the ink does not allow: this box has likely readings, and what was typed is none of them.
    On our own handwritten demo file 122 of 123 open figures had the true one among them, so this asks a second person almost only when somebody mistyped."""
    from decimal import Decimal as D
    def number(t: str) -> bool:
        try: D(t.replace(",", "").strip()); return True
        except InvalidOperation: return False
    likely = [c.text for c in f.candidates if number(c.text)] if f and f.read_by != "person" else []
    return text is not None and bool(likely) and not any(same_text(text, t) for t in likely)


def stop_rule(wrong: int, checked: int, limit: float) -> bool:
    """Stop when so many wrong lines would be seen less than 1 time in 20 if the true share were at the limit."""
    if wrong == 0: return False
    return 1 - sum(comb(checked, i) * limit ** i * (1 - limit) ** (checked - i) for i in range(wrong)) < 0.05
