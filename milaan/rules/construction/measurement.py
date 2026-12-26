"""Stage: measurement book. The measurements multiply out, pages add up, totals travel right, nothing is measured twice, and the bill claims what was measured.

Every sum uses the figures as WRITTEN. A wrong row is a finding of its own; the page total is still checked against the wrong figure that was
written. So one slip gives one finding, and nothing is corrected on the way.
"""
from __future__ import annotations
import re
from collections import defaultdict
from fractions import Fraction
from itertools import combinations
from ...links import Segment, alike, also_there, carry_pairs, fig, figs, many, norm_item, ordered_rows, words
from ...types import Figure, Result, Row, State
from ..base import K, RATES, Line, Papers, claims_nothing, finding, half_up, num, over, plain, price, rule, said
from ..judge import Cannot, Effect, Judge, Op, read
from ..num import dec, places, rounds_to, rupees, show

STAGE = "measurement"
SIZES = ("length", "breadth", "depth", "unit_weight")
SIZES_FOR = {"cum": 3, "sqm": 2, "m": 1, "kg": 2, "mt": 2}
LESS = re.compile(r"^\W*(deduct|ded\b|less\b|ddt)", re.I)


def abstract_of(line: Line) -> Row | None:
    """The figure a book names as the one for the bill ("Net qty", "Qty Ltd to"). None in books that only add up their pages."""
    return next((r for s in line.segs for _, r in s.totals if r.basis), None)


def no_measure(ctx: Papers, line: Line) -> bool:
    return claims_nothing(ctx, line) or not line.segs


def qty_op(ctx: Papers, line: Line, row: Row) -> Op:
    f = figs(row)
    x = f.get("quantity")
    if x is None and line.unit in ("m", "nos", None):          # pipe pages often have one column only
        x = f.get("length") if line.unit != "nos" else f.get("number")
    return Op(x, f"quantity, {ctx.where(row)}", missing=f"no quantity is written in {ctx.where(row)}", paper=ctx.owner[row.id].id)


def sign(row: Row) -> int:
    return -1 if LESS.match(row.description or "") else 1


def signed(row: Row, x) -> Fraction:
    """A deduction counts as minus, however the clerk wrote it."""
    return Fraction(-abs(x) if sign(row) < 0 else x)


def row_rates(ctx: Papers, line: Line) -> dict[str, Op]:
    return ctx.rates(line)


def money_step(ctx: Papers, line: Line, e: Effect) -> str:
    if e.qty <= 0:
        return ""
    if e.money is None:
        return "No rate is proved, so the rupee effect can't be worked out."
    return f"{show(e.qty)} {line.unit or ''} at the supported rate {show(dec(Fraction(e.money) / Fraction(e.qty)).quantize(dec(Fraction(1, 100))))} = {rupees(e.money)}.".replace("  ", " ")


# ------------------------------------------------------------------ rows

def _row_judge(ctx: Papers, line: Line, row: Row) -> tuple[Judge, list[str]]:
    f = figs(row)
    at, paper = ctx.where(row), ctx.owner[row.id].id
    unit = line.unit
    ops: dict[str, Op] = {"quantity": Op(f.get("quantity"), f"quantity, {at}", missing=f"no quantity is written in {at}", paper=paper)}
    here = [n for n in SIZES if n in f and f[n].state != State.BLANK]
    if unit in ("m", "nos") and not _comes_out(f, (["number"] if "number" in f and f["number"].state != State.BLANK else []) + here):      # 4 points of 6.00 m, with the 6.00 in the last column: what multiplies out is what was meant
        here = [n for n in here if n == "length" and unit == "m"]
    factors = (["number"] if "number" in f and f["number"].state != State.BLANK else []) + here
    for n in factors:
        ops[n] = Op(f[n], f"{n.replace('_', ' ')}, {at}", paper=paper)
    short = SIZES_FOR.get(unit or "", 0) - len(here)
    if (short > 0 and unit not in ("kg", "mt") and not _comes_out(f, factors)) or not factors:
        blank = next((n for n in SIZES if n in f and f[n].state == State.BLANK), None)
        lost = blank or next((n for n in SIZES if n not in f), "size")
        ops["lost"] = Op(f.get(blank) if blank else None, f"{lost.replace('_', ' ')}, {at}", missing=f"no {lost.replace('_', ' ') if factors else 'size'} is written in {at}", paper=paper)

    def total(v):
        q = abs(num(v["quantity"]))
        exact, near = Fraction(1), Fraction(1)
        for n in factors:
            x = Fraction(v[n])
            exact *= x
            near *= Fraction(half_up(x, 3 if n == "unit_weight" else 2)) if any(c in (f[n].text or "") for c in "+/") else x
        exact, near = abs(exact), abs(near)
        if rounds_to(exact, q, 2) or rounds_to(near, q, 2):
            return Effect()
        if short > 0:
            raise Cannot(f"the weight per metre is not written in {at}")
        gap = (q - half_up(exact, max(2, places(q)))) * sign(row)
        return over(v, gap, ctx.s, ((row.id, num(gap)),))

    ops |= row_rates(ctx, line)
    return Judge(ops, total, ctx.s, _row_worth(ctx, line, row), optional=RATES), factors


def _comes_out(f: dict[str, Figure], factors: list[str]) -> bool:
    """A size is left out on paper (a cross section written as one figure, a length in the words), but what is written does give the quantity."""
    v = [f[n].value for n in factors]; q = f["quantity"].value if "quantity" in f else None
    if len(v) < 2 or q is None or any(x is None for x in v):
        return False
    x = Fraction(1)
    for a in v:
        x *= Fraction(a)
    return rounds_to(abs(x), abs(num(q)), 2)


