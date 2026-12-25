"""Stage: running bill. The bill follows from the last bill, multiplies out, and adds up."""
from __future__ import annotations
import re
from fractions import Fraction
from ...links import fig, figs, ordered_rows
from ...types import Figure, Paper, Result
from ..base import K, RATES, Line, Papers, claims_nothing, finding, half_up, num, over, plain, rule, said
from ..judge import Effect, Judge, Op, read
from ..num import places, rounds_to, rupees, show
from .measurement import money_step

STAGE = "running_bill"

# Header and footer money may be typed as a field, or as a row with words beside it.
WORDS = {
    "total": r"^\W*(grand |bill |gross )?total\b(?!.*(up ?to|previous|last))", "upto_amount": r"total.*up ?to ?date|up ?to ?date.*total|value of work.*up ?to ?date",
    "previous_amount": r"(previous|last) (bill|payment)|previously paid|up ?to last bill", "net_payable": r"net (amount )?pay|net amount",
    "advance_recovered": r"recovery.*advance|advance.*recover", "advance_balance": r"advance.*(balance|outstanding)", "advance_given": r"^\W*mobili[sz]ation advance\W*(paid|given)?\W*$",
    "security_deposit": r"security deposit|retention",
}


def money_field(p: Paper | None, name: str) -> Figure | None:
    if p is None:
        return None
    if f := fig(p, name):
        return f
    for r in ordered_rows(p):
        if r.kind == "bill_line":
            continue
        f = figs(r)
        if name in f and name != "total":
            return f[name]
        if re.search(WORDS.get(name, r"$^"), r.description or "", re.I) or name == "total" and r.kind == "total" and not r.description:
            if x := f.get("amount") or f.get("total"):
                return x
    return None


@rule("previous_vs_last_bill", "1", STAGE, "Is \"up to last bill\" really what the last bill says?", [K.RUNNING_BILL, K.LAST_BILL],
      not_when="The bill has no \"up to last bill\" column.",
      blind_to="A last bill that was itself wrong.",
      skip=lambda ctx, line: not any("previous_quantity" in l.figs for l in ctx.lines))
def previous_vs_last_bill(ctx: Papers, line: Line):
    before = ctx.claim(line, "previous_quantity")
    label = f"up to date quantity in the last bill, {line.name}"
    absent = False
    if ctx.is_first:
        last = Op(None, label, fixed=0)
    elif not ctx.last:
        last = Op(None, label, missing="the last bill is not in the file")
    elif not line.last:
        last, absent = Op(None, label, fixed=0, paper=ctx.last.id), True
    elif not line.last_link.certain and not line.last_link.figures:
        last = Op(None, label, missing=f"it is not clear which line of the last bill {line.name} is", here=True)
    else:
        f = figs(line.last)
        last = Op(f.get("upto_quantity") or (f.get("quantity") if "previous_quantity" not in f else None), label, missing=f"the last bill shows no up to date quantity for {line.name}", paper=ctx.last.id)
    ops = {"last": last, "before": before, **ctx.rates(line), **ctx.link_ops(line.last_link)}

    def total(v):
        from ..judge import Cannot
        gap = Fraction(v["last"]) - Fraction(v["before"])
        if absent and gap:
            raise Cannot(f"the last bill has no line for {line.name}, but this bill says some was billed before")
        return over(v, gap, ctx.s)

    j = Judge(ops, total, ctx.s, ctx.worth(line), links=tuple(n for n in ops if n.startswith("link")), optional=RATES)

    def steps(v):
        name = ctx.title(ctx.last) if ctx.last else "Last bill"
        out = [f"{name}, up to date: {said(j, 'last')} {line.unit or ''}." if not absent and not ctx.is_first else ("This is the first bill, so nothing was billed before." if ctx.is_first else f"{name} has no line for {line.name}."),
               f"This bill, up to last bill: {said(j, 'before')} {line.unit or ''}."]
        if v.effect.qty and not v.open:
            if sorted(said(j, "last")) == sorted(said(j, "before")):
                out.append("The same digits in another order: it looks copied wrong.")
            if v.effect.qty > 0:
                out += [f"{show(v.effect.qty)} {line.unit or ''} already billed is not taken off, so it would be paid again.", money_step(ctx, line, v.effect)]
        return out

    e = j.run().effect
    yield finding("", j, {Result.PASS: "Last bill carried over rightly", Result.NOTE: "\"Up to last bill\" is higher than the last bill" if e.qty < 0 else "\"Up to last bill\" differs by very little",
                          Result.HOLD: "\"Up to last bill\" is lower than the last bill", Result.ASK: "A quantity from the last bill is not proved yet"}, steps, "bill", cannot="The last bill can't be compared")


