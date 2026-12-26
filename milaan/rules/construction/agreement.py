"""Stage: agreement. Is the line billed at the agreed rate and unit, and inside the agreed quantity?"""
from __future__ import annotations
import re
from ...links import fig, figs, norm_unit, proved
from ...types import Candidate, Result, Row
from ..base import K, RATES, Finding, Line, Papers, claims_nothing, finding, num, over, plain, rule, said
from ..judge import Effect, Judge, Op
from ..num import half_up, rupees, show

STAGE = "agreement"


def same_rate(ctx: Papers, line: Line) -> Row | None:
    """The one item of the agreement that has exactly the rate of this line. A hint for a person, never a match by itself: two kinds of work can cost the same."""
    mine = line.figs.get("rate")
    if not proved(mine) or not mine.value: return None
    have = [r for r in ctx.agreed_rows if r.item_no and (f := fig(r, "rate", "agreed_rate")) and f.value == mine.value]
    return have[0] if len({r.item_no for r in have}) == 1 else None


@rule("item_in_agreement", "1", STAGE, "Is this item in the agreement?", [K.AGREEMENT],
      not_when="The agreement is not in the file (the rate check says so), or the line claims nothing.",
      blind_to="Whether an extra item was approved in a letter we were not given.",
      skip=lambda ctx, line: not ctx.agreed_rows or bool(line.agreed) or claims_nothing(ctx, line))
def item_in_agreement(ctx: Papers, line: Line):
    papers = [line.paper.id, *[p.id for p in ctx.of(K.AGREEMENT)]]
    if line.nameless:      # nothing to look for: that says something about the reading, and nothing about the contractor
        k = same_rate(ctx, line); yield plain("", Result.CANNOT_CHECK, "This line could not be linked to an item of the agreement",
                [f"No item number and no words were read in {line.name.removeprefix('the line in ')}, so there was nothing to look for in the agreement.", *([f"One item of the agreement has exactly the same rate: item {k.item_no}{', ' + k.description[:80] if k.description.strip() else ''}."] if k else []), "A person can say which item it is."], papers, route="look")
        return
    yield plain("", Result.CANNOT_CHECK, "This item was not found in the agreement we have",
                [f"The bill claims {line.name}" + (f": {line.row.description}." if line.row.description.strip() and line.row.item_no else "."), "No line that was read in the agreement has this number, or these words and this unit.", *([f"One item of the agreement has exactly the same rate: item {k.item_no}."] if (k := same_rate(ctx, line)) else []),
                 *([f"The agreement was not read in full: {gap}."] if (gap := ctx.short(K.AGREEMENT)) else []), "If it is an extra item, it needs its own approval and rate, and that paper is not in the file."], papers)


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

    yield finding("", j, {Result.PASS: "The price is the agreed price", Result.NOTE: "Rate differs from the agreement, no money to hold" if (j.run().effect.money or 0) < 0 else "Rate differs a little from the agreement",
                          Result.HOLD: "The price is higher than agreed", Result.ASK: "A price is still unclear"}, steps, "rate")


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


UNITS = {"cum": "cubic metre", "sqm": "square metre", "m": "metre", "rmt": "metre", "kg": "kilogram", "tonne": "tonne", "mt": "tonne", "nos": "piece", "each": "piece", "no": "piece"}


def _per(text: str) -> str: return UNITS.get(norm_unit(text) or "", text)


def _two(agreed: str, billed: str) -> str:
    """What the two papers say, in words somebody outside the trade knows."""
    if open_ := [w for w, t in (("agreement", agreed), ("bill", billed)) if "proved" in t]: return f"The unit in the {' and the '.join(open_)} is not clear yet."
    a, b = _per(agreed), _per(billed); return f"The agreement and the bill both use a price per {a}." if a == b else f"The agreed price is per {a}. The bill uses it per {b}."


def _cut(a: str | None, b: str | None) -> bool:
    """One unit is the beginning or the end of the other, and they mean different things: "m" and "Sq.m", "t" and "mt"."""
    x, y = sorted((re.sub(r"[^a-z\u0900-\u097f]", "", (t or "").lower()) for t in (a, b)), key=len)
    return bool(x) and x != y and norm_unit(a) != norm_unit(b) and (y.endswith(x) or y.startswith(x))


