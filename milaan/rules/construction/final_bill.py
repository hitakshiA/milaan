"""Stage: final bill. All bills add up, and advances and the deposit are recovered. The recovery checks also watch running bills."""
from __future__ import annotations
from fractions import Fraction
from ...links import fig, figs, match_items, ordered_rows, serial
from ...types import Result
from ..base import K, RATES, Line, Papers, finding, half_up, num, over, plain, rule, said
from ..judge import Effect, Judge, Op
from ..num import rupees, show
from .measurement import money_step
from .running_bill import money_field

STAGE = "final_bill"


@rule("bills_add_up", "1", STAGE, "Do all bills together give the up to date quantity?", [K.RUNNING_BILL, K.LAST_BILL],
      not_when="This is a running bill and fewer than two earlier bills are in the file, or it has no up to date column.",
      blind_to="An earlier bill that was changed after it was paid.",
      skip=lambda ctx, line: not any("upto_quantity" in l.figs for l in ctx.lines) or ctx.is_first or not ctx.is_final and len(ctx.earlier) < 2)
def bills_add_up(ctx: Papers, line: Line):
    ops = {"upto": ctx.claim(line, "upto_quantity"), "now": ctx.claim(line, "quantity"), **ctx.rates(line)}
    numbers = [serial(p) for p in ctx.earlier]
    first = ctx.earlier[0] if ctx.earlier else None
    gap = None
    if not ctx.last:
        gap = "the last bill is not in the file"
    elif None in numbers or numbers != list(range(numbers[0], (ctx.bill_no or numbers[-1] + 1))):
        gap = "an earlier bill is missing between the ones we have"
    parts: list[str] = []
    for i, p in enumerate(ctx.earlier):
        m = match_items([line.row], [r for r in ordered_rows(p) if r.kind == "bill_line"]).get(line.row.id)
        if not m:
            continue
        r = next(r for r in p.rows if r.id == m.right)
        f = figs(r)
        ops[f"b{i}"] = Op(f.get("quantity"), f"quantity in {ctx.title(p)}, {line.name}", missing=f"{ctx.title(p)} shows no quantity for {line.name}", paper=p.id)
        parts.append(f"b{i}")
        if p is first and (serial(p) or 0) > 1:
            ops["start"] = Op(f.get("previous_quantity"), f"up to last bill in {ctx.title(p)}, {line.name}", missing=f"{ctx.title(p)} does not show what was billed before it", paper=p.id)
            parts.append("start")
    if gap:
        ops["gap"] = Op(None, "earlier bills", missing=gap)

    def add(v):
        return Fraction(v["now"]) + sum((Fraction(v[n]) for n in parts), Fraction(0))

    j = Judge(ops, lambda v: over(v, Fraction(v["upto"]) - add(v), ctx.s), ctx.s, ctx.worth(line), optional=RATES)
    yield finding("", j, {Result.PASS: "All bills add up", Result.NOTE: "The bills add up to a little more or less", Result.HOLD: "Up to date is more than all bills together", Result.ASK: "A quantity in an earlier bill is not proved yet"},
                  lambda v: [f"{len(ctx.earlier)} earlier bill{'s' * (len(ctx.earlier) > 1)} and this one" + (f" add up to {show(num(add(v.values)))} {line.unit or ''}." if not v.open and not v.idle else "."), f"Up to date in this bill: {said(j, 'upto')} {line.unit or ''}."]
                  + ([money_step(ctx, line, v.effect)] if not v.open else []), "bills", cannot="The bills can't be added up")


def _agreement_field(ctx: Papers, name: str):
    return next(((p, f) for p in ctx.of(K.AGREEMENT) if (f := fig(p, name))), (None, None))


def _any_advance(ctx: Papers) -> bool:
    return bool(_agreement_field(ctx, "advance_given")[1]) or any(money_field(p, n) for p in (ctx.last, ctx.bill) for n in ("advance_given", "advance_balance", "advance_recovered", "advance_recovered_upto"))


@rule("advance_recovered", "1", STAGE, "Is the advance being taken back?", [K.AGREEMENT, K.LAST_BILL, K.RUNNING_BILL],
      not_when="This is a running bill and no paper speaks of an advance.",
      blind_to="An advance that no paper in the file mentions.", per_line=False,
      skip=lambda ctx: not ctx.bill or not ctx.is_final and not _any_advance(ctx))