@rule("upto_less_previous", "1", STAGE, "Is up to date minus last bill = this bill?", [K.RUNNING_BILL],
      not_when="The bill does not show all three quantity columns.",
      blind_to="Two columns changed by the same amount.",
      skip=lambda ctx, line: not all(any(n in l.figs for l in ctx.lines) for n in ("previous_quantity", "upto_quantity", "quantity")))
def upto_less_previous(ctx: Papers, line: Line):
    ops = {"upto": ctx.claim(line, "upto_quantity"), "before": ctx.claim(line, "previous_quantity"), "quantity": ctx.claim(line, "quantity"), **ctx.rates(line)}
    j = Judge(ops, lambda v: over(v, Fraction(v["quantity"]) - (Fraction(v["upto"]) - Fraction(v["before"])), ctx.s), ctx.s, ctx.worth(line), optional=RATES)

    def steps(v):
        out = [f"Up to date {said(j, 'upto')} - up to last bill {said(j, 'before')}" + (f" = {show(num(Fraction(v.values['upto']) - Fraction(v.values['before'])))}" if not v.open and not v.idle else "") + ".",
               f"The bill claims {said(j, 'quantity')}."]
        return out + ([money_step(ctx, line, v.effect)] if v.effect.qty > 0 and not v.open else [])

    yield finding("", j, {Result.PASS: "Up to date less last bill gives this bill", Result.NOTE: "Quantity columns differ, no money to hold" if j.run().effect.qty < 0 else "Quantity columns differ by very little",
                          Result.HOLD: "This bill claims more than up to date less last bill", Result.ASK: "A quantity in the bill is not proved yet"}, steps, "bill")


@rule("amount_vs_quantity_rate", "1", STAGE, "Is quantity x rate = amount?", [K.RUNNING_BILL],
      not_when="Never: every bill line is checked.",
      blind_to="A wrong quantity or rate that is multiplied rightly (other checks look at those).")
def amount_vs_quantity_rate(ctx: Papers, line: Line):
    ops = {"quantity": ctx.claim(line, "quantity"), "rate": ctx.claim(line, "rate"), "amount": ctx.claim(line, "amount")}

    def total(v):
        exact, a = Fraction(v["quantity"]) * Fraction(v["rate"]), num(v["amount"])
        if rounds_to(exact, a, 2) or places(a) == 0 and a == half_up(exact, 0):
            return Effect()
        gap = a - half_up(exact)
        return Effect(num(1 if gap > 0 else -1), gap, abs(gap) <= ctx.s.total_step)

    j = Judge(ops, total, ctx.s, ctx.worth(line))

    def steps(v):
        out = [f"{said(j, 'quantity')} x {said(j, 'rate')}" + (f" = {show(half_up(Fraction(v.values['quantity']) * Fraction(v.values['rate'])))}" if not v.open and not v.idle else "") + ".", f"The bill says {said(j, 'amount')}."]
        return out + ([f"That is {rupees(v.effect.money)} too much."] if (v.effect.money or 0) > 0 and not v.open else [])

    yield finding("", j, {Result.PASS: "Quantity times price gives the amount", Result.NOTE: "Amount is lower than quantity x rate" if (j.run().effect.money or 0) < 0 else "Amount differs by very little",
                          Result.HOLD: "The amount is higher than quantity times price", Result.ASK: "A number in this line is still unclear"}, steps, "amount")


# ------------------------------------------------------------------ the whole bill

@rule("bill_adds_up", "1", STAGE, "Do the lines add up to the total of the bill?", [K.RUNNING_BILL],
      not_when="The bill shows no total.", blind_to="A line that is missing from the bill.", per_line=False,
      skip=lambda ctx: not ctx.lines or not any(money_field(ctx.bill, n) for n in ("total", "upto_amount", "previous_amount")))
