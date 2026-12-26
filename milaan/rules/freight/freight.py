"""Stage: freight. Each line of the transporter's bill against the lorry receipt and the rate contract."""
from __future__ import annotations
import re
from collections.abc import Callable
from dataclasses import dataclass, field
from fractions import Fraction
from ...links import everywhere, fig, figs, many, norm_unit, ordered_papers, ordered_rows
from ...types import Figure, Paper, PaperKind, Result, Row
from ..base import RATES, Papers, Rule, finding, half_up, num, over, plain, rule, said
from ..construction.running_bill import amount_vs_quantity_rate, bill_adds_up
from ..judge import Cannot, Effect, Judge, Op, read
from ..num import rupees, show
from ..settings import Settings

STAGE = "freight"
K = PaperKind


@dataclass
class Trip:
    """One line of the freight bill. Same shape as a construction line, so amount and total use the same rules."""
    row: Row
    paper: Paper
    figs: dict[str, Figure]
    item: str = ""
    segs: list = field(default_factory=list)
    agreed: Row | None = None
    receipt: tuple[Paper, Row | None] | None = None
    unit: str | None = None
    agreed_link: None = None
    place: str = ""
    nameless = False

    @property
    def name(self) -> str:
        f = self.figs.get("lr_no")
        return f"receipt {f.text}" if f and f.text and read(Op(f, "", "id"), Settings()).proven else f"line {self.row.item_no or self.row.order}"


class Freight(Papers):
    def __init__(self, papers: list[Paper], s: Settings):
        self.s, self.all = s, ordered_papers(papers)
        self.owner = {r.id: p for p in self.all for r in p.rows}
        bills = self.of(K.FREIGHT_BILL) or self.of(K.RUNNING_BILL)
        self.bill = bills[-1] if bills else None
        self.bill_no, self.last = None, None
        self.earlier = self.of(K.LAST_BILL) + [b for b in bills if b is not self.bill]
        self.contract = [(p, r) for p in self.of(K.RATE_CONTRACT) for r in ordered_rows(p) if r.kind == "rate_line"]
        # One receipt per paper, or several rows in one paper.
        self.receipts: list[tuple[Paper, Row | None]] = []
        for p in self.of(K.LORRY_RECEIPT):
            rows = [r for r in ordered_rows(p) if "lr_no" in figs(r)]
            self.receipts += [(p, r) for r in rows] if rows else [(p, None)]
        self.lines: list[Trip] = []
        for r in ordered_rows(self.bill) if self.bill else []:
            if r.kind == "bill_line":
                f = figs(r)
                f.setdefault("quantity", f["weight"]) if "weight" in f else None
                f.setdefault("weight", f["quantity"]) if "quantity" in f else None
                self.lines.append(Trip(r, self.bill, f, unit=norm_unit(f["weight"].unit) if "weight" in f else None))

    is_final = False

    def of_receipt(self, rec: tuple[Paper, Row | None], name: str) -> Figure | None:
        p, r = rec
        return (fig(r, name) if r else None) or fig(p, name) or next((x for q in ordered_rows(p) if r is None and (x := fig(q, name))), None)

    def rates(self, line) -> dict[str, Op]:
        """The lower of the billed rate and the contract rate prices a weight, so one trip is never charged twice."""
        ops = {"claimed_rate": self.claim(line, "rate")}
        rec, _, sure = _link(self, line)
        row = _contract_row(self, line, rec) if rec and sure else None
        if row:
            ops["agreed_rate"] = Op(fig(row[1], "rate"), "rate in the contract", paper=row[0].id)
        return ops

    def slip(self, rec: tuple[Paper, Row | None]) -> str:
        f = self.of_receipt(rec, "lr_no")
        return f"Lorry receipt {f.text}" if f and f.text else self.title(rec[0])