def _row_worth(ctx: Papers, line: Line, row: Row):
    q, p = read(qty_op(ctx, line, row), ctx.s), next((r.options[0][0] for o in ctx.rates(line).values() if (r := read(o, ctx.s)).options), 0)
    return half_up(abs(Fraction(q.options[0][0])) * Fraction(p)) if q.options else num(0)


def _used_instead(f: dict[str, Figure], values: dict, factors: list[str]) -> list[tuple[str, Fraction, Fraction]]:
    """(size, written, the value that was really used), when changing one size alone explains the written quantity."""
    q, out = abs(Fraction(values["quantity"])), []
    for n in factors:
        rest = Fraction(1)
        for m in factors:
            if m != n:
                rest *= Fraction(values[m])
        if not rest:
            continue
        for p in (2, 3):
            x = half_up(q / abs(rest), p)
            if x and x != values[n] and rounds_to(abs(rest) * Fraction(x), num(q), 2):
                out.append((n, Fraction(values[n]), Fraction(x)))
                break
    return out


def _slip_name(row_factors: list[str], values: dict, q) -> str:
    exact = Fraction(1)
    for n in row_factors:
        exact *= Fraction(values[n])
    a, b = str(half_up(exact)), str(half_up(q))
    if len(a) == len(b) and sum(x != y for x, y in zip(a, b)) == 1:
        return "Only one digit differs."
    for n in row_factors:
        if values[n] and rounds_to(abs(exact / Fraction(values[n])), abs(num(q)), 2):
            return f"The written figure is what you get when the {n.replace('_', ' ')} is left out."
    return ""


@rule("row_product", "1", STAGE, "Does each row multiply out?", [K.MEASUREMENT_BOOK],
      not_when="The book has no rows for this item, or the line claims nothing. Rows that only count pieces have nothing to multiply.",
      blind_to="A size that was measured wrongly at site but multiplied rightly. Sizes in a column our reader did not type.",
      skip=no_measure)
def row_product(ctx: Papers, line: Line):
    for s in line.segs:
        page = ctx.page(s.paper, s.page_id)
        good, near, wrong = [], [], []
        for row in s.rows:
            f = figs(row)
            if "quantity" not in f and line.unit in ("m", "nos", None) and ("length" in f or "number" in f):
                continue           # one column only: nothing to multiply
            if line.unit == "nos" and not ("number" in f and f["number"].state != State.BLANK) and "quantity" in f:
                continue
            j, factors = _row_judge(ctx, line, row)
            v = j.run()
            entry = (row, j, factors, v)
            if v.result == Result.PASS:
                good.append(entry)
            elif not v.open and not v.idle and v.effect.tiny:
                near.append(entry)
            elif not v.open and not v.idle and v.result in (Result.HOLD, Result.NOTE):
                wrong.append(entry)
            else:
                yield _one_row(ctx, line, entry, page)
        if good:
            yield _many(ctx, line, good, f"{s.page_id}:ok", "The measurements multiply out", [f"{page}: {len(good)} row{'s' * (len(good) > 1)} multiplied again.", "Each one gives the quantity written in the book."])
        if near:
            yield _many(ctx, line, near, f"{s.page_id}:rounding", "Rows off by a rounding step", [f"{page}: {len(near)} row{'s' * (len(near) > 1)} differ by 0.01 or less from the product."])
        # One wrong size used all down the page is one finding, not twenty.
        groups = defaultdict(list)
        for e in wrong:
            for key in _used_instead(figs(e[0]), e[3].values, e[2]):
                groups[key].append(e)
        done: set[str] = set()
        # Several sizes can explain the same rows; a clerk uses a round one (0.10, not 1.43).
        for key, es in sorted(groups.items(), key=lambda x: (-len(x[1]), len(show(x[0][2]).replace(".", "").strip("0")), -SIZES.index(x[0][0]) if x[0][0] in SIZES else 1, x[0])):
            es = [e for e in es if e[0].id not in done]
            if len(es) < 2:
                continue
            done |= {e[0].id for e in es}
            n, written, taken = key
            name = n.replace("_", " ")
            text = next((figs(e[0])[n].text for e in es if figs(e[0])[n].text), show(written))
            row, j, factors, v = es[0]
            yield _many(ctx, line, es, f"{s.page_id}:{n}:{show(written)}", f"{name.capitalize()} {text} is written, but {show(taken)} was used on {len(es)} rows",
                        [f"{page}: the {name} is written as {text} on {len(es)} rows.",
                         f"Example, {ctx.where(row)}: {' x '.join(said(j, k) for k in factors)} = {show(_product(v.values, factors))}, the book says {said(j, 'quantity')}.",
                         f"With {name} {show(taken)} every one of these rows would multiply out. Either the {name} or the quantities are wrong. We changed neither."])
        for e in wrong:
            if e[0].id not in done:
                yield _one_row(ctx, line, e, page)


def _product(values: dict, factors: list[str]):
    x = Fraction(1)
    for n in factors:
        x *= Fraction(values[n])
    return half_up(abs(x))