def bill_adds_up(ctx: Papers):
    for field, column, way in (("total", "amount", 1), ("upto_amount", "upto_amount", 1), ("previous_amount", "previous_amount", -1)):
        foot = money_field(ctx.bill, field)
        if not foot or not all(column in l.figs for l in ctx.lines):
            continue
        name = {"total": "total of this bill", "upto_amount": "total up to date", "previous_amount": "total up to last bill"}[field]
        ops = {"foot": Op(foot, name, paper=ctx.bill.id)} | {f"l{i}": Op(l.figs[column], f"{column.replace('_', ' ')}, {l.name}", paper=ctx.bill.id) for i, l in enumerate(ctx.lines)}

        def add(v):
            return sum((Fraction(v[f"l{i}"]) for i in range(len(ctx.lines))), Fraction(0))

        def total(v, way=way):
            gap = num((Fraction(v["foot"]) - add(v)) * way)
            return Effect(gap, half_up(gap), abs(gap) <= ctx.s.total_step) if gap else Effect()

        if ctx.bill.short_pages: ops["rest"] = Op(None, "a row that was not read", missing=ctx.short(K.RUNNING_BILL), here=True)
        j = Judge(ops, total, ctx.s, ctx.worth(None))
        yield finding(field, j, {Result.PASS: "The lines add up to the total", Result.NOTE: "The total is off by very little" if j.run().effect.tiny else "The total differs from the lines, no money to hold",
                                 Result.HOLD: "The total is higher than its lines" if way > 0 else "The total already billed is lower than its lines", Result.ASK: "A number in the total is still unclear"},
                      lambda v, j=j, name=name, foot=foot: [f"{len(ctx.lines)} lines" + (f" add up to {rupees(num(add(v.values)))}." if not v.open and not v.idle else " are added up."), f"The {name} is written as {said(j, 'foot')}."]
                      + ([f"Difference {rupees(abs(v.effect.money))}."] if v.effect.money and not v.open else []), "sum" if field == "total" else "sum_upto" if field == "upto_amount" else "sum_previous")


@rule("every_row_read", "1", STAGE, "Did Milaan read every row of the papers?", [K.RUNNING_BILL],
      not_when="Nobody said that a row is missing.", blind_to="A missing row that nobody has seen.", per_line=False, skip=lambda ctx: not any(p.short_pages for p in ctx.all))
def every_row_read(ctx: Papers):
    for p in ctx.all:
        for i in p.short_pages:
            yield plain(i, Result.CANNOT_CHECK, "A row is missing in what was read", [f"Somebody compared {ctx.page(p, i)} of {ctx.title(p)} with what Milaan read, and a row is missing."] + (["What this bill claims in all is more than the lines shown here."] if p.kind == K.RUNNING_BILL else ["Nothing is held because this paper seems to say too little."] if p.kind == K.MEASUREMENT_BOOK else [])
                        + ["Turn the page upright or add a sharper picture of it. When every row is there, say so in the menu of the page."], [p.id], route="look")


@rule("paid_before_vs_last_bill", "1", STAGE, "Is the amount already billed what the last bill says?", [K.RUNNING_BILL, K.LAST_BILL],
      not_when="The bill does not show the amount up to the last bill, or this is the first bill.", blind_to="Whether the last bill was really paid.", per_line=False,
      skip=lambda ctx: not ctx.bill or ctx.is_first or not money_field(ctx.bill, "previous_amount"))
def paid_before_vs_last_bill(ctx: Papers):
    last = money_field(ctx.last, "upto_amount") or (money_field(ctx.last, "total") if ctx.last and not money_field(ctx.last, "previous_amount") else None)
    ops = {"last": Op(last, "total up to date in the last bill", missing="the last bill shows no total up to date" if ctx.last else "the last bill is not in the file", paper=ctx.last.id if ctx.last else None),
           "before": Op(money_field(ctx.bill, "previous_amount"), "total up to last bill", paper=ctx.bill.id)}

    def total(v):
        gap = num(v["last"]) - num(v["before"])
        return Effect(gap, half_up(gap), abs(gap) <= ctx.s.total_step) if gap else Effect()

    j = Judge(ops, total, ctx.s, ctx.worth(None))
    yield finding("", j, {Result.PASS: "Amount already billed is right", Result.NOTE: "Amount already billed differs, no money to hold", Result.HOLD: "Amount already billed is lower than the last bill", Result.ASK: "An amount from the last bill is not proved yet"},
                  lambda v: [f"Last bill, total up to date: {said(j, 'last')}.", f"This bill takes off: {said(j, 'before')}."] + ([f"{rupees(v.effect.money)} would be paid a second time."] if v.effect.qty > 0 and not v.open else []),
                  "paid_before", cannot="The amount already billed can't be compared")