def find_receipt(ctx: Freight, line: Trip) -> tuple[list[tuple[Paper, Row | None]], list[tuple[Paper, Row | None]], Op]:
    """(certain matches, possible matches, the number on the bill line)"""
    me = Op(line.figs.get("lr_no"), f"receipt number, line {line.row.item_no or line.row.order}", "id", missing="the bill line names no lorry receipt", paper=line.paper.id)
    a = read(me, ctx.s)
    sure, maybe = [], []
    for rec in ctx.receipts:
        b = read(Op(ctx.of_receipt(rec, "lr_no"), "", "id"), ctx.s)
        if a.proven and b.proven:
            if a.options[0][0] == b.options[0][0]:
                sure.append(rec)
        elif not a.blocked and not b.blocked and {x for x, _ in a.options} & {x for x, _ in b.options}:
            maybe.append(rec)
    return sure, maybe, me


def _link(ctx: Freight, line: Trip) -> tuple[tuple[Paper, Row | None] | None, dict[str, Op], bool]:
    """(receipt, figures that join it to the line, is the join proved)"""
    sure, maybe, me = find_receipt(ctx, line)
    rec = sure[0] if sure else maybe[0] if maybe else None
    if not rec:
        return None, {"line_no": me}, False
    return rec, {"line_no": me, "slip_no": Op(ctx.of_receipt(rec, "lr_no"), f"receipt number on {ctx.title(rec[0])}", "id", paper=rec[0].id)}, bool(sure)


@rule("receipt_present", "1", STAGE, "Is the lorry receipt for this trip in the file?", [K.LORRY_RECEIPT, K.FREIGHT_BILL],
      not_when="Never: every line needs its receipt.", blind_to="A receipt that is not genuine.")
def receipt_present(ctx: Freight, line: Trip):
    rec, ops, sure = _link(ctx, line)
    if rec is None:
        me = read(ops["line_no"], ctx.s)
        vague = [o for r in ctx.receipts if read(o := Op(ctx.of_receipt(r, "lr_no"), f"receipt number on {ctx.title(r[0])}", "id", paper=r[0].id), ctx.s).loose]
        if me.blocked or me.proven and not vague:
            why = me.blocked or f"no lorry receipt with number {said(Judge(ops, lambda v: Effect(), ctx.s), 'line_no')} is in the file"
            f = plain("", Result.CANNOT_CHECK, "The lorry receipt is missing", [f"Can't check: {why}.", "A missing receipt is not proof of a false trip. Ask for it."], [line.paper.id])
            f.figures = [ops["line_no"].fig.id] if ops["line_no"].fig else []
            yield f
            return
        ops |= {f"maybe{i}": o for i, o in enumerate(vague)}

    def total(v):
        for n in ops:
            v[n]
        if rec is not None and v["line_no"] != v["slip_no"]:
            raise Cannot("no lorry receipt with this number is in the file")
        return Effect()

    j = Judge(ops, total, ctx.s, ctx.worth(line), links=tuple(ops))
    yield finding("", j, {Result.PASS: "Lorry receipt is in the file", Result.ASK: "A receipt number is not proved yet", Result.HOLD: ""}, lambda v: [f"Bill line: receipt {said(j, 'line_no')}.", f"Receipt: {said(j, 'slip_no')}." if rec else ""], "other",
                  cannot="The lorry receipt is missing")


def _no_receipt(ctx: Freight, line: Trip) -> bool:
    return _link(ctx, line)[0] is None


def _scale(a: str | None, b: str | None) -> Fraction:
    """Turns weight in unit a into unit b."""
    return {("kg", "mt"): Fraction(1, 1000), ("mt", "kg"): Fraction(1000)}.get((a, b), Fraction(1))


@rule("weight_vs_receipt", "1", STAGE, "Is the billed weight the weight on the receipt?", [K.LORRY_RECEIPT, K.FREIGHT_BILL],
      not_when="The receipt is not in the file (another check says so), or the rate is for the whole trip.",
      blind_to="A receipt that was itself written with a wrong weight.",
      skip=lambda ctx, line: _no_receipt(ctx, line) or line.unit == "trip")
