"""Puts rupees on the findings of one line, so that the same money is never counted twice.

A line can be overclaimed in three ways: the amount is not quantity x rate, the rate is too high, the quantity is too high.
    claimed amount - supported amount = (amount slip) + (rate gap x billed quantity) + (supported rate x quantity gap)
These three add up. The quantity gap can be seen by several ROUTES: the book, the last bill, the invoices, the limit.
Each route says how much is supported on its own; the lowest one counts. So a route only adds what the routes before it did not already hold.
Inside the book, slips add up (a wrong row and a wrong carry are different money), but one row is never held for more than it is worth.
"""
from __future__ import annotations
from decimal import Decimal
from ..types import Result
from .base import Finding
from .judge import ZERO, Effect, Verdict
from .num import half_up, rupees
from .settings import Settings

ROUTES = ["book", "repeat", "bill", "test", "invoice", "invoice_list", "invoice_reuse", "limit", "bills", "weight"]
FIRST = {"measured_twice": 0}      # a row that is out altogether is taken before the slips inside it


def _proved(f: Finding) -> bool:
    return not f.verdict.open and not f.verdict.idle


def _real(f: Finding) -> bool:
    return f.verdict.result == Result.HOLD or f.verdict.result == Result.NOTE and _proved(f) and not f.verdict.effect.tiny and (f.gross or ZERO) < 0


def settle_line(findings: list[Finding], claimed: Decimal | None, s: Settings) -> list[Finding]:
    for f in findings:
        f.result, f.rupees = f.verdict.result, ZERO
    live = [f for f in findings if _real(f)]
    holds = [f for f in live if f.verdict.result == Result.HOLD]
    if holds and claimed is None:  # money can only be held back from an amount we know
        for f in holds:
            f.result = Result.ASK
            f.steps.append("The amount of this line is not proved yet. Until it is, nothing is held here.")
        holds = []
    if holds:
        net: dict[int, Decimal] = {}
        taken: dict[str, tuple[Decimal, Finding]] = {}
        overlap: dict[int, Finding] = {}
        book = sorted([f for f in live if f.route in ("book", "test")], key=lambda f: (FIRST.get(f.rule.name, 1), f.rule.name, f.key))
        for f in book:             # one row, one time
            e, gross = f.verdict.effect, f.gross or ZERO
            net[id(f)] = gross
            if e.rows and e.qty and gross > 0:
                left = ZERO
                for row, q in e.rows:
                    had, by = taken.get(row, (ZERO, f))
                    left += max(ZERO, q - max(ZERO, had)) if had else q
                    if had > 0 and q > 0:
                        overlap[id(f)] = by
                    if q > had:
                        taken[row] = (q, by if had else f)
                net[id(f)] = max(ZERO, half_up(gross * left / e.qty))
        for f in live:
            net.setdefault(id(f), f.gross or ZERO)
        routes: dict[str, list[Finding]] = {}
        for f in live:
            routes.setdefault(f.route, []).append(f)
        size = {r: max(ZERO, sum((net[id(f)] for f in fs), ZERO)) for r, fs in routes.items()}
        order = [r for r in ROUTES + sorted(set(routes) - set(ROUTES) - {"amount", "rate", "line"}) if r in routes]
        qty = max((size[r] for r in order), default=ZERO)
        flat = {r: sum((net[id(f)] for f in routes.get(r, [])), ZERO) for r in ("amount", "rate")}
        flat["rate"] = max(ZERO, flat["rate"])
        budget = max(ZERO, flat["amount"] + flat["rate"] + qty)
        if "line" in routes:
            budget = max(budget, max(net[id(f)] for f in routes["line"]))
        if claimed is not None:
            budget = min(budget, max(ZERO, claimed))

        def give(f: Finding, room: Decimal) -> Decimal:
            nonlocal budget
            f.rupees = max(ZERO, min(net[id(f)], room, budget))
            budget -= f.rupees
            return f.rupees

        for r in ("amount", "rate"):
            for f in routes.get(r, []):
                if f in holds:
                    give(f, net[id(f)])
        best, main = ZERO, None
        for r in order:
            room = max(ZERO, size[r] - best)
            mine = [f for f in sorted(routes[r], key=lambda f: (FIRST.get(f.rule.name, 1), f.rule.name, f.key)) if f in holds]
            for f in mine:
                room -= give(f, room)
                if main and f.rupees < net[id(f)]:
                    overlap.setdefault(id(f), main)
            if size[r] > best:
                best = size[r]
            main = main or (mine[0] if mine else None)
        for f in routes.get("line", []):
            if f in holds:
                give(f, net[id(f)])
                others = [h for h in holds if h.rupees and h is not f]
                if others and f.rupees < net[id(f)]:
                    overlap.setdefault(id(f), others[0])
        for f in holds:
            full = f.gross or ZERO
            if f.gross is None or f.rupees == full:
                continue
            by = overlap.get(id(f))
            if by is not None:
                f.steps.append(f"On its own this is worth {rupees(full)}. {rupees(full - f.rupees)} of it is the same money as \"{by.title}\", so it is counted once.")
            elif f.rupees < full and any((g.gross or ZERO) < 0 for g in live):
                f.steps.append(f"On its own this is worth {rupees(full)}. Another slip on this item goes the other way, so {rupees(f.rupees)} is held here.")
                if f.rupees == 0 and size.get(f.route, budget) == 0:
                    f.result = Result.NOTE
            else:
                f.steps.append(f"On its own this is worth {rupees(full)}. No more than the amount of the line can be held.")
    # Many crumbs make a loaf.
    crumbs = [f for f in findings if f.verdict.result == Result.NOTE and _proved(f) and (f.gross or ZERO) > 0]
    loaf = sum((f.gross for f in crumbs), ZERO)
    if loaf > s.notes_limit and claimed is not None:
        room = min(loaf, claimed - sum((f.rupees for f in findings), ZERO))
        extra = Finding("", Verdict(Result.HOLD, Effect(money=loaf), [], [], []), "Many small differences add up",
                        [f"{len(crumbs)} small differences on this line, each asking for more than the papers show, add up to {rupees(loaf)}.", f"Together they are above the limit of {rupees(s.notes_limit)} for notes."],
                        papers=sorted({p for f in crumbs for p in f.paper_ids}), gross=loaf, figures=[x for f in crumbs for x in f.figure_ids])
        extra.result, extra.rupees, extra.line = Result.HOLD, max(ZERO, room), crumbs[0].line
        return [extra]
    return []


