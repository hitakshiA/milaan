"""Stage: measurement book, for books that price every item themselves: total, deductions, net, "Qty Ltd to", rate, amount.

The figure that goes into the bill is named in such a book. These rules ask what stands behind it."""
from __future__ import annotations
from fractions import Fraction
from ...links import fig, norm_item, ordered_rows
from ...types import Result, Row
from ..base import K, RATES, Line, Papers, finding, num, over, plain, rule, said
from ..judge import Effect, Judge, Op
from ..num import show
from .measurement import STAGE, abstract_of, money_step, no_measure, qty_op


def _part(ctx: Papers, line: Line, basis: str) -> Row | None:
    """The row of the same item that holds the total, the deductions or the net quantity."""
    p = ctx.owner[abstract_of(line).id]; return next((r for r in ordered_rows(p) if r.basis == basis and r.kind in ("part_total", "total") and norm_item(r.item_no) == line.item), None)


@rule("book_abstract", "1", STAGE, "Do the rows carry the quantity the book passes to the bill?", [K.MEASUREMENT_BOOK],
      not_when="The book does not name one quantity for the bill, or it took the quantity from another book.",
      blind_to="Work that was measured but not done. A deduction nobody wrote down.",
      skip=lambda ctx, line: no_measure(ctx, line) or abstract_of(line) is None or abstract_of(line).basis == "other_book")
def book_abstract(ctx: Papers, line: Line):
    last = abstract_of(line); rows = [r for s in line.segs for r in s.rows]; paper = ctx.owner[last.id].id; less = {r.id for r in rows if (r.description or "").startswith("Deduct:")}
    ops = {"final": Op(fig(last, "total"), f"quantity for the bill, {ctx.where(last)}", paper=paper)} | {f"r{i}": qty_op(ctx, line, r) for i, r in enumerate(rows)} | ctx.rates(line); names = {"gross": "Total", "deductions": "Deductions", "net": "Net"}; there = {b: r for b in names if (r := _part(ctx, line, b)) is not None and r.id != last.id}
    for b, r in there.items():
        ops[b] = Op(fig(r, "total"), f"{names[b].lower()}, {ctx.where(r)}", paper=paper)

    def add(v) -> Fraction:
        return sum((-abs(Fraction(v[f"r{i}"])) if r.id in less else Fraction(v[f"r{i}"]) for i, r in enumerate(rows)), Fraction(0))

    def total(v):
        behind = add(v); final = Fraction(v["final"]); slip = False
        for b in there:                                       # a wrong total in the book is worth a note even when the limit below hides it
            x = v.maybe(b)
            if x is not None:
                plus = sum((Fraction(v[f"r{i}"]) for i, r in enumerate(rows) if r.id not in less), Fraction(0)); want = {"gross": plus, "deductions": plus - behind, "net": behind}[b]; slip = slip or abs(Fraction(x) - want) > Fraction(1, 100)
        gap = final - behind
        if gap <= 0:
            return Effect(real=slip)
        return over(v, gap, ctx.s)

    if not rows and last.basis == "direct":
        yield plain("", Result.NOTE, "The book gives this quantity as one figure", [f"{line.name}: {ctx.where(last)} says {fig(last, 'total').text or 'nothing readable'} and shows no sizes behind it.", "That is usual for depths and lengths read off a gauge. It is worth a look when the money is large."], [paper]); return
    if not rows:
        yield plain("", Result.CANNOT_CHECK, "No measurements are given for this", [f"The book gives {line.name} a quantity on {ctx.where(last)}, but no rows for it are in the file."], [paper]); return
    j = Judge(ops, total, ctx.s, ctx.worth(line), optional=(*RATES, *there))
    if j.run().effect.qty > 0 and (short := ctx.short(K.MEASUREMENT_BOOK, line=line)):      # rows that nobody has read may be the whole difference
        j = Judge(ops | {"rest": Op(None, "a row that was not read", missing=short, here=True)}, total, ctx.s, ctx.worth(line), optional=(*RATES, *there))

    def steps(v):
        done = not v.open and not v.idle; out = [f"{len(rows) - len(less)} row{'s' * (len(rows) - len(less) != 1)} added" + (f", {len(less)} taken off" if less else "") + (f": {show(num(add(v.values)))} {line.unit or ''}." if done else ".")]
        out += [f"{names[b]} written in the book: {said(j, b)}." for b in there]; out.append(f"The book passes {said(j, 'final')} {line.unit or ''} to the bill" + (" (\"Qty Ltd to\")." if last.basis == "limited" else "."))
        return out + ([money_step(ctx, line, v.effect)] if done and v.effect.qty > 0 else [])

    yield finding("", j, {Result.PASS: "The measurements add up to the billed quantity", Result.NOTE: "A total in the book is off, without effect on the money", Result.HOLD: "The book claims more than its measurements give", Result.ASK: "Some measurements behind this are still unclear"}, steps, "book", cannot="The measurements can't be checked")


@rule("measured_elsewhere", "1", STAGE, "Are the measurements themselves in the file?", [K.MEASUREMENT_BOOK],
      not_when="The rows stand in the book itself.", blind_to="Whether that other book holds what this one says.",
      skip=lambda ctx, line: no_measure(ctx, line) or abstract_of(line) is None or abstract_of(line).basis != "other_book")
def measured_elsewhere(ctx: Papers, line: Line):
    last = abstract_of(line); p = ctx.owner[last.id]; where = last.description.removeprefix("Quantity measured ")
    yield plain("", Result.CANNOT_CHECK, "The page with these measurements is missing", [f"For {line.name} this book only says that the quantity was measured {where}.", "That page is not in the file, so nobody can see lengths, breadths and depths for it.", "Add the page, or let the engineer confirm the quantity."], [p.id], "book")