def _one_row(ctx, line, entry, page):
    row, j, factors, v = entry

    def steps(v):
        out = [f"{ctx.where(row)}: {' x '.join(said(j, n) for n in factors)}" + (f" = {show(_product(v.values, factors))}" if not v.open and not v.idle else "") + ".",
               f"The book says {said(j, 'quantity')}."]
        if v.effect.qty and not v.open and not v.idle:
            out += [_slip_name(factors, v.values, v.values["quantity"]), money_step(ctx, line, v.effect), "The book is not corrected by us. The person who measured has to."]
        return out

    return finding(row.id, j, {Result.PASS: "Row multiplies out", Result.NOTE: "Row is off by very little" if v.effect.qty >= 0 else "A measurement is multiplied wrongly, in the payer's favour",
                               Result.HOLD: "A measurement is multiplied wrongly", Result.ASK: "A number in the measurements is still unclear"}, steps, "book", cannot="One measurement can't be checked")


def _many(ctx, line, entries, key, title, steps):
    ops: dict[str, Op] = {}
    for i, (_, j, _, _) in enumerate(entries):
        ops |= {(n if n in RATES else f"{i}.{n}"): o for n, o in j.ops.items()}

    def total(v):
        rows, qty = [], num(0)
        for i, (row, j, _, _) in enumerate(entries):
            e = j.sum(_Part(v, i))
            qty += e.qty
            rows += e.rows
        return over(v, qty, ctx.s, tuple(rows), tiny=all(abs(q) <= ctx.s.qty_step for _, q in rows)) if qty else Effect(rows=tuple(rows), tiny=True, money=num(0))

    j = Judge(ops, total, ctx.s, optional=RATES)
    return finding(key, j, title, lambda v: steps + [money_step(ctx, line, v.effect)], "book")


class _Part:
    """The values of one row inside a check over many rows."""

    def __init__(self, v, i):
        self.v, self.i = v, i

    def _name(self, n):
        return n if n in RATES else f"{self.i}.{n}"

    def __getitem__(self, n):
        return self.v[self._name(n)]

    def maybe(self, n):
        return self.v.maybe(self._name(n))


# ------------------------------------------------------------------ pages

def total_op(ctx: Papers, s: Segment, row: Row, name: str = "total") -> Op:
    f = fig(row, *{"total": ("total", "quantity", "carried_forward"), "carried_forward": ("carried_forward", "total", "quantity"), "brought_forward": ("brought_forward", "quantity", "total")}[name])
    label = {"total": "total", "carried_forward": "carried forward", "brought_forward": "brought forward"}[name]
    return Op(f, f"{label}, {ctx.page(s.paper, s.page_id)}", missing=f"no {label} is written on {ctx.page(s.paper, s.page_id)}", paper=s.paper.id)


def foot_op(ctx: Papers, s: Segment) -> Op:
    r = s.foot()
    if r is None:
        return Op(None, f"total, {ctx.page(s.paper, s.page_id)}", missing=f"no total is written at the foot of {ctx.page(s.paper, s.page_id)}", paper=s.paper.id)
    return total_op(ctx, s, r, "carried_forward" if r is s.carried else "total")


def ends(ctx: Papers, line: Line) -> list[tuple[Segment, list[tuple[Op, Row | None]]]]:
    """The figures that together make the book total of an item: the last total, or several when the book keeps separate totals."""
    out: list[tuple[Segment, list]] = []
    if line.own:
        s, r = line.own; return [(s, [(total_op(ctx, s, r), None)])]
    for s in line.segs:                                       # a book that is written out like a letter names the one figure that goes into the bill
        for _, r in s.totals:
            if r.basis:
                return [(s, [(total_op(ctx, s, r), None)])]
    for s in line.segs:
        if s.brought and out:
            out.pop()                                     # that page's total was taken into this one
        if not s.rows and not s.brought and s.foot():
            out = []                                      # an abstract line that sums the pages before it
        if s.foot():
            out.append((s, [(foot_op(ctx, s), None)]))
        else:
            parts = [(total_op(ctx, s, s.brought, "brought_forward"), None)] if s.brought else []
            out.append((s, parts + [(qty_op(ctx, line, r), r) for r in s.rows]))
    return out


@rule("page_sum", "1", STAGE, "Do the rows add up to the total written on the page?", [K.MEASUREMENT_BOOK],
      not_when="The page has no total for this item, or the line claims nothing.",
      blind_to="Two slips on one page that cancel each other in the total (each row is still checked on its own). A row that was never written.",
      skip=lambda ctx, line: no_measure(ctx, line) or abstract_of(line) is not None)