@rule("total_less_previous", "1", STAGE, "Is total up to date minus last bill = this bill, in rupees?", [K.RUNNING_BILL],
      not_when="The bill does not show all three totals.", blind_to="Two totals changed by the same amount.", per_line=False,
      skip=lambda ctx: not all(money_field(ctx.bill, n) for n in ("total", "upto_amount", "previous_amount")))
def total_less_previous(ctx: Papers):
    ops = {n: Op(money_field(ctx.bill, n), t, paper=ctx.bill.id) for n, t in (("upto_amount", "total up to date"), ("previous_amount", "total up to last bill"), ("total", "total of this bill"))}

    def total(v):
        gap = num(v["total"]) - (num(v["upto_amount"]) - num(v["previous_amount"]))
        return Effect(gap, half_up(gap), abs(gap) <= ctx.s.total_step) if gap else Effect()

    j = Judge(ops, total, ctx.s, ctx.worth(None))
    yield finding("", j, {Result.PASS: "Total up to date less last bill gives this bill", Result.NOTE: "The three totals differ, no money to hold", Result.HOLD: "This bill's total is higher than up to date less last bill", Result.ASK: "A total is not proved yet"},
                  lambda v: [f"Up to date {said(j, 'upto_amount')} - last bill {said(j, 'previous_amount')}" + (f" = {show(num(v.values['upto_amount']) - num(v.values['previous_amount']))}" if not v.open and not v.idle else "") + ".", f"This bill: {said(j, 'total')}."]
                  + ([f"Difference {rupees(abs(v.effect.money))}."] if v.effect.money and not v.open else []), "sum")


ADDS = re.compile(r"^(gst|cgst|sgst|igst|tax_gst)(_amount)?$")
TAKES = re.compile(r"^(income_tax|tds|it|gst_tds|tds_gst|labour_cess|cess|royalty|water_charges?|withheld|penalty|other_deductions?|insurance|security_deposit|advance_recovered|welfare_fund)(_amount)?$")


@rule("net_payable", "1", STAGE, "Is the net amount the total less the deductions shown?", [K.RUNNING_BILL],
      not_when="The bill shows no net amount.", blind_to="A deduction that should be there and is not named anywhere. Whether the tax rate is right.", per_line=False,
      skip=lambda ctx: not ctx.bill or not fig(ctx.bill, "net_payable") or not money_field(ctx.bill, "total"))
def net_payable(ctx: Papers):
    f = figs(ctx.bill)
    known = {"total", "upto_amount", "previous_amount", "net_payable", "bill_no", "date", "advance_given", "advance_balance", "advance_recovered_upto", "invoice_no", "final", "first_page", "agreement_no", "deductions_total"}
    plus, minus = [n for n in f if ADDS.match(n)], [n for n in f if TAKES.match(n)]
    other = [n for n in f if n not in known and n not in plus + minus and "#" not in n and "percent" not in n and f[n].value is not None]
    ops = {"total": Op(money_field(ctx.bill, "total"), "total of this bill", paper=ctx.bill.id), "net": Op(f["net_payable"], "net amount", paper=ctx.bill.id)} | {n: Op(f[n], n.replace("_", " "), paper=ctx.bill.id) for n in plus + minus}

    def total(v):
        from ..judge import Cannot
        gap = num(v["net"]) - (num(v["total"]) + sum(num(v[n]) for n in plus) - sum(num(v[n]) for n in minus))
        if gap and other:
            raise Cannot(f"we don't know if {', '.join(x.replace('_', ' ') for x in other[:3])} is added or taken off")
        return Effect(gap, half_up(gap), abs(gap) <= ctx.s.total_step) if gap else Effect()

    j = Judge(ops, total, ctx.s, ctx.worth(None))
    yield finding("", j, {Result.PASS: "Net amount follows from the total", Result.NOTE: "Net amount differs, no money to hold", Result.HOLD: "Net amount is higher than the total less deductions", Result.ASK: "A number in the final amount is still unclear"},
                  lambda v: [f"Total {said(j, 'total')}" + "".join(f" + {n.replace('_', ' ')} {said(j, n)}" for n in plus) + "".join(f" - {n.replace('_', ' ')} {said(j, n)}" for n in minus) + ".", f"Net amount written: {said(j, 'net')}."]
                  + ([f"Difference {rupees(abs(v.effect.money))}."] if v.effect.money and not v.open else []), "net")
