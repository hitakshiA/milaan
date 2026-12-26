"""Runs every rule of a pack over the project file and turns the findings into bill lines."""
from __future__ import annotations
from decimal import Decimal
from ..engine import CheckOut
from ..types import BillLine, Check, Checklist, Paper, PaperKind, Result, State
from .base import RULES, Finding, Line, Papers, Rule, plain, read
from .judge import ZERO, num
from .num import rupees
from .settings import DEFAULT, Settings
from .settle import settle_bill, settle_line
from . import construction  # noqa: F401  (registers its rules)
from . import freight  # noqa: F401
from .construction.agreement import same_rate
from .freight.freight import Freight, shared

SMALL = Rule("small_differences", "1", "running_bill", "Do many small differences add up?", (), "The notes on a line stay under the limit.", "Differences spread over several lines.", lambda *a: [], lambda *a: False)
NO_BILL = Rule("bill_present", "1", "running_bill", "Is there a bill to check?", (PaperKind.RUNNING_BILL,), "Never.", "", lambda *a: [], lambda *a: False, False)
WORST = [Result.HOLD, Result.ASK, Result.CANNOT_CHECK, Result.NOTE, Result.PASS]


def pack_rules(pack: str) -> list[Rule]:
    if pack == "freight":
        return [r for r in RULES if r.stage == "freight"] + shared()
    return [r for r in RULES if r.stage != "freight"]


def analyse(pack: str, papers: list[Paper], s: Settings) -> tuple[Papers, list[Finding]]:
    ctx = (Freight if pack == "freight" else Papers)(papers, s)
    out: list[Finding] = []
    if ctx.bill is None or not ctx.lines:
        f = plain("", Result.CANNOT_CHECK, "There is no bill to check", ["Can't check: " + ("the bill is not in the file." if ctx.bill is None else "no lines were found in the bill.")])
        f.rule, f.result = NO_BILL, Result.CANNOT_CHECK; f.whole = ctx.bill.id if ctx.bill else papers[0].project_id if papers else "bill"
        return ctx, [f]
    whole: list[Finding] = []
    for line in [*ctx.lines, None]:
        mine: list[Finding] = []
        for r in pack_rules(pack):
            if r.per_line != (line is not None):
                continue
            args = (ctx, line) if line is not None else (ctx,)
            try:
                got = [] if r.skip(*args) else list(r.run(*args))
            except Exception as e:                      # strange data must not hide the rest of the bill, and must not look like a pass
                got = [plain("stopped", Result.CANNOT_CHECK, "This check stopped", [f"Can't check: \"{r.asks}\" stopped on data it did not expect ({type(e).__name__}: {e})."])]
            for f in got:
                f.rule = r
                f.line = f.line or line
                (mine if line is not None else whole).append(f)
        if line is not None:
            out += mine
    # A whole-bill rule may point at a line (a reused invoice). Settle each line with everything that touches it.
    out += [f for f in whole if f.line]
    whole = [f for f in whole if not f.line]
    for line in ctx.lines:
        a = read(ctx.claim(line, "amount"), s)
        extra = settle_line([f for f in out if f.line is line], num(a.options[0][0]) if a.proven else None, s)
        for f in extra:
            f.rule = SMALL
        out += extra
    settle_bill(whole, out)
    for f in whole:
        f.whole = ctx.bill.id
    return ctx, out + whole


def _reason(fs: list[Finding], result: Result) -> str:
    if result == Result.PASS:
        return "All papers agree"
    top = sorted([f for f in fs if f.result == result], key=lambda f: (-f.rupees, f.id))
    text = top[0].title + (f": {rupees(top[0].rupees)}" if top[0].rupees else "")
    if len(top) > 1:
        text += f", and {len(top) - 1} more"
    left = [f for f in fs if f.result in (Result.ASK, Result.CANNOT_CHECK) and f.result != result]
    return text + (f". Still open: {left[0].title[:1].lower() + left[0].title[1:]}" if left else "")


def _paper_gone(f) -> bool:
    """Does this check wait for a paper that is not in the file? An empty box, or rows nobody has given an item yet, stand on papers that are there: those wait for a person."""
    if f.result != Result.CANNOT_CHECK or f.route == "look":
        return False
    gone = [o for o in f.judge.ops.values() if o.fig is None and o.fixed is None and o.missing] if f.judge else []
    return not gone or any(not o.here and o.paper is None for o in gone)