def page_sum(ctx: Papers, line: Line):
    before: list[Segment] = []
    for s in line.segs:
        page = ctx.page(s.paper, s.page_id)
        lost = next((r for p, r in ctx.unplaced if p.id == s.paper.id and r.page_id == s.page_id), None)
        feet = [(n, r, "total") for n, r in s.totals] + ([(len(s.rows), s.carried, "carried_forward")] if s.carried else [])
        for i, (n, foot, kind) in enumerate(feet):
            ops = {"foot": total_op(ctx, s, foot, kind)}
            signs: dict[str, Row] = {}
            for k, r in enumerate(s.rows[:n]):
                ops[f"r{k}"], signs[f"r{k}"] = qty_op(ctx, line, r), r
            if lost:
                ops["lost"] = Op(None, "item number", missing=f"{ctx.where(lost)} has no item number, so we don't know which total it belongs to", here=True)
            if s.brought:
                ops["brought"] = total_op(ctx, s, s.brought, "brought_forward")
            rows_in = list(signs)
            ways: list[list[str]] = []
            if i:
                ops["above"] = total_op(ctx, s, feet[i - 1][1], "total")
                later = [f"r{k}" for k in range(feet[i - 1][0], n)]
                ways += [["above", *later]] + ([["above", "brought", *later]] if s.brought else [])
            if rows_in or s.brought:
                ways += ([["brought", *rows_in]] if s.brought else []) + ([rows_in] if rows_in else [])
            if not ways:           # an abstract line: it must equal the pages before it
                earlier = [x for x in ends(ctx, Line(line.row, line.paper, line.item, line.figs, line.agreed, line.agreed_link, segs=before))] if before else []
                for k, (_, parts) in enumerate(earlier):
                    for m, (o, r) in enumerate(parts):
                        ops[f"e{k}.{m}"] = o
                        if r is not None:
                            signs[f"e{k}.{m}"] = r
                ways = [[x for x in ops if x.startswith("e")]] if earlier else []
                if not ways:
                    ops["lost"] = Op(None, "rows", missing=f"{page} shows a total for {line.name}, but no rows stand behind it")
                    ways = [[]]

            def add(v, names, signs=signs):
                return sum((signed(signs[x], v[x]) if x in signs else Fraction(v[x]) for x in names), Fraction(0))

            def total(v, ways=ways, add=add):
                gaps = [Fraction(v["foot"]) - add(v, w) for w in ways]
                return over(v, min(gaps, key=abs), ctx.s)

            j = Judge(ops | ctx.rates(line), total, ctx.s, ctx.worth(line), optional=RATES)

            def steps(v, ops=ops, j=j, rows_in=rows_in, kind=kind, add=add, ways=ways, s=s):
                label = "carried forward" if kind == "carried_forward" else "total"
                out = [f"{page}, {line.name}: the {label} is written as {said(j, 'foot')}."]
                if not v.open and not v.idle:
                    way = min(ways, key=lambda w: abs(Fraction(v.values["foot"]) - add(v.values, w)))
                    names = {"above": "the total above", "brought": "brought forward"}
                    nrows = sum(x.startswith("r") for x in way)
                    what = " + ".join([names[x] for x in way if x in names] + ([f"{nrows} row{'s' * (nrows > 1)}"] if nrows else []) + (["the totals of the pages before"] if any(x.startswith("e") for x in way) else []))
                    out.append(f"{what[:1].upper() + what[1:]} = {show(add(v.values, way))}.")
                    if abs(v.effect.qty) > ctx.s.qty_step:
                        same = [r for x, r in signs.items() if x.startswith("r") and abs(Fraction(v.values[x])) == abs(Fraction(v.effect.qty))]
                        if same:
                            out.append(f"The difference {show(abs(v.effect.qty))} is exactly {ctx.where(same[0])}: it looks {'counted twice' if v.effect.qty > 0 else 'left out'}.")
                        out.append(money_step(ctx, line, v.effect))
                return out

            yield finding(f"{s.page_id}:{i}", j, {Result.PASS: "Page adds up", Result.NOTE: "Page total is off by very little" if j.run().effect.tiny or j.run().effect.qty >= 0 else "Page total is too low",
                                                  Result.HOLD: "Page total is higher than its rows", Result.ASK: "This page is not proved yet"}, steps, "book", cannot="The page total can't be checked")
        before.append(s)


@rule("carried_vs_brought", "1", STAGE, "Was the total carried to the next page without a change?", [K.MEASUREMENT_BOOK],
      not_when="Nothing is brought forward for this item, or the line claims nothing.",
      blind_to="A total carried to the wrong item with the same figure.",
      skip=no_measure)
def carried_vs_brought(ctx: Papers, line: Line):
    for a, b in carry_pairs(line.segs):
        brought = total_op(ctx, b, b.brought, "brought_forward")
        r = read(brought, ctx.s)
        if a is None and r.proven and r.options[0][0] == 0:
            continue
        here = ctx.page(b.paper, b.page_id)
        ops = {"carried": foot_op(ctx, a) if a else Op(None, "carried forward", missing=f"the page before {here} is not in the file, so the figure brought forward has nothing behind it"),
               "brought": brought, **ctx.rates(line)}
        j = Judge(ops, lambda v: over(v, Fraction(v["brought"]) - Fraction(v["carried"]), ctx.s), ctx.s, ctx.worth(line), optional=RATES)

        def steps(v, j=j, a=a):
            x, y = said(j, "carried"), said(j, "brought")
            out = [f"{ctx.page(a.paper, a.page_id)} ends with {x} for {line.name}.", f"{here} begins with {y}."]
            if v.effect.qty and not v.open:
                if sorted(x) == sorted(y):
                    out.append("The same digits in another order: it looks copied wrong.")
                out.append(money_step(ctx, line, v.effect))
            return out

        yield finding(b.page_id, j, {Result.PASS: "Carried forward = brought forward", Result.NOTE: "Brought forward differs from the page before",
                                     Result.HOLD: "More was brought forward than was carried", Result.ASK: "A carried figure is not proved yet"}, steps, "book", cannot="The figure brought forward can't be checked")


# ------------------------------------------------------------------ the same thing twice

PLACE = re.compile(r"\bch\.?\s*[-:]?\s*\d|chainage|\d\s*\+\s*\d{2,3}|street|\broad\b|\blane\b|\bnagar\b|colony|\bh(?:ouse)?\.?\s?no|(?:manhole|\bmh|chamber|plot|door)\W{0,3}\d|\bnear\b|\bopp\b", re.I)
DITTO = re.compile(r"^\W*(do|ditto|same)?\W*$", re.I)


def _place(rows: list[Row], i: int) -> tuple[str, Figure | None]:
    """Where a row was measured. "do" means the row above."""
    for r in rows[:i + 1][::-1]:
        f = fig(r, "location")
        text = (f.text or "") if f else (r.description or "")
        if DITTO.match(text) and text.strip():
            continue
        if not f and not PLACE.search(text):
            return "", None
        return _plain(text), f
    return "", None