def weight_vs_receipt(ctx: Freight, line: Trip):
    rec, ops, _ = _link(ctx, line)
    w = ctx.of_receipt(rec, "weight") or ctx.of_receipt(rec, "quantity")
    slip = ctx.slip(rec)
    k = _scale(norm_unit(w.unit) if w else None, line.unit)
    ops |= {"slip_weight": Op(w, f"weight on {slip}", missing=f"{slip} shows no weight", paper=rec[0].id), "weight": Op(line.figs.get("weight"), f"weight in the bill, {line.name}", missing="the bill line shows no weight", paper=line.paper.id),
            **ctx.rates(line)}
    row = _contract_row(ctx, line, rec)
    low = fig(row[1], "minimum_weight") if row else None
    if low:
        ops["minimum"] = Op(low, "minimum weight in the rate contract", paper=row[0].id)

    def total(v):
        real, billed = Fraction(v["slip_weight"]) * k, Fraction(v["weight"])
        if billed > real and "minimum" in ops:
            real = max(real, Fraction(v["minimum"]) * _scale(norm_unit(low.unit), line.unit))
        return over(v, billed - real, ctx.s, tiny=False)

    j = Judge(ops, total, ctx.s, ctx.worth(line), links=("line_no", "slip_no"), optional=RATES)
    yield finding("", j, {Result.PASS: "Weight is the weight on the receipt", Result.NOTE: "Billed weight is lower than the receipt" if j.run().effect.qty < 0 else "Weight differs by very little",
                          Result.HOLD: "Billed weight is higher than the receipt", Result.ASK: "A weight is not proved yet"},
                  lambda v: [f"{slip}: {said(j, 'slip_weight')} {w.unit or '' if w else ''}.", f"Bill: {said(j, 'weight')} {line.unit or ''}."]
                  + ([f"{show(v.effect.qty)} {line.unit or ''} too much" + (f" = {rupees(v.effect.money)}." if v.effect.money is not None else ".")] if v.effect.qty > 0 and not v.open else []), "weight")


def _towns(text: str | None) -> str:
    return re.sub(r"[^a-z0-9]", "", (text or "").lower())


def _ends(holder: Row | Paper | None, get: Callable[[str], Figure | None] | None = None) -> dict[str, Figure | None]:
    get = get or (lambda n: fig(holder, n))
    a, b, r = get("origin"), get("destination"), get("route")
    if (a is None or b is None) and r is not None and r.text:
        parts = re.split(r"\s*(?:\bto\b|->|→|–|-)\s*", r.text, maxsplit=1)
        if len(parts) == 2:
            a, b = (r.model_copy(update={"text": t, "value": None, "candidates": []}) for t in parts)
    return {"origin": a, "destination": b}


def _in_words(row: Row | None) -> tuple[str, str] | None:
    """A route that stands only in the row's words. Words carry no proof, so it can lead to a question and never to a pass or a hold."""
    if row is None or any(fig(row, n) for n in ("origin", "destination", "route")):
        return None
    parts = re.split(r"\s+to\s+|\s*(?:->|→|–)\s*|\s+-\s+", (row.description or "").strip(), maxsplit=1, flags=re.I)
    return (parts[0], parts[1]) if len(parts) == 2 and all(map(_towns, parts)) else None


def _route_in_words(ctx: Freight, line: Trip, rec: tuple[Paper, Row | None]):
    """The finding when the receipt or the contract gives its routes only in words, else None."""
    p, r = rec
    there = _ends(None, lambda n: ctx.of_receipt(rec, n))
    figures = all(there.values())
    said_there = tuple(x.text or "" for x in there.values()) if figures else _in_words(r) or next((w for q in ordered_rows(p) if r is None and (w := _in_words(q))), None)
    if not said_there or any(there.values()) and not figures:
        return None
    rows = [(c, tuple(x.text or "" for x in e.values()) if all((e := _ends(c)).values()) else _in_words(c)) for _, c in ctx.contract]
    if figures and not any(_in_words(c) for _, c in ctx.contract):
        return None
    same = [f for c, w in rows if w and tuple(map(_towns, w)) == tuple(map(_towns, said_there)) and (f := fig(c, "rate"))]
    if figures and any(tuple(map(_towns, w)) == tuple(map(_towns, said_there)) for c, w in rows if w and not _in_words(c)):
        return None
    bill = line.figs.get("rate")
    steps = [f"{ctx.slip(rec)}: {said_there[0]} to {said_there[1]}.", f"Contract rate for that route: {same[0].text or 'not read yet'}." if len(same) == 1 else "No single contract rate was found for that route.",
             f"Rate in the bill: {bill.text}." if bill and bill.text else "", "The route is read from words that nothing proves. Compare it with the page."]
    out = plain("", Result.ASK, "The route is not proved yet", [x for x in steps if x], [x.id for x in (p, ctx.contract[0][0] if ctx.contract else None, line.paper) if x])
    out.figures = [x.id for x in (*same, bill) if x]
    return out


