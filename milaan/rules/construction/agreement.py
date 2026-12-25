"""Stage: agreement. Is the line billed at the agreed rate and unit, and inside the agreed quantity?"""
from __future__ import annotations
from ...links import fig, figs, norm_unit, proved
from ...types import Candidate, Result, Row
from ..base import K, RATES, Finding, Line, Papers, claims_nothing, finding, num, over, plain, rule, said
from ..judge import Effect, Judge, Op
from ..num import half_up, rupees, show

STAGE = "agreement"


@rule("item_in_agreement", "1", STAGE, "Is this item in the agreement?", [K.AGREEMENT],
      not_when="The agreement is not in the file (the rate check says so), or the line claims nothing.",
      blind_to="Whether an extra item was approved in a letter we were not given.",
      skip=lambda ctx, line: not ctx.agreed_rows or bool(line.agreed) or claims_nothing(ctx, line))
def item_in_agreement(ctx: Papers, line: Line):
    yield plain("", Result.CANNOT_CHECK, "This item is not in the agreement we have",
                [f"The bill claims {line.name}: {line.row.description}.", "No line of the agreement has this number, or these words and this unit.",
                 "An extra item needs its own approval and rate. That paper is not in the file."], [line.paper.id, *[p.id for p in ctx.of(K.AGREEMENT)]])


@rule("rate_vs_agreement", "1", STAGE, "Is the rate in the bill the agreed rate?", [K.AGREEMENT, K.RUNNING_BILL],
      not_when="The line claims nothing, or the item is not in the agreement.",
      blind_to="A rate that is wrong in the agreement itself, a tender percentage above or below, an approved part rate.",
      skip=lambda ctx, line: claims_nothing(ctx, line) or bool(ctx.agreed_rows and not line.agreed))
def rate_vs_agreement(ctx: Papers, line: Line):
    ops = {**ctx.rates(line), "quantity": ctx.claim(line, "quantity"), **ctx.link_ops(line.agreed_link)}

    def total(v):
        gap = num(v["claimed_rate"]) - num(v["agreed_rate"])
        return Effect(gap, half_up(gap * num(v["quantity"]))) if gap else Effect()

    j = Judge(ops, total, ctx.s, ctx.worth(line), links=tuple(n for n in ops if n.startswith("link")))

    def steps(v):
        a, c = said(j, "agreed_rate"), said(j, "claimed_rate")
        out = [f"Agreement: {a} per {line.unit or 'unit'}.", f"Bill: {c} per {line.unit or 'unit'}."]
        if line.agreed_link and line.agreed_link.certain and "number" not in line.agreed_link.why.split(";")[0]:
            out.insert(0, f"Matched by {line.agreed_link.why}: agreement item {line.agreed.item_no or '(no number)'}.")
        if v.effect.qty:
            if sorted(a.replace(",", "")) == sorted(c.replace(",", "")) and a != c:
                out.append("The same digits in another order: it looks copied with two digits swapped.")
            out.append(f"Difference {show(abs(v.effect.qty))} x {said(j, 'quantity')} = {rupees(abs(v.effect.money or 0))}.")
        return out

    yield finding("", j, {Result.PASS: "Rate is the agreed rate", Result.NOTE: "Rate differs from the agreement, no money to hold" if (j.run().effect.money or 0) < 0 else "Rate differs a little from the agreement",
                          Result.HOLD: "Rate is higher than the agreement", Result.ASK: "A rate is not proved yet"}, steps, "rate")


def _unit_op(ctx: Papers, row: Row | None, whose: str, paper: str | None) -> Op:
    role = f"unit in the {whose}"
    f = figs(row) if row else {}
    if "unit" in f:
        return Op(f["unit"], role, "text", paper=paper)
    named = [x for k in ("quantity", "upto_quantity", "previous_quantity", "quantity_limit", "rate") if (x := f.get(k)) and x.unit]
    if named:                      # the unit stands in the head of a column, so any proved figure of the row will do
        x = next((x for x in named if proved(x)), named[0])
        u = x.unit.split("/")[-1].removeprefix("per ")
        return Op(x.model_copy(update={"text": u, "value": None, "candidates": [] if proved(x) else [Candidate(text=u, p=.5)]}), role, "text", paper=paper)
    return Op(None, role, "text", paper=paper)


@rule("unit_vs_agreement", "1", STAGE, "Is the unit in the bill the agreed unit?", [K.AGREEMENT, K.RUNNING_BILL],
      not_when="The line claims nothing, or the item is not matched to an agreement line.",
      blind_to="A right unit with a quantity worked out in another one.",
      skip=lambda ctx, line: claims_nothing(ctx, line) or not line.agreed)