@rule("unit_vs_agreement", "1", STAGE, "Is the unit in the bill the agreed unit?", [K.AGREEMENT, K.RUNNING_BILL],
      not_when="The line claims nothing, or the item is not matched to an agreement line.",
      blind_to="A right unit with a quantity worked out in another one. Metre against square metre is asked, not held.",
      skip=lambda ctx, line: claims_nothing(ctx, line) or not line.agreed)
def unit_vs_agreement(ctx: Papers, line: Line):
    a, b = _unit_op(ctx, line.agreed, "agreement", ctx.owner[line.agreed.id].id), _unit_op(ctx, line.row, "bill", line.paper.id)
    if (k := line.agreed_link) and not k.certain and not k.figures:       # the words, or the figures, of this row belong to another item: its unit says nothing about this one
        yield plain("", Result.CANNOT_CHECK, "It is not clear which agreed item this is", [f"{line.name[:1].upper()}{line.name[1:]}: {k.why}.", "Please look at the two papers."], [a.paper, b.paper], route="look")
        return
    if a.fig is None or b.fig is None:
        yield plain("", Result.NOTE, "The unit could not be compared", [f"The {'agreement' if a.fig is None else 'bill'} does not name a unit for {line.name}."], [x.paper for x in (a, b)])
        return
    if not (proved(a.fig) and proved(b.fig)) and "unit" not in {**figs(line.agreed), **line.figs} and norm_unit(a.fig.text) == norm_unit(b.fig.text):
        yield plain("", Result.NOTE, "Unit is the same, but only read, not proved", [f"Both papers count in {_per(a.fig.text)}s.", "The unit stands beside a figure that is not proved yet."], [a.paper, b.paper])
        return
    if norm_unit(a.fig.text) != norm_unit(b.fig.text) and (once := [w for w, x in (("agreement", a), ("bill", b)) if x.fig.unit_seen is not True and x.fig.read_by != "person"]):      # a word no sum can prove: money is not held on one look at it
        yield plain("", Result.CANNOT_CHECK, "The units seem to differ, please look at the two papers",
                    [_two(a.fig.text, b.fig.text), f"In the {' and the '.join(once)} the unit was not seen a second time by a look at that line alone, so no money is held on it."], [a.paper, b.paper], route="look")
        return
    if _cut(a.fig.text, b.fig.text):   # "m" can be what is left of "Sq.m" at the edge of a cut-out, or a real change of unit. Only a person can say
        yield plain("", Result.CANNOT_CHECK, "The units seem to differ, please look at the two papers",
                    [_two(a.fig.text, b.fig.text), "The shorter of the two may be a part of the longer one, so no money is held on it."], [a.paper, b.paper], route="look")
        return
    ops = {"agreed_unit": a, "claimed_unit": b, "amount": ctx.claim(line, "amount"), **ctx.link_ops(line.agreed_link)}

    def total(v):
        same = norm_unit(v["agreed_unit"]) == norm_unit(v["claimed_unit"])
        return Effect() if same else Effect(num(1), num(v["amount"]))

    j = Judge(ops, total, ctx.s, ctx.worth(line), links=tuple(n for n in ops if n.startswith("link")), optional=("amount",))
    yield finding("", j, {Result.PASS: "Counted in the agreed unit", Result.HOLD: "Billed in a different unit than agreed", Result.ASK: "A unit is still unclear"},
                  lambda v: [_two(said(j, "agreed_unit"), said(j, "claimed_unit"))]
                  + (["A price for one unit can't be used for another, so none of this amount is supported until that is settled."] if v.effect.qty else []), "line")


@rule("quantity_limit", "1", STAGE, "Is the quantity up to date inside the agreed quantity?", [K.AGREEMENT, K.RUNNING_BILL],
      not_when="The line claims nothing, or the item is not in the agreement.",
      blind_to="An increase that was sanctioned in a letter we were not given.",
      skip=lambda ctx, line: claims_nothing(ctx, line) or bool(ctx.agreed_rows and not line.agreed))
def quantity_limit(ctx: Papers, line: Line):
    limit = ctx.agreed(line, "quantity_limit", "quantity", "qty_agreement")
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

    yield finding("", j, {Result.PASS: "Within the quantity that was agreed", Result.NOTE: "Quantity is a hair above the agreement", Result.HOLD: "Quantity is above the agreement",
                          Result.ASK: "The agreed quantity is still unclear"}, steps, "limit")