def _contract_row(ctx: Freight, line: Trip, rec) -> tuple[Paper, Row] | None:
    """The contract line for the route on the RECEIPT. What the bill calls the route proves nothing."""
    e = _ends(None, lambda n: ctx.of_receipt(rec, n))
    want = tuple(_towns(x.text) if x else "" for x in e.values())
    if not all(want):
        return None
    vehicle = ctx.of_receipt(rec, "vehicle_type")
    hits = [(p, r) for p, r in ctx.contract if tuple(_towns(x.text) if x else "" for x in _ends(r).values()) == want]
    if len(hits) > 1 and vehicle:
        hits = [h for h in hits if (f := fig(h[1], "vehicle_type")) and _towns(f.text) == _towns(vehicle.text)] or hits
    return hits[0] if len({(fig(r, "rate").text if fig(r, "rate") else None) for _, r in hits}) == 1 else None


@rule("route_and_rate", "1", STAGE, "Is the rate the contract rate for the route on the receipt?", [K.RATE_CONTRACT, K.LORRY_RECEIPT, K.FREIGHT_BILL],
      not_when="The receipt is not in the file (another check says so).",
      blind_to="Fuel price clauses, waiting charges and return loads.",
      skip=_no_receipt)
def route_and_rate(ctx: Freight, line: Trip):
    rec, ops, _ = _link(ctx, line)
    if ctx.contract and (f := _route_in_words(ctx, line, rec)):
        yield f
        return
    slip = ctx.slip(rec)
    there, billed = _ends(None, lambda n: ctx.of_receipt(rec, n)), _ends(line.row)
    ops |= {n: Op(f, f"{'from' if n == 'origin' else 'to'} on {slip}", "text", missing=f"{slip} does not say where the load went", paper=rec[0].id) for n, f in there.items()}
    reads = {n: read(ops[n], ctx.s) for n in there}
    if not ctx.contract:
        ops["none"] = Op(None, "rate", missing="the rate contract is not in the file")
    rows: list[tuple[str, dict[str, str]]] = []
    for i, (p, r) in enumerate(ctx.contract):
        e = _ends(r)
        if all(x is not None for x in e.values()) and all({_towns(str(o)) for o, _ in reads[n].options} & {_towns(o) for o in [str(q) for q, _ in read(Op(e[n], "", "text"), ctx.s).options]} for n in e):
            names = {n: f"c{i}.{n}" for n in e}
            ops |= {names[n]: Op(e[n], f"route in the rate contract, line {i + 1}", "text", paper=p.id) for n in e} | {f"c{i}.rate": Op(fig(r, "rate"), f"rate in the contract, line {i + 1}", missing="the contract shows no rate for this route", paper=p.id)}
            rows.append((f"c{i}.rate", names))
    ops |= {"rate": ctx.claim(line, "rate"), "weight": Op(line.figs.get("weight"), f"weight in the bill, {line.name}", paper=line.paper.id)}

    def total(v):
        want = {n: _towns(v[n]) for n in there}
        rates = {num(v[rate]) for rate, names in rows if all(_towns(v[names[n]]) == want[n] for n in names)}
        if not rates:
            raise Cannot("the rate contract has no line for the route on the receipt")
        if len(rates) > 1:
            raise Cannot("the rate contract has several rates for this route")
        gap = num(v["rate"]) - rates.pop()
        return Effect(gap, half_up(gap * num(v["weight"]))) if gap else Effect()

    optional = tuple(n for n in ops if re.match(r"c\d+\.", n)) + ("weight",)
    j = Judge(ops, total, ctx.s, ctx.worth(line), links=("line_no", "slip_no"), optional=optional)
    v0 = j.run()
    other = None               # the route whose contract rate was used by mistake
    if v0.effect.qty and not v0.open:
        for p, r in ctx.contract:
            f = fig(r, "rate")
            if f and f.value is not None and num(f.value) == num(v0.values["rate"]):
                e = _ends(r)
                other = " to ".join((x.text or "?") if x else "?" for x in e.values())

    def steps(v):
        out = [f"{slip}: {said(j, 'origin')} to {said(j, 'destination')}."]
        if all(billed.values()) and tuple(_towns(x.text) for x in billed.values()) != tuple(_towns(x.text) if x else "" for x in there.values()):
            out.append(f"The bill calls the route {' to '.join(x.text or '?' for x in billed.values())}. The receipt counts.")
        used = next((n for n, _ in rows if n in v.used), None)
        out += [f"Contract rate for the route on the receipt: {said(j, used)}." if used else "", f"Rate in the bill: {said(j, 'rate')}."]
        if v.effect.qty > 0 and not v.open:
            out += [f"The billed rate is the contract rate for {other}." if other else "", f"Difference {show(v.effect.qty)} x {said(j, 'weight')} = {rupees(v.effect.money)}."]
        return out

    yield finding("", j, {Result.PASS: "Rate is the contract rate for this route", Result.NOTE: "Billed rate is lower than the contract" if v0.effect.qty < 0 else "Rate differs by very little",
                          Result.HOLD: "Rate of another route was used" if other else "Rate is higher than the contract", Result.ASK: "A route or rate is not proved yet"}, steps, "rate", cannot="The route or its rate can't be checked")