def unit_vs_agreement(ctx: Papers, line: Line):
    a, b = _unit_op(ctx, line.agreed, "agreement", ctx.owner[line.agreed.id].id), _unit_op(ctx, line.row, "bill", line.paper.id)
    if a.fig is None or b.fig is None:
        yield plain("", Result.NOTE, "The unit could not be compared", [f"The {'agreement' if a.fig is None else 'bill'} does not name a unit for {line.name}."], [x.paper for x in (a, b)])
        return
    if not (proved(a.fig) and proved(b.fig)) and "unit" not in {**figs(line.agreed), **line.figs} and norm_unit(a.fig.text) == norm_unit(b.fig.text):
        yield plain("", Result.NOTE, "Unit is the same, but only read, not proved", [f"Agreement: {a.fig.text}. Bill: {b.fig.text}.", "The unit stands beside a figure that is not proved yet."], [a.paper, b.paper])
        return
    if norm_unit(a.fig.text) != norm_unit(b.fig.text) and (once := [w for w, x in (("agreement", a), ("bill", b)) if x.fig.unit_seen is not True and x.fig.read_by != "person"]):      # a word no sum can prove: money is not held on one look at it
        yield plain("", Result.CANNOT_CHECK, "The units seem to differ, please look at the two papers",
                    [f"Agreement: {a.fig.text}. Bill: {b.fig.text}.", f"In the {' and the '.join(once)} the unit was not seen a second time by a look at that line alone, so no money is held on it."], [a.paper, b.paper], route="look")
        return
    ops = {"agreed_unit": a, "claimed_unit": b, "amount": ctx.claim(line, "amount"), **ctx.link_ops(line.agreed_link)}

    def total(v):
        same = norm_unit(v["agreed_unit"]) == norm_unit(v["claimed_unit"])
        return Effect() if same else Effect(num(1), num(v["amount"]))

    j = Judge(ops, total, ctx.s, ctx.worth(line), links=tuple(n for n in ops if n.startswith("link")), optional=("amount",))
    yield finding("", j, {Result.PASS: "Unit is the agreed unit", Result.HOLD: "The unit is not the agreed unit", Result.ASK: "A unit is not proved yet"},
                  lambda v: [f"Agreement: {said(j, 'agreed_unit')}. Bill: {said(j, 'claimed_unit')}."]
                  + (["The agreed rate can't be used on another unit, so no part of the amount is supported until this is settled."] if v.effect.qty else []), "line")


@rule("quantity_limit", "1", STAGE, "Is the quantity up to date inside the agreed quantity?", [K.AGREEMENT, K.RUNNING_BILL],
      not_when="The line claims nothing, or the item is not in the agreement.",
      blind_to="An increase that was sanctioned in a letter we were not given.",
      skip=lambda ctx, line: claims_nothing(ctx, line) or bool(ctx.agreed_rows and not line.agreed))
def quantity_limit(ctx: Papers, line: Line):
    limit = ctx.agreed(line, "quantity_limit", "quantity")
    percent = None
    if not (line.agreed and fig(line.agreed, "quantity_limit")):
        f = fig(line.agreed, "quantity_limit_percent") or next((x for p in ctx.of(K.AGREEMENT) if (x := fig(p, "quantity_limit_percent"))), None)
        percent = Op(f, "percent allowed above the agreement quantity", fixed=None if f else ctx.s.quantity_limit_percent)
    ops = {"limit": limit, "quantity": ctx.claim(line, "quantity"), **ctx.rates(line), **ctx.link_ops(line.agreed_link)}
    if percent:
        ops["percent"] = percent
    if "upto_quantity" in line.figs:
        ops["upto"] = ctx.claim(line, "upto_quantity")
    elif "previous_quantity" in line.figs:
        ops["before"] = ctx.claim(line, "previous_quantity")
    elif not ctx.is_first:
        ops["before"] = Op(fig(line.last, "upto_quantity", "quantity"), f"up to date quantity in the last bill, {line.name}",
                           missing=f"no paper shows how much of {line.name} was billed before", paper=ctx.last.id if ctx.last else None)

    if "upto" in ops and line.last:            # the bill may have copied its "up to last bill" figure wrongly
        ops["paid"] = Op(fig(line.last, "upto_quantity", "quantity"), f"up to date quantity in the last bill, {line.name}", missing=f"the last bill does not show {line.name}", paper=ctx.last.id if ctx.last else None)

    def top(v):
        return num(v["limit"]) * (100 + (num(v["percent"]) if percent else 0)) / 100

    def total(v):
        upto = num(v["upto"]) if "upto" in ops else num(v["quantity"]) + (num(v["before"]) if "before" in ops else 0)
        if "paid" in ops and (paid := v.maybe("paid")) is not None:
            upto = max(upto, num(paid) + num(v["quantity"]))
        extra = upto - top(v)
        return over(v, min(extra, num(v["quantity"])), ctx.s, tiny=extra <= ctx.s.qty_step) if extra > 0 else Effect()

    j = Judge(ops, total, ctx.s, ctx.worth(line), links=tuple(n for n in ops if n.startswith("link")), optional=(*RATES, "paid"))

    def steps(v):
        p = said(j, "percent") if percent else "0"
        done = said(j, "upto") if "upto" in ops else f"{said(j, 'before') if 'before' in ops else '0'} before + {said(j, 'quantity')} now"
        out = [f"Agreement quantity: {said(j, 'limit')} {line.unit or ''}" + (f", plus {p}% allowed." if p not in ("0",) else ", nothing allowed above it."), f"Billed up to date: {done} {line.unit or ''}."]
        if "paid" in ops and "previous_quantity" in line.figs and said(j, "paid") != (line.figs["previous_quantity"].text or ""):
            out.append(f"The last bill already had {said(j, 'paid')} {line.unit or ''}, so {said(j, 'paid')} + {said(j, 'quantity')} counts.")
        if v.effect.qty > 0:
            out.append(f"Above the limit, inside this bill: {show(v.effect.qty)} {line.unit or ''}. An approval for the extra quantity is needed.")
        return out

    yield finding("", j, {Result.PASS: "Quantity is inside the agreement", Result.NOTE: "Quantity is a hair above the agreement", Result.HOLD: "Quantity is above the agreement",
                          Result.ASK: "A figure for the quantity limit is not proved yet"}, steps, "limit")