def _line(ctx: Papers, line: Line, fs: list[Finding], pack: str) -> BillLine:
    def proven(op) -> Decimal | None:
        r = read(op, ctx.s)
        if not r.proven:
            return None
        v = num(r.options[0][0])
        return op.fig.value if op.fig and op.fig.value == v else v      # as written: 24835.20, not 24835.2

    result = next((w for w in WORST if any(f.result == w for f in fs)), Result.CANNOT_CHECK)
    claimed = proven(asked := ctx.claim(line, "amount")); seen = read(asked, ctx.s).options if claimed is None else []
    payable, waiting = None, ZERO
    left = max(ZERO, (claimed or ZERO) - sum((f.rupees for f in fs), ZERO))
    open_ = [f for f in fs if f.result in (Result.ASK, Result.CANNOT_CHECK)]
    if open_:                                  # a missing cube test for one day holds up that day's concrete, not the whole item
        waiting = min(left, sum((f.bound for f in open_), ZERO)) if all(f.bound is not None for f in open_) else left
    if claimed is not None and (result in (Result.PASS, Result.NOTE, Result.HOLD) or waiting < left):
        payable = left
    rates = ctx.rates(line)
    if pack == "freight":
        w = next((f for f in fs if f.rule.name == "weight_vs_receipt"), None)
        measured = proven(w.judge.ops["slip_weight"]) if w and w.judge else None
        r = next((f for f in fs if f.rule.name == "route_and_rate"), None)
        used = next((n for n in r.verdict.used if n.endswith(".rate")), None) if r and r.judge else None
        agreed = proven(r.judge.ops[used]) if used else None
    else:
        from .construction.measurement import ends, signed
        parts = [(read(o, ctx.s), row) for _, ps in ends(ctx, line) for o, row in ps]
        measured = num(sum(signed(row, p.options[0][0]) if row is not None else p.options[0][0] for p, row in parts)) if parts and all(p.proven for p, _ in parts) else None
        agreed = proven(rates["agreed_rate"])
    lr = line.figs.get("lr_no"); waits = None if not open_ or not (claimed is None or waiting) else "paper" if any(_paper_gone(f) for f in open_) else "person"
    there = lambda f: f is not None and f.state != State.BLANK and not (f.state == State.ACCEPT and f.value == 0)
    a, q = line.figs.get("amount"), line.figs.get("quantity"); asks = there(a) or (a is None or a.state == State.BLANK) and there(q)
    lost = pack == "construction" and asks and bool(ctx.agreed_rows) and not (line.agreed and line.agreed_link and (line.agreed_link.certain or line.agreed_link.figures)); hint = same_rate(ctx, line) if lost else None
    words = line.row.description if line.row.description.strip() or not (line.agreed and line.agreed_link and line.agreed_link.certain) else line.agreed.description      # the bill gives only a number: the agreement's own words
    return BillLine(id=line.row.id, item_no=line.row.item_no or (lr.text if lr and lr.text else ""), description=words, unit=line.unit or "", where=line.place, asks=asks, link=lost, link_hint=hint.item_no if hint else None,
                    claimed_qty=proven(ctx.claim(line, "quantity")), measured_qty=measured, claimed_rate=proven(ctx.claim(line, "rate")), agreed_rate=agreed,
                    claimed_amount=claimed, read_amount=num(seen[0][0]) if seen else None, payable_amount=payable, waiting_amount=waiting, waits_for=waits, result=result, reason=_reason(fs, result), check_ids=[f.id for f in fs])



def check(pack: str, papers: list[Paper], settings: Settings = DEFAULT) -> CheckOut:
    """Rules only, no model. The same papers always give the same answer, in whatever order they come."""
    ctx, findings = analyse(pack, papers, settings)
    ids = [f.id for f in findings]
    assert len(ids) == len(set(ids)), [i for i in ids if ids.count(i) > 1][:3]
    checks = [Check(id=f.id, rule=f.rule.name, stage=f.rule.stage, line_id=f.line.row.id if f.line else None, result=f.result, title=f.title, steps=f.steps, rupees=f.rupees,
                    figures=f.figure_ids, papers=f.paper_ids or ([ctx.bill.id] if ctx.bill else [])) for f in findings]
    lines = [_line(ctx, l, [f for f in findings if f.line is l], pack) for l in ctx.lines] if ctx.bill else []
    kinds = (PaperKind.FREIGHT_BILL, PaperKind.RATE_CONTRACT, PaperKind.LORRY_RECEIPT) if pack == "freight" else (
        PaperKind.RUNNING_BILL, PaperKind.AGREEMENT, PaperKind.MEASUREMENT_BOOK, PaperKind.LAST_BILL, PaperKind.INVOICE, PaperKind.TEST_REPORT)
    listing = [Checklist(kind=k, needed_for=[r.asks for r in pack_rules(pack) if k in r.needs], state="present" if (have := [p.id for p in ctx.all if p.kind == k]) else "paper_missing", paper_ids=have)
               for k in kinds if not (k == PaperKind.LAST_BILL and ctx.is_first)]
    return CheckOut(lines=lines, checks=checks, checklist=listing)


def money(out: CheckOut) -> dict[str, Decimal]:
    """Claimed = payable + held + waiting. What still hangs on an open figure or a missing paper is waiting, not payable."""
    held_on = {l.id: sum((c.rupees for c in out.checks if c.line_id == l.id and c.result == Result.HOLD), ZERO) for l in out.lines}
    claimed = sum((l.claimed_amount or ZERO for l in out.lines), ZERO)
    waiting = sum((l.waiting_amount for l in out.lines), ZERO)
    paper = sum((l.waiting_amount for l in out.lines if l.waits_for == "paper"), ZERO)
    whole = sum((c.rupees for c in out.checks if c.line_id is None and c.result == Result.HOLD), ZERO)
    held = sum(held_on.values(), ZERO)
    return {"claimed": claimed, "payable": claimed - held - waiting, "held": held, "waiting": waiting, "waiting_paper": paper, "held_on_whole_bill": whole}