def _plain(text: str) -> str:
    return " ".join(re.findall(r"[a-z0-9.]+", text.lower()))


def _headed(ctx: Papers, row: Row) -> str:
    """The street or reach written as a heading above a row: the same chainage in another street is another place."""
    above = [r for r in ordered_rows(ctx.owner[row.id]) if r.page_id == row.page_id and r.order < row.order and r.kind in ("note", "heading") and PLACE.search(r.description or "")]
    return _plain(above[-1].description) if above else ""


LIKE = re.compile(r"\b(?:same\s+)?as\s+(?:in\s+|per\s+|for\s+)?item\s*(?:no\.?\s*)?(\d+[\w.]*)", re.I)


def _like_item(ctx: Papers, line: Line, rows: list[Row]):
    """"Length as item 7": the row copies another item's total. A pipe that was counted twice there is counted twice here too.
    The words alone prove nothing, so the two quantities must be equal as well."""
    for r in rows:
        m = LIKE.search(r.description or "")
        other = next((l for l in ctx.lines if l is not line and l.item == norm_item(m[1])), None) if m else None
        if other is None or not other.segs:
            continue
        there = ends(ctx, other)
        if len(there) != 1 or len(there[0][1]) != 1:
            continue
        for f in list(measured_twice(ctx, other)):
            if not f.key.endswith(":pipe") or f.judge is None or "first" not in f.judge.ops:
                continue
            row = f.key.removesuffix(":pipe")
            ops = {n: f.judge.ops[n] for n in ("pipe", "first", "quantity")} | {"here": qty_op(ctx, line, r), "there": there[0][1][0][0], **ctx.rates(line)}
            j = Judge(ops, lambda v, row=row: over(v, v["quantity"], ctx.s, ((row, num(v["quantity"])),), tiny=False) if v["here"] == v["there"] and v["pipe"] & v["first"] else Effect(), ctx.s, ctx.worth(line) / 20, optional=RATES)
            out = finding(f"{r.id}:{row}:like", j, {Result.HOLD: "A pipe counted twice in another item is counted twice here too", Result.NOTE: "A pipe counted twice in another item, for very little money", Result.ASK: "A pipe may be counted twice here too", Result.PASS: "Pipe numbers differ"},
                          lambda v, j=j, r=r, other=other: [f"{ctx.where(r)} says \"{r.description}\" and has the same quantity as {other.name}: {said(j, 'here')}.", f"Pipe {said(j, 'pipe')} is counted twice there.", money_step(ctx, line, v.effect) if not v.open else ""], "book")
            if out.verdict.result != Result.PASS:
                yield out


@rule("measured_twice", "1", STAGE, "Is anything measured twice?", [K.MEASUREMENT_BOOK],
      not_when="The book has no rows for this item, or the line claims nothing.",
      blind_to="The same work written with another place name or slightly changed sizes. A pipe number read wrongly on both pages. Bills we were not given.",
      skip=no_measure)