@rule("receipt_billed_twice", "1", STAGE, "Is one lorry receipt billed twice?", [K.FREIGHT_BILL],
      not_when="The line names no receipt.", blind_to="The same trip written on two receipts. Earlier bills we were not given.",
      skip=lambda ctx, line: "lr_no" not in line.figs)
def receipt_billed_twice(ctx: Freight, line: Trip):
    me = Op(line.figs["lr_no"], f"receipt number, line {line.row.item_no or line.row.order}", "id", paper=line.paper.id)
    a = read(me, ctx.s)
    above = ctx.lines[:ctx.lines.index(line)]
    others = [(Op(l.figs["lr_no"], f"receipt number, line {l.row.item_no or l.row.order}", "id", paper=l.paper.id), f"line {l.row.item_no or l.row.order} of this bill") for l in above if "lr_no" in l.figs]
    others += [(Op(f, f"receipt number in {ctx.title(p)}", "id", paper=p.id), ctx.title(p)) for p in ctx.earlier for f in everywhere(p, "lr_no")]
    near = [(o, w) for o, w in others if {x for x, _ in a.options} & {x for x, _ in read(o, ctx.s).options}]
    ops = {"now": me} | {f"o{i}": o for i, (o, _) in enumerate(near)} | {"amount": ctx.claim(line, "amount")}
    names = [f"o{i}" for i in range(len(near))]

    def total(v):
        now = v["now"]
        return Effect(num(1), half_up(num(v["amount"]))) if any(v[n] == now for n in names) else Effect()

    j = Judge(ops, total, ctx.s, ctx.worth(line), optional=("amount",))
    yield finding("", j, {Result.PASS: "Receipt is billed once", Result.HOLD: "This receipt is billed twice", Result.NOTE: "Receipt number looks different from the others", Result.ASK: "A receipt may be billed twice"},
                  lambda v: [f"This line: receipt {said(j, 'now')}."] + ([f"The same number is on {near[0][1]}.", "One trip can be paid once, so nothing is supported here."] if v.effect.qty and not v.open else [f"{len(others)} other line{'s' * (len(others) != 1)} compared."]), "line",
                  cannot="The receipt number is missing")


# The amount and the total of a freight bill are checked by the same sums as a construction bill.


def shared() -> list[Rule]:
    from ..base import RULES
    return [Rule(r.name, r.version, STAGE, r.asks, (K.FREIGHT_BILL,), r.not_when, r.blind_to, r.run, r.skip, r.per_line) for r in RULES if r.run in (amount_vs_quantity_rate, bill_adds_up)]