def settle_bill(findings: list[Finding], lines: list[Finding]) -> None:
    """Whole-bill findings. The amount already billed is the same money as the quantities already billed on the lines."""
    for f in findings:
        f.result, f.rupees = f.verdict.result, (max(ZERO, f.gross or ZERO) if f.verdict.result == Result.HOLD else ZERO)
    on_lines = sum((f.gross or ZERO for f in lines if f.rule.name == "previous_vs_last_bill" and f.verdict.result == Result.HOLD), ZERO)
    seen = {"paid_before": on_lines, "sum_previous": ZERO, "sum_upto": ZERO}
    held: dict[str, Decimal] = {}
    same = {"sum": "sum", "sum_upto": "sum", "sum_previous": "paid", "paid_before": "paid"}
    for f in sorted(findings, key=lambda f: (list(same).index(f.route) if f.route in same else 9, f.rule.name, f.key)):
        if f.result != Result.HOLD or f.route not in same:
            continue
        before = held.get(same[f.route], ZERO) + (seen["paid_before"] if f.route == "paid_before" else ZERO)
        full = f.rupees
        f.rupees = max(ZERO, full - before)
        held[same[f.route]] = held.get(same[f.route], ZERO) + f.rupees
        if f.rupees < full:
            f.steps.append(f"On its own this is worth {rupees(full)}. {rupees(full - f.rupees)} of it is already held by another check, so it is counted once.")