def measured_twice(ctx: Papers, line: Line):
    rows = [r for s in line.segs for r in s.rows]
    ids = {r.id: many(r, "pipe_no") for r in rows}
    used: dict[str, Op] = {}
    trouble = False
    # A: one pipe number on two rows, or already billed
    numbered = [(r, f) for r in rows for f in ids[r.id]]
    old = [(p, f) for p in ctx.earlier for r in [None, *ordered_rows(p)] for f in (many(p, "pipe_no") if r is None else many(r, "pipe_no"))]
    ops = {f"{i}": Op(f, f"pipe number, {ctx.where(r)}", "ids", paper=ctx.owner[r.id].id) for i, (r, f) in enumerate(numbered)}
    reads = {k: read(o, ctx.s) for k, o in ops.items()}
    charged: set[str] = set()
    for i, (r, f) in enumerate(numbered):
        mine = reads[str(i)]
        if mine.blocked:
            trouble = True
            yield finding(f"{r.id}:number", Judge({"pipe": ops[str(i)]}, lambda v: Effect(), ctx.s), "", lambda v: [], "book", cannot="A pipe number is missing")
            continue
        others = [(ops[str(k)], numbered[k][0], reads[str(k)]) for k in range(i)] + [(Op(g, f"pipe number in {ctx.title(p)}", "ids", paper=p.id), None, read(Op(g, "", "ids"), ctx.s)) for p, g in old]
        for op, first, theirs in others:
            if r.id in charged or theirs.blocked or (first is not None and first.id == r.id):
                continue
            if not any(a & b for a, _ in mine.options for b, _ in theirs.options):  # type: ignore[operator]
                continue
            q = qty_op(ctx, line, r)
            j = Judge({"pipe": ops[str(i)], "first": op, "quantity": q, **ctx.rates(line)},
                      lambda v, r=r: over(v, v["quantity"], ctx.s, ((r.id, num(v["quantity"])),), tiny=False) if v["pipe"] & v["first"] else Effect(),
                      ctx.s, _row_worth(ctx, line, r), optional=RATES)
            at = ctx.where(first) if first is not None else op.role.removeprefix("pipe number in ")

            def steps(v, j=j, r=r, at=at):
                return [f"Pipe {said(j, 'pipe')} is measured in {ctx.where(r)}.", f"The {'same number' if not v.open else 'number that may be the same'} is in {at}.",
                        "One pipe can be paid once. The second row is not supported." if v.effect.qty and not v.open else "", money_step(ctx, line, v.effect) if not v.open else ""]

            out = finding(f"{r.id}:pipe", j, {Result.HOLD: "The same pipe is measured twice", Result.NOTE: "The same pipe is measured twice, for very little money", Result.ASK: "A pipe may be measured twice", Result.PASS: "Pipe numbers differ"}, steps, "book")
            if out.verdict.result != Result.PASS:
                trouble = True
                if out.verdict.result != Result.NOTE:
                    charged.add(r.id)
                    yield out
        used[f"p{i}"] = ops[str(i)]
    yield from _like_item(ctx, line, rows)
    # B: same place, same sizes
    unsure = 0
    plain_rows = [r for r in rows if not ids[r.id] and sign(r) > 0]
    pages: dict[tuple[str, str], list[Row]] = defaultdict(list)
    for p in {ctx.owner[r.id].id: ctx.owner[r.id] for r in plain_rows}.values():
        for x in ordered_rows(p):
            if x.kind == "measurement":
                pages[p.id, x.page_id].append(x)
    where = {r.id: _place(same := pages[ctx.owner[r.id].id, r.page_id], next(i for i, x in enumerate(same) if x.id == r.id)) for r in plain_rows}
    sizes = {r.id: {n: f for n, f in figs(r).items() if n in ("number", *SIZES) and f.state != State.BLANK} for r in plain_rows}
    likely = {i: {n: {x for x, _ in read(Op(f, ""), ctx.s).options} for n, f in fs.items()} for i, fs in sizes.items()}
    heads = {r.id: _headed(ctx, r) for r in plain_rows}
    for a, b in combinations(plain_rows, 2):
        if b.id in charged or not sizes[a.id] or set(sizes[a.id]) != set(sizes[b.id]) or not set(sizes[a.id]) & set(SIZES):
            continue
        if not all(likely[a.id][n] & likely[b.id][n] for n in sizes[a.id]):
            continue
        ops = {f"{n}{k}": Op(sizes[r.id][n], f"{n.replace('_', ' ')}, {ctx.where(r)}", paper=ctx.owner[r.id].id) for k, r in enumerate((a, b)) for n in sorted(sizes[a.id])}
        (pa, fa), (pb, fb) = where[a.id], where[b.id]
        ha, hb = heads[a.id], heads[b.id]
        if ha and hb and ha != hb:
            continue
        if not pa or not pb:
            unsure += a.page_id != b.page_id
            continue
        if fa and fb:
            ops |= {"place0": Op(fa, f"place, {ctx.where(a)}", "text", paper=ctx.owner[a.id].id), "place1": Op(fb, f"place, {ctx.where(b)}", "text", paper=ctx.owner[b.id].id)}
            same_place = {x for x, _ in read(ops["place0"], ctx.s).options} & {x for x, _ in read(ops["place1"], ctx.s).options} or pa == pb
        else:
            same_place = pa == pb
        if not same_place:
            continue
        sure = bool(fa and fb)
        ops |= {"quantity": qty_op(ctx, line, b), **ctx.rates(line)}

        def total(v, names=sorted(sizes[a.id]), b=b, sure=sure):
            if any(v[f"{n}0"] != v[f"{n}1"] for n in names):
                return Effect()
            if sure and re.findall(r"[a-z0-9.]+", v["place0"]) != re.findall(r"[a-z0-9.]+", v["place1"]):
                return Effect()
            return over(v, v["quantity"], ctx.s, ((b.id, num(v["quantity"])),), tiny=False)

        j = Judge(ops, total, ctx.s, _row_worth(ctx, line, b), optional=RATES)
        base = [f"{ctx.where(a)} and {ctx.where(b)} name the same place: \"{(fa.text if fa else a.description) or ''}\".",
                f"The sizes are the same: {' x '.join(said(j, f'{n}0') for n in ('number', *SIZES) if n in sizes[a.id])}."]
        out = finding(f"{b.id}:sizes", j, {Result.HOLD: "The same work is measured twice", Result.NOTE: "The same work is measured twice, for very little money", Result.ASK: "This work may be measured twice", Result.PASS: "Rows differ"},
                      lambda v, base=base: base + ([money_step(ctx, line, v.effect)] if not v.open else []), "book")
        if out.verdict.result == Result.PASS:
            continue
        trouble = True
        charged.add(b.id)
        if not sure and out.verdict.result in (Result.HOLD, Result.NOTE):
            # The words were read by the model and nothing proves them, so this can't be a proved difference.
            out.verdict.result, out.title = Result.ASK, "This work may be measured twice"
            out.steps = base + ["The place is only read, not proved. Look at both rows before you decide."]
        yield out
    if trouble:
        return
    # C: nothing found. Say what that rests on.
    used |= {f"s{i}": qty_op(ctx, line, r) for i, r in enumerate(plain_rows)}
    j = Judge(used, lambda v: _touch(v, used), ctx.s, ctx.worth(line))
    count = len(numbered)
    note = [f"{unsure} pair{'s' * (unsure > 1)} of rows on different pages have the same sizes, but the place is not written, so nobody can tell from the papers."] if unsure else []
    out = finding("", j, {Result.PASS: "Nothing is measured twice", Result.NOTE: "Nothing is measured twice, as far as we can read", Result.ASK: "It is not yet clear that nothing was measured twice"},
                  lambda v: ([f"{count} pipe number{'s' * (count > 1)} compared, also with the earlier bills we have. No number comes twice."] if count else [])
                  + ([f"{len(plain_rows)} row{'s' * (len(plain_rows) > 1)} compared by place and sizes. None is the same work twice."] if plain_rows else []) + note, "book")
    if out.verdict.result == Result.PASS and unsure:
        out.verdict.result, out.title = Result.NOTE, "Some rows have the same sizes, and no place is written"
    yield out