def advance_recovered(ctx: Papers):
    if not _any_advance(ctx):
        gone = [n for n, there in (("the agreement", ctx.of(K.AGREEMENT)), ("the last bill", ctx.last or ctx.is_first)) if not there]
        if gone:
            yield plain("", Result.CANNOT_CHECK, "Can't tell if an advance is still open", [f"Can't check: {' and '.join(gone)} {'are' if len(gone) > 1 else 'is'} not in the file."], [ctx.bill.id])
        else:
            yield plain("", Result.NOTE, "No paper speaks of an advance", ["Neither the agreement nor the last bill mentions one, so there is nothing to take back."], [ctx.bill.id])
        return
    ops: dict[str, Op] = {}
    bal, given = money_field(ctx.last, "advance_balance"), money_field(ctx.last, "advance_given")
    source, paper = given, ctx.last
    if not source:
        paper, source = _agreement_field(ctx, "advance_given")
    if not source and money_field(ctx.bill, "advance_given"):
        paper, source = ctx.bill, money_field(ctx.bill, "advance_given")
    if bal:
        ops["balance"] = Op(bal, "advance still open in the last bill", paper=ctx.last.id)
    else:
        ops["given"] = Op(source, "advance given", missing="no paper shows how much advance was given", paper=paper.id if paper else None)
        if not ctx.is_first:
            done = money_field(ctx.last, "advance_recovered_upto") or money_field(ctx.last, "advance_recovered")
            if not ctx.last:
                ops["done"] = Op(None, "advance recovered before", missing="the last bill is not in the file")
            elif done:
                ops["done"] = Op(done, "advance recovered before", paper=ctx.last.id)
    now = money_field(ctx.bill, "advance_recovered")
    ops["now"] = Op(now, "advance recovered in this bill", fixed=None if now else 0, paper=ctx.bill.id)
    written = money_field(ctx.bill, "advance_balance")
    if written:
        ops["left"] = Op(written, "advance still open after this bill", paper=ctx.bill.id)
    percent = _agreement_field(ctx, "advance_recovery_percent")
    base = money_field(ctx.bill, "total")
    if percent[1] and base and not ctx.is_final:
        ops |= {"percent": Op(percent[1], "recovery percent in the agreement", paper=percent[0].id), "total": Op(base, "total of this bill", paper=ctx.bill.id)}

    def open_before(v):
        return num(v["balance"]) if "balance" in ops else num(v["given"]) - (num(v["done"]) if "done" in ops else 0)

    def total(v):
        before, taken = open_before(v), num(v["now"])
        after = before - taken
        if ctx.is_final:
            return Effect(after, half_up(after), abs(after) <= ctx.s.total_step) if after else Effect()
        if "percent" in ops:
            short = min(before, half_up(num(v["total"]) * num(v["percent"]) / 100)) - taken
            if short > ctx.s.total_step:
                return Effect(short, half_up(short))
        if "left" in ops and abs(after - num(v["left"])) > ctx.s.total_step:
            gap = after - num(v["left"])
            return Effect(gap, half_up(gap))
        return Effect(real=before > 0 and taken == 0)

    j = Judge(ops, total, ctx.s, ctx.worth(None))

    def steps(v):
        ok = not v.open and not v.idle
        out = [f"Advance still open before this bill: {rupees(open_before(v.values)) if ok else '(not proved yet)'}.",
               f"Taken back in this bill: {said(j, 'now') if now else 'nothing is shown'}."]
        if ok and ctx.is_final and v.effect.qty > 0:
            out.append(f"This is the final bill, so {rupees(v.effect.money)} has to be taken off now.")
        elif ok and "percent" in ops:
            out.append(f"The agreement asks {said(j, 'percent')}% of each bill.")
        if ok and v.effect.qty > 0 and not ctx.is_final:
            out.append(f"Short by {rupees(v.effect.money)}.")
        if ok and v.effect.real:
            out.append("It has to be taken back before the final bill.")
        return out

    e = j.run().effect
    yield finding("", j, {Result.PASS: "Advance is taken back", Result.NOTE: "An advance is still open, and this bill takes nothing back" if e.real else "Advance recovery differs, no money to hold",
                          Result.HOLD: "Advance is not taken back" if ctx.is_final else "Too little of the advance is taken back", Result.ASK: "An advance figure is not proved yet"}, steps, "advance", cannot="Can't tell if an advance is still open")


@rule("deposit_deducted", "1", STAGE, "Is the security deposit held back?", [K.AGREEMENT, K.RUNNING_BILL],
      not_when="The agreement we have names no deposit percentage.",
      blind_to="A bank guarantee given instead of the deposit. Deposit taken in earlier bills.", per_line=False,
      skip=lambda ctx: not ctx.bill or not _agreement_field(ctx, "security_deposit_percent")[1])
def deposit_deducted(ctx: Papers):
    p, percent = _agreement_field(ctx, "security_deposit_percent")
    shown = money_field(ctx.bill, "security_deposit")
    ops = {"percent": Op(percent, "deposit percent in the agreement", paper=p.id), "total": Op(money_field(ctx.bill, "total"), "total of this bill", missing="the bill shows no total", paper=ctx.bill.id),
           "deposit": Op(shown, "security deposit in this bill", missing="the bill shows no security deposit line", fixed=0 if not shown and ctx.is_final else None, paper=ctx.bill.id)}

    def total(v):
        short = half_up(num(v["total"]) * num(v["percent"]) / 100) - num(v["deposit"])
        return Effect(short, short, abs(short) <= ctx.s.total_step) if short else Effect()

    j = Judge(ops, total, ctx.s, ctx.worth(None))
    yield finding("", j, {Result.PASS: "Security deposit is held back", Result.NOTE: "Security deposit differs, no money to hold", Result.HOLD: "Too little security deposit is held back", Result.ASK: "A deposit figure is not proved yet"},
                  lambda v: [f"Agreement: {said(j, 'percent')}% of each bill.", f"This bill: total {said(j, 'total')}, deposit {said(j, 'deposit')}."] + ([f"Short by {rupees(v.effect.money)}."] if v.effect.qty > 0 and not v.open else []), "deposit",
                  cannot="The security deposit can't be checked")