def _touch(v, names) -> Effect:
    for n in names:
        v[n]
    return Effect()


# ------------------------------------------------------------------ book against bill

def _goes_on(ctx: Papers, line: Line) -> str | None:
    """The sizes of an item run to the foot of a sheet and no total closes them. If the sheet after it could not be read, or is not in the file, the rest may stand there: then the book does not show less, we see less."""
    for s, _ in ends(ctx, line):
        if s.foot() or not s.rows:
            continue
        here = [r for r in ordered_rows(s.paper) if r.page_id == s.page_id]; at = s.paper.page_ids.index(s.page_id) if s.page_id in s.paper.page_ids else len(s.paper.page_ids); after = next(iter(s.paper.page_ids[at + 1:]), None)
        if here[-1].id != s.rows[-1].id or after is not None and any(r.page_id == after for r in s.paper.rows):
            continue
        return f"the sizes of {line.name} run to the foot of {ctx.page(s.paper, s.page_id)} without a total, and " + (f"{ctx.page(s.paper, after)} after it could not be read" if after else "the sheet after it is not in the file")
    return None


@rule("measured_vs_billed", "1", STAGE, "Does the bill claim the quantity in the book?", [K.MEASUREMENT_BOOK, K.RUNNING_BILL],
      not_when="The line claims nothing.",
      blind_to="Work that was written in the book but never done.",
      skip=claims_nothing)
def measured_vs_billed(ctx: Papers, line: Line):
    q = ctx.claim(line, "quantity")
    if not line.segs and line.maybe:
        yield plain("", Result.CANNOT_CHECK, "Please look whether the book means this item", [f"The bill gives {line.name} no number the book knows.", f"Item {line.maybe} of the book has the same price, {said(Judge(ctx.rates(line), lambda v: Effect(), ctx.s), 'claimed_rate')}, but another quantity. No money is held on that."],
                    [line.paper.id, *[p.id for p in ctx.of(K.MEASUREMENT_BOOK)]], route="look")
        return
    if not line.segs:
        why = "the measurement book is not in the file" if not ctx.of(K.MEASUREMENT_BOOK) else f"the measurement book we have holds no rows for {line.name}" + (f", but it has {len(ctx.unplaced)} row{'s' * (len(ctx.unplaced) > 1)} without an item number" if ctx.unplaced else "")
        yield finding("", Judge({"book": Op(None, "book total", missing=why, here=bool(ctx.unplaced) or line.nameless), "quantity": q}, lambda v: Effect(), ctx.s), "", lambda v: [], cannot="The rows of the measurement book have no item number" if ctx.unplaced and not ctx.book else "No measurement stands behind this line")
        return
    parts = [(o, r) for _, ps in ends(ctx, line) for o, r in ps]
    ops = {f"b{i}": o for i, (o, _) in enumerate(parts)} | {"quantity": q, "upto": ctx.claim(line, "upto_quantity"), "before": ctx.claim(line, "previous_quantity"), **ctx.rates(line)}
    links = {}
    for s in line.segs:
        for r in s.rows + [x for _, x in s.totals] + [x for x in (s.brought, s.carried) if x]:
            f = fig(r, "item_no")
            if f and read(Op(f, "", "id"), ctx.s).proven is False:
                links[f"link{len(links)}"] = Op(f, f"item number, {ctx.where(r)}", "id", paper=s.paper.id)
    for p, r in ctx.doubt.get(line.item, []):
        links[f"link{len(links)}"] = Op(fig(r, "item_no"), f"item number of a heading, {ctx.where(r)}", "id", paper=p.id)
    lost = next((r for p, r in ctx.unplaced), None)
    if lost:
        ops["lost"] = Op(None, "item number", missing=f"{ctx.where(lost)} has no item number, so the book total of each item is open", here=True)

    def book(v):
        return sum((signed(r, v[f"b{i}"]) if r is not None else Fraction(v[f"b{i}"]) for i, (_, r) in enumerate(parts)), Fraction(0))

    def total(v):
        b, claimed = book(v), Fraction(v["quantity"])
        if b != claimed and (v.maybe("before") or 0) != 0 and v.maybe("upto") == b:
            return Effect()        # this book is kept up to date from the first bill
        return over(v, claimed - b, ctx.s)

    j = Judge(ops | links, total, ctx.s, ctx.worth(line), links=tuple(links), optional=("upto", "before", *RATES))
    if j.run().effect.qty > 0 and (rest := _goes_on(ctx, line)):
        j = Judge(ops | links | {"rest": Op(None, "rest of the book", missing=rest)}, total, ctx.s, ctx.worth(line), links=tuple(links), optional=("upto", "before", *RATES))

    if j.run().effect.qty > 0 and (short := ctx.short(K.MEASUREMENT_BOOK, line=line)):
        j = Judge(ops | links | {"rest": Op(None, "a row that was not read", missing=short, here=True)}, total, ctx.s, ctx.worth(line), links=tuple(links), optional=("upto", "before", *RATES))
    if j.run().effect.qty > 0 and (s := ctx.strange_price(line)):
        why = f"the rate in {ctx.where(s[0])} is exactly the agreed price of item {s[1]}, so this total may belong to that item"
        j = Judge(ops | links | {"rest": Op(None, "whose total this is", missing=why, here=True)}, total, ctx.s, ctx.worth(line), links=tuple(links), optional=("upto", "before", *RATES))

    if j.run().effect.qty > 0 and (r := also_there(line.segs, line.figs["quantity"].value if "quantity" in line.figs else None)):
        why = f"the book also writes {said(j, 'quantity')}, the quantity of the bill, as a total in {ctx.where(r)}, and it may be that one which belongs to {line.name}"
        j = Judge(ops | links | {"rest": Op(None, "which total is meant", missing=why, here=True)}, total, ctx.s, ctx.worth(line), links=tuple(links), optional=("upto", "before", *RATES))

    def steps(v):
        total_text = show(num(book(v.values))) if not v.open and not v.idle else "(not proved yet)"
        pages = ", ".join(dict.fromkeys(ctx.page(s.paper, s.page_id) for s, _ in ends(ctx, line)))
        out = [f"Book total for {line.name}: {total_text} {line.unit or ''} ({pages}).".replace(" (", " ("), f"Quantity in this bill: {said(j, 'quantity')} {line.unit or ''}."]
        if v.effect.qty > 0 and not v.open:
            out += [f"The bill claims {show(v.effect.qty)} {line.unit or ''} more than the book shows.", money_step(ctx, line, v.effect)]
        elif not v.effect.qty and not v.open and not v.idle and num(book(v.values)) != num(v.values["quantity"]):
            out.append("The book is kept up to date from the first bill. It equals the \"up to date\" quantity.")
        return out

    yield finding("", j, {Result.PASS: "The bill claims what was measured", Result.NOTE: "Bill claims less than the book" if j.run().effect.qty < 0 else "Bill and book differ by very little",
                          Result.HOLD: "The bill claims more than was measured", Result.ASK: "The measured total is still unclear"}, steps, "book")


def _same_item(ctx: Papers, line: Line) -> list[Line]:
    """Lines above this one that bill the same item: the same number on the bill itself, and words that say the same down to their figures. "0 to 50 m" and "50 to 100 m" are two items."""
    def same(l: Line) -> bool:
        a, b = l.row.description, line.row.description; sim = alike(a, b); size = lambda t: {w for w in words(t) if w[0].isdigit()}
        return bool(l.item) and l.item == line.item and norm_item(l.row.item_no) == norm_item(line.row.item_no) and (sim is None or sim >= .6 and size(a) == size(b))
    return [l for l in ctx.lines[:ctx.lines.index(line)] if same(l)]


@rule("item_billed_twice", "1", STAGE, "Is one item billed on two lines for the same measurements?", [K.MEASUREMENT_BOOK, K.RUNNING_BILL],
      not_when="The item stands on one line only.",
      blind_to="One item billed under two item numbers.",
      skip=lambda ctx, line: claims_nothing(ctx, line) or not _same_item(ctx, line))
def item_billed_twice(ctx: Papers, line: Line):
    above = _same_item(ctx, line)
    parts = [(o, r) for _, ps in ends(ctx, line) for o, r in ps]
    ops = {f"b{i}": o for i, (o, _) in enumerate(parts)} | {f"l{i}": ctx.claim(l, "quantity") for i, l in enumerate(above)} | {"quantity": ctx.claim(line, "quantity"), **ctx.rates(line)}
    if not parts:
        ops["b0"] = Op(None, "book total", missing=f"no measurement stands behind {line.name}", here=line.nameless)

    def total(v):
        book = sum((signed(r, v[f"b{i}"]) if r is not None else Fraction(v[f"b{i}"]) for i, (_, r) in enumerate(parts)), Fraction(0))
        claimed = sum((Fraction(v[f"l{i}"]) for i in range(len(above))), Fraction(v["quantity"]))
        return over(v, min(Fraction(v["quantity"]), max(Fraction(0), claimed - book)), ctx.s)

    j = Judge(ops, total, ctx.s, ctx.worth(line), optional=RATES)
    yield finding("", j, {Result.PASS: "Item is split over lines, and the book covers all of them", Result.NOTE: "Lines of one item differ from the book by very little", Result.HOLD: "The same item is billed twice", Result.ASK: "A quantity of a split item is not proved yet"},
                  lambda v: [f"{line.name.capitalize()} stands on {len(above) + 1} lines of this bill: {', '.join(said(j, f'l{i}') for i in range(len(above)))} and {said(j, 'quantity')}."]
                  + ([f"Together that is {show(v.effect.qty)} {line.unit or ''} more than the book holds.", money_step(ctx, line, v.effect)] if v.effect.qty and not v.open else []), "repeat")


@rule("rows_without_item", "1", STAGE, "Does every measurement belong to an item in the bill?", [K.MEASUREMENT_BOOK],
      not_when="Every row carries an item number that is in the bill.", blind_to="A row written under the wrong item.", per_line=False,
      skip=lambda ctx: not ctx.lines or not ctx.unplaced and not set(ctx.book) - {l.item for l in ctx.lines})
def rows_without_item(ctx: Papers):
    if ctx.unplaced:
        yield plain("loose", Result.CANNOT_CHECK, "Some measurements have no item number",
                    [f"{len(ctx.unplaced)} row{'s' * (len(ctx.unplaced) > 1)} can't be given to a bill line: {'; '.join(ctx.where(r) for _, r in ctx.unplaced[:4])}."], [p.id for p, _ in ctx.unplaced])
    extra = sorted(set(ctx.book) - {l.item for l in ctx.lines})
    if extra:
        yield plain("extra", Result.NOTE, "Measured but not billed", [f"The book has rows for item {', '.join(extra)}, which this bill does not claim."], [s.paper.id for x in extra for s in ctx.book[x]])
