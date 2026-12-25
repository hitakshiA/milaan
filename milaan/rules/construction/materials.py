"""Stage: materials and tests. The supplier's invoice covers what was measured, no invoice pays twice, and a test report covers the batch and the date."""
from __future__ import annotations
import re
from dataclasses import dataclass
from fractions import Fraction
from functools import lru_cache
from ...links import canon, everywhere, fig, figs, id_set, many, norm_id, ordered_rows, proved, serial, unit_of, words
from ...types import Figure, Paper, Result, Row
from ..base import K, RATES, Finding, Line, Papers, claims_nothing, finding, half_up, num, over, plain, price, qty_value, rule, rupees, said
from ..judge import Cannot, Effect, Judge, Op, read
from ..num import show, show_date
from .measurement import ends, money_step, qty_op, signed

STAGE = "materials"

# The first of these words in a description says what the item is.
KINDS = [(k, re.compile(p, re.I)) for k, p in (
    ("block", r"(?:solid |hollow )?(?:cement )?concrete blocks?|block masonry"), ("waterproofing", r"water\s?-?proof"), ("precast", r"precast"), ("shuttering", r"shutter|form\s?work|centering"), ("earth", r"excavat|re-?fill|earth\s?work|trench"), ("pcc", r"\bp\.?c\.?c\b|plain cement concrete|lean concrete|1\s*:\s*[345]\s*:\s*\d+"),
    ("valve", r"valve|hydrant"), ("pipe", r"\bpipes?\b|pipeline"), ("steel", r"steel|\btmt\b|rebar|reinforcement|\bfe\s?-?\s?\d{3}"), ("concrete", r"\br\.?c\.?c\b|reinforced (?:cement )?concrete|cement concrete|\bcubes?\b|\bm\s?-?\s?(?:15|20|25|30|35|40)\b|concrete"),
    ("cement", r"\bcement\b|\bopc\b|\bppc\b"))]


@lru_cache(4096)
def material(text: str) -> str | None:
    hits = [(m.start(), -(m.end() - m.start()), k) for k, p in KINDS if (m := p.search(text or ""))]
    return min(hits)[2] if hits else None


def bought(line: Line) -> str | None:
    """The material a supplier must have sold for this item, or None for labour."""
    kind = material(line.words)
    if kind == "pipe" and not re.search(r"suppl|provid|procur", line.words, re.I) and re.search(r"lay|joint|lower|fix|test", line.words, re.I):
        return None
    return kind if kind in ("pipe", "steel", "valve") else None


@dataclass
class Bought:
    """One material on one invoice."""
    paper: Paper
    holder: Row | Paper
    kind: str | None
    ids: list[Figure]
    count: int | None = None       # the invoice only lists the pieces, one by one

    @property
    def text(self) -> str:
        f = figs(self.holder).get("description")
        return self.holder.description if isinstance(self.holder, Row) else (f.text or "" if f else self.paper.title)

    @property
    def unit(self) -> str | None:
        if self.count is not None:
            return "nos"
        if isinstance(self.holder, Row):
            return unit_of(self.holder)
        from ...links import norm_unit
        f = figs(self.holder).get("quantity")
        return norm_unit(f.unit) if f else None


def cited(paper: Paper | None) -> list[Figure]:
    return everywhere(paper, "invoice_no") if paper else []


def ids_of(f: Figure, ctx: Papers) -> set[str]:
    return {k for o, _ in read(Op(f, "", "ids"), ctx.s).options for k in o}  # type: ignore[union-attr]


def split_invoices(ctx: Papers) -> tuple[list[Paper], list[Paper]]:
    """(invoices behind this bill, invoices that belong to earlier bills). Two copies of one invoice count once."""
    listed = {k for f in cited(ctx.bill) for k in ids_of(f, ctx)}
    before = {k for p in ctx.earlier for f in cited(p) for k in ids_of(f, ctx)}
    now: list[Paper] = []
    old: list[Paper] = []
    seen: dict[str, Paper] = {}
    for p in ctx.of(K.INVOICE):
        mine = {k for f in many(p, "invoice_no") for k in ids_of(f, ctx)}
        n = fig(p, "bill_no")
        named = int(m[0]) if n and (m := re.search(r"\d+", n.text or "")) else None
        if named is not None and ctx.bill_no and named < ctx.bill_no and not mine & listed or listed and mine and not mine & listed and mine & before:
            old.append(p)
            continue
        no = fig(p, "invoice_no")
        key = norm_id(no.text) if proved(no) else ""
        twin = seen.get(key) if key else None
        if twin and (not twin.party or not p.party or norm_id(twin.party) == norm_id(p.party)):
            continue
        if key:
            seen[key] = p
        now.append(p)
    return now, old


def goods(p: Paper) -> list[Bought]:
    """What an invoice sells. A list of pipe numbers under a line is not sold again."""
    ids = everywhere(p, "pipe_no")
    rows = [r for r in ordered_rows(p) if r.kind == "invoice_line"]
    # A row with a pipe number and no quantity or money only lists a piece, even when its words say "pipe".
    lines = [r for r in rows if not many(r, "pipe_no") or material(r.description) and {"quantity", "rate", "amount"} & set(figs(r))]
    if lines:
        out = [Bought(p, r, material(r.description), []) for r in lines]
        for b in out:
            if b.kind == "pipe" or b.kind is None and len(out) == 1 and ids:
                b.kind, b.ids = "pipe", ids
        return out
    text = material(f"{p.title} " + " ".join(r.description for r in p.rows)) or ("pipe" if ids else None)
    if "quantity" not in figs(p) and ids and all(map(proved, ids)):
        return [Bought(p, p, text, ids, count=len({k for f in ids for k in id_set(f.text)}))]
    return [Bought(p, p, text, ids)]


def sold_for(ctx: Papers, line: Line, papers: list[Paper]) -> tuple[list[Bought], str | None]:
    """What the invoices hold for this item, and a reason when that is not clear."""
    kind, mine = bought(line), []
    rivals = [l for l in ctx.lines if l is not line and bought(l) == kind]
    sizes = lambda t: {w for w in words(t) if w.replace(".", "").isdecimal() and len(w) > 1}
    for p in papers:
        for b in goods(p):
            if b.kind != kind:
                continue
            if rivals:
                here, there = len(sizes(b.text) & sizes(line.words)), max(len(sizes(b.text) & sizes(l.words)) for l in rivals)
                if there > here:
                    continue
                if there == here:
                    return mine, f"it is not clear which item the {kind} on {ctx.title(p)} was bought for"
            mine.append(b)
    return mine, None


def cover(ctx: Papers, line: Line, lots: list[Bought]) -> tuple[dict[str, Op], object, bool]:
    """(figures, a sum giving (needed, sold, book quantity missing), counted in pieces). Pieces are compared with pieces, weight with weight."""
    book = [(o, r) for _, ps in ends(ctx, line) for o, r in ps] if line.segs else [(ctx.claim(line, "quantity"), None)]
    rows = [r for s in line.segs for r in s.rows]
    pieces = bool(lots) and all(b.unit == "nos" for b in lots) and line.unit != "nos"
    ops = {f"i{i}": Op(fig(b.holder, "quantity"), f"quantity on {ctx.title(b.paper)}", missing=f"{ctx.title(b.paper)} shows no quantity", fixed=b.count, paper=b.paper.id) for i, b in enumerate(lots)}
    scale = {f"i{i}": Fraction(1000) if (b.unit, line.unit) == ("mt", "kg") else Fraction(1, 1000) if (b.unit, line.unit) == ("kg", "mt") else Fraction(1) for i, b in enumerate(lots)}
    if pieces and rows:
        ops |= {f"n{i}": Op(f, f"number, {ctx.where(r)}", fixed=None if f else 1, paper=ctx.owner[r.id].id) for i, r in enumerate(rows) for f in [fig(r, "number")]}
        ops |= {f"q{i}": qty_op(ctx, line, r) for i, r in enumerate(rows)}
    else:
        ops |= {f"b{i}": o for i, (o, _) in enumerate(book)}
        odd = next((b for b in lots if b.unit != line.unit and {b.unit, line.unit} != {"kg", "mt"}), None)
        if odd:
            ops["unit"] = Op(None, "unit", missing=f"{ctx.title(odd.paper)} counts in {odd.unit or 'no named unit'} and the book in {line.unit or 'no named unit'}", here=True)

    def work(v):
        sold = sum((Fraction(v[n]) * k for n, k in scale.items()), Fraction(0))
        if pieces and rows:
            n = sum((Fraction(v[f"n{i}"]) for i in range(len(rows))), Fraction(0))
            short = max(Fraction(0), n - sold)
            return n, sold, half_up(short * sum((Fraction(v[f"q{i}"]) for i in range(len(rows))), Fraction(0)) / n) if short else num(0)
        need = sum((signed(r, v[f"b{i}"]) if r is not None else Fraction(v[f"b{i}"]) for i, (_, r) in enumerate(book)), Fraction(0))
        return need, sold, num(max(Fraction(0), need - sold))

    return ops, work, pieces and bool(rows)


def traced(ctx: Papers) -> bool:
    """Does this file follow material back to the supplier at all? A pipeline does: invoices, or pipe numbers in the book. A small building bill often does not, and then a missing invoice is no reason to stop it."""
    return bool(ctx.of(K.INVOICE)) or any("pipe_no" in r.figures for p in ctx.of(K.MEASUREMENT_BOOK) for r in p.rows)


def _no_material(ctx: Papers, line: Line) -> bool:
    return claims_nothing(ctx, line) or bought(line) not in ctx.s.invoice_needed + ctx.s.invoice_noted


@rule("invoice_covers_measured", "1", STAGE, "Did the supplier sell as much as was measured?", [K.INVOICE, K.MEASUREMENT_BOOK],
      not_when="The item is labour only, or a material that settings do not ask an invoice for.",
      blind_to="An invoice that is not genuine. Material left over from an earlier bill. Cement, because that needs the concrete mix.",
      skip=_no_material)
def invoice_covers_measured(ctx: Papers, line: Line):
    now, _ = split_invoices(ctx)
    lots, unclear = sold_for(ctx, line, now)
    kind = bought(line)
    if unclear:
        yield plain("", Result.CANNOT_CHECK, "The invoice can't be tied to one item", [f"Can't check: {unclear}."], [p.id for p in now], "invoice")
        return
    if not lots:
        must = kind in ctx.s.invoice_needed and traced(ctx)
        yield plain("", Result.CANNOT_CHECK if must else Result.NOTE, "The supplier's invoice is missing" if must else "No supplier's invoice in the file",
                    [("Can't check: no" if must else "No") + f" {kind} invoice for this bill is in the file.", f"{line.name.capitalize()} needs {kind} from a supplier."] + ([] if must else ["The settings do not require one for this material." if kind not in ctx.s.invoice_needed else "No paper in this file ties material to a supplier, so none was expected here."]), route="invoice")
        return
    ops, work, pieces = cover(ctx, line, lots)

    def total(v):
        _, _, short = work(v)
        return over(v, short, ctx.s)

    j = Judge(ops | ctx.rates(line), total, ctx.s, ctx.worth(line), optional=RATES)

    def steps(v):
        out = [f"{ctx.title(b.paper)}: {said(j, f'i{i}')} {b.unit or ''}".strip() + "." for i, b in enumerate(lots)]
        if not v.open and not v.idle:
            need, sold, short = work(v.values)
            what = "pieces" if pieces else line.unit or ""
            out.append(f"Sold: {show(num(sold))} {what}. Measured: {show(num(need))} {what}.")
            if short:
                gap = f"{show(num(need - sold))} {what} have no invoice"
                out.append(gap + (f". At the average length that is {show(short)} {line.unit or ''}." if pieces else "."))
                out.append(money_step(ctx, line, v.effect))
        return out

    yield finding("", j, {Result.PASS: "Invoices cover what was measured", Result.NOTE: "Invoices are short by very little", Result.HOLD: "More was measured than was bought",
                          Result.ASK: "An invoice quantity is not proved yet"}, steps, "invoice")


@rule("pipe_on_invoice", "1", STAGE, "Is each measured pipe on a supplier's list?", [K.INVOICE, K.MEASUREMENT_BOOK],
      not_when="The invoices list no pipe numbers, or the book writes none.",
      blind_to="A pipe on the list that was never brought to site.",
      skip=lambda ctx, line: _no_material(ctx, line) or bought(line) != "pipe")
def pipe_on_invoice(ctx: Papers, line: Line):
    now, _ = split_invoices(ctx)
    lots, unclear = sold_for(ctx, line, now)
    listed = [(b.paper, f) for b in lots for f in b.ids]
    rows = [(r, f) for s in line.segs for r in s.rows for f in many(r, "pipe_no")]
    if unclear or not listed or not rows:
        return
    lists = {f"l{i}": Op(f, f"pipe number on {ctx.title(p)}", "ids", paper=p.id) for i, (p, f) in enumerate(listed)}
    got = {n: read(o, ctx.s) for n, o in lists.items()}
    sure = {k for r in got.values() if r.proven for k in r.options[0][0]}
    maybe = {n: {k for o, _ in r.options for k in o} for n, r in got.items() if not r.proven and not r.blocked}
    vague = [n for n, r in got.items() if r.loose]
    found: dict[str, Op] = {}
    for i, (r, f) in enumerate(rows):
        me = Op(f, f"pipe number, {ctx.where(r)}", "ids", paper=ctx.owner[r.id].id)
        mine = read(me, ctx.s)
        keys = {k for o, _ in mine.options for k in o}
        if mine.proven and keys <= sure:
            found[f"p{i}"] = me
            continue
        near = {n: lists[n] for n in lists if n in maybe and (maybe[n] & keys or n in vague)}
        ops = {"pipe": me, "quantity": qty_op(ctx, line, r), **near, **ctx.rates(line)}

        def total(v, near=tuple(near), r=r):
            have = sure | {k for n in near for k in v[n]}
            return Effect() if v["pipe"] <= have else over(v, v["quantity"], ctx.s, ((r.id, num(v["quantity"])),), tiny=False)

        j = Judge(ops, total, ctx.s, ctx.worth(line) / max(1, len(rows)), optional=RATES)
        yield finding(r.id, j, {Result.PASS: "Pipe is on the supplier's list", Result.HOLD: "This pipe is on no supplier's list", Result.NOTE: "Pipe is on the supplier's list, as far as we can read",
                                Result.ASK: "A pipe number is not proved yet"},
                      lambda v, j=j, r=r: [f"{ctx.where(r)}: pipe {said(j, 'pipe')}.", f"{len(listed)} number{'s' * (len(listed) > 1)} on {', '.join(dict.fromkeys(ctx.title(p) for p, _ in listed))} compared."]
                      + (["It is not among them.", money_step(ctx, line, v.effect)] if v.effect.qty and not v.open else []), "book", cannot="A pipe number is missing")      # route "book": the row is out, like a pipe measured twice
    if found:
        ops = found | {n: o for n, o in lists.items() if got[n].proven}

        def every(v):
            for n in ops:
                v[n]
            return Effect()

        j = Judge(ops, every, ctx.s)
        yield finding("ok", j, "Pipes are on the supplier's list", lambda v: [f"{len(found)} pipe number{'s' * (len(found) > 1)} in the book found on the supplier's lists."], "invoice_list")


@rule("invoice_used_twice", "1", STAGE, "Was an invoice already used for an earlier bill?", [K.INVOICE, K.LAST_BILL],
      not_when="No invoice stands behind this bill, or this is the first bill.",
      blind_to="An invoice reused on another project. Earlier bills that do not list their invoices.", per_line=False,
      skip=lambda ctx: not ctx.bill or not (split_invoices(ctx)[0] or cited(ctx.bill)))
def invoice_used_twice(ctx: Papers):
    now, old_papers = split_invoices(ctx)
    mine: list[tuple[Figure, Paper]] = [(f, p) for p in now for f in many(p, "invoice_no")[:1]]
    named = {k for f, _ in mine for k in ids_of(f, ctx)}
    mine += [(f, ctx.bill) for f in cited(ctx.bill) if not ids_of(f, ctx) & named]
    if not ctx.is_first and ctx.last is None and not ctx.earlier:
        yield plain("", Result.CANNOT_CHECK, "Can't tell if an invoice was used before", ["Can't check: the last bill is not in the file."], [p.id for p in now])
        return
    theirs = [(f, p) for p in ctx.earlier for f in cited(p)] + [(f, p) for p in old_papers for f in many(p, "invoice_no")[:1]]
    if not theirs:
        if ctx.earlier:
            yield plain("", Result.NOTE, "The earlier bills do not list their invoices", ["So nobody can tell from these papers if an invoice is used again."], [p.id for p in ctx.earlier])
        return
    clean: dict[str, Op] = {}
    for i, (f, p) in enumerate(mine):
        me = Op(f, f"invoice number, {ctx.title(p)}", "ids", paper=p.id)
        a = read(me, ctx.s)
        hit = False
        for g, q in theirs:
            other = Op(g, f"invoice number in {ctx.title(q)}", "ids", paper=q.id)
            b = read(other, ctx.s)
            if q.kind == K.INVOICE and p.kind == K.INVOICE and p.party and q.party and norm_id(p.party) != norm_id(q.party):
                continue           # two suppliers may use the same number
            if a.blocked or b.blocked or not any(x & y for x, _ in a.options for y, _ in b.options):  # type: ignore[operator]
                continue
            hit = True
            yield _reused(ctx, p, me, other, q, [x for x in now if x is not p])
            break
        if not hit:
            clean[f"i{i}"] = me
    if clean:
        ops = clean | {f"o{i}": Op(g, f"invoice number in {ctx.title(q)}", "ids", paper=q.id) for i, (g, q) in enumerate(theirs)}

        def every(v):
            for n in ops:
                v[n]
            return Effect()

        j = Judge(ops, every, ctx.s, ctx.worth(None))
        yield finding("", j, {Result.PASS: "Invoices are used once", Result.NOTE: "Invoices are used once, as far as we can read", Result.ASK: "An invoice number is not proved yet", Result.HOLD: ""},
                      lambda v: [f"{len(clean)} invoice{'s' * (len(clean) > 1)} compared with {len(theirs)} number{'s' * (len(theirs) > 1)} in earlier bills. None comes again."], cannot="An invoice number is missing")


def _reused(ctx: Papers, p: Paper, me: Op, other: Op, old: Paper, rest: list[Paper]) -> Finding:
    line = lots = None
    if p.kind == K.INVOICE:
        for l in ctx.lines:
            if bought(l) and not claims_nothing(ctx, l):
                got, unclear = sold_for(ctx, l, [p])
                if got and not unclear:
                    line, lots = l, got
                    break
    ops = {"now": me, "then": other}
    work = None
    if line:
        left, _ = sold_for(ctx, line, rest)
        more, work, _ = cover(ctx, line, left)
        ops |= more | ctx.rates(line)
        if ctx.last and line.last and lots:
            whole, both, pieces = cover(ctx, line, left + lots)
            if not pieces:
                known = {k for x in ctx.of(K.INVOICE) for f in many(x, "invoice_no") for k in ids_of(f, ctx)}
                if all(ids_of(f, ctx) <= known for f in cited(ctx.last)):
                    ops |= {f"w.{n}": o for n, o in whole.items()} | {"earlier": Op(fig(line.last, "quantity"), f"quantity in {ctx.title(ctx.last)}, {line.name}", paper=ctx.last.id)}
    whole_names = tuple(n for n in ops if n.startswith("w.") or n == "earlier")

    class Whole:
        def __init__(self, v):
            self.v = v

        def __getitem__(self, n):
            return self.v[f"w.{n}"]

    def total(v):
        if not v["now"] & v["then"]:
            return Effect()
        if not work:
            return Effect(num(1), None)
        if whole_names and v.maybe("earlier") is not None:
            need, sold, _ = both(Whole(v))
            if need + Fraction(v["earlier"]) <= sold:
                return Effect(real=True)
        _, _, short = work(v)
        return over(v, short, ctx.s) if short else Effect(real=True)

    j = Judge(ops, total, ctx.s, ctx.worth(line), optional=(*RATES, *whole_names))

    def steps(v):
        out = [f"{ctx.title(p)}: invoice number {said(j, 'now')}.", f"{ctx.title(old)} already lists {said(j, 'then')}."]
        if v.open:
            return out
        if not line:
            return out + ["The invoice can't be tied to one bill line, so no rupee figure is given. Ask for the right invoice."]
        if v.effect.qty:
            _, sold, _ = work(v.values)
            return out + [f"Without this invoice the others cover only {show(num(sold))} for {line.name}.", f"Not covered: {show(v.effect.qty)} {line.unit or ''}.", money_step(ctx, line, v.effect)]
        return out + ["But the invoices together are enough for both bills, so no money hangs on it."]

    f = finding(f"{p.id}:again", j, {Result.HOLD: "The same invoice was used in an earlier bill", Result.NOTE: "An invoice is listed in two bills, and it is enough for both", Result.ASK: "An invoice may have been used before",
                                     Result.PASS: "Invoice numbers differ"}, steps, "invoice_reuse", [p.id, old.id])
    f.line = line
    return f


# ------------------------------------------------------------------ tests

def reports(ctx: Papers, kind: str) -> list[Paper]:
    out = []
    for p in ctx.of(K.TEST_REPORT):
        t = fig(p, "test_type")
        m = fig(p, "material")
        text = " ".join([t.text or "" if t else "", m.text or "" if m else "", p.title, *(r.description for r in p.rows)])
        if material(text) == kind or kind == "concrete" and re.search(r"cube|compressive", text, re.I):
            out.append(p)
    return out


def _tested(line: Line) -> str | None:
    kind = material(line.words)
    return kind if kind == "concrete" else bought(line)


@rule("test_report_covers", "1", STAGE, "Is there a test report for each batch and each concreting date?", [K.TEST_REPORT, K.MEASUREMENT_BOOK],
      not_when="The settings ask no test for this kind of item (soil, plain concrete, shuttering, precast slabs, valves).",
      blind_to="A report copied from another work. Whether enough cubes were taken for the quantity.",
      skip=lambda ctx, line: claims_nothing(ctx, line) or _tested(line) not in ctx.s.test_needed)
def test_report_covers(ctx: Papers, line: Line):
    kind = _tested(line)
    found = reports(ctx, kind)
    yield from (_cubes if kind == "concrete" else _batches)(ctx, line, kind, found)


def cast_dates(h: Row | Paper) -> list[Figure]:
    """A report has several dates. Only the casting date counts, when it is named."""
    raw = h.figures if isinstance(h, Row) else h.fields
    named = [raw[k] for k in sorted(raw) if "cast" in k.lower()]
    return named or [raw[k] for k in sorted(raw) if canon(k).split("#")[0] == "date"]


def written_date(ctx: Papers, row: Row) -> Figure | None:
    """The date of a row, or the one written above it on the same page."""
    page = [r for r in ordered_rows(ctx.owner[row.id]) if r.page_id == row.page_id]
    return next((f for r in page[:page.index(row) + 1][::-1] if (f := fig(r, "date"))), None)


def _cubes(ctx: Papers, line: Line, kind: str, found: list[Paper]):
    dates = [(p, h, f) for p in found for h in [p, *ordered_rows(p)] for f in cast_dates(h)]
    rows = [r for s in line.segs for r in s.rows]
    if not rows:
        yield plain("", Result.CANNOT_CHECK, "Concreting dates can't be checked", [f"Can't check: the book shows no rows for {line.name}."], route="test")
        return
    dated = [(r, written_date(ctx, r)) for r in rows]
    bare = [r for r, f in dated if f is None]
    if len(bare) == len(rows) and not any(fig(r, "date") for p in ctx.of(K.MEASUREMENT_BOOK) for r in p.rows):
        yield plain("undated", Result.NOTE, "The book gives no concreting dates", ["No date stands beside any measurement in this book, so cube tests can't be matched day by day.", "The cube tests in the file are checked on their own."], [ctx.owner[bare[0].id].id], "test")
        return
    if bare:
        yield plain("undated", Result.CANNOT_CHECK, "A concreting date is missing", [f"Can't check: no date is written for {'; '.join(ctx.where(r) for r in bare[:3])}{' ...' if len(bare) > 3 else ''}."],
                    [ctx.owner[bare[0].id].id], "test")
    groups: dict[object, list[tuple[Row, Figure]]] = {}
    for r, f in dated:
        if f is not None:
            got = read(Op(f, "", "date"), ctx.s)
            groups.setdefault(got.options[0][0] if got.proven else f.id, []).append((r, f))
    covered: dict[str, Op] = {}
    days: list[str] = []
    for key, rs in sorted(groups.items(), key=lambda x: str(x[0])):
        r, f = rs[0]
        me = Op(f, f"date, {ctx.where(r)}", "date", paper=ctx.owner[r.id].id)
        options = {d for d, _ in read(me, ctx.s).options}
        label = show_date(key) if hasattr(key, "year") else "a date not proved yet"
        near = [(i, p, h, g) for i, (p, h, g) in enumerate(dates)]
        ops = {"day": me} | {f"d{i}": Op(g, f"casting date on {ctx.title(p)}", "date", paper=p.id) for i, p, h, g in near if {d for d, _ in read(Op(g, "", "date"), ctx.s).options} & options}
        # an open or unreadable date on another report could be the right one
        ops |= {f"d{i}": Op(g, f"casting date on {ctx.title(p)}", "date", paper=p.id) for i, p, h, g in near if f"d{i}" not in ops and read(Op(g, "", "date"), ctx.s).loose}
        strong = {}
        for i, p, h, g in near:
            a, b = fig(h, "strength") or fig(p, "strength"), fig(h, "required_strength") or fig(p, "required_strength")
            if f"d{i}" in ops and a and b:
                strong[f"d{i}"] = (f"s{i}", f"m{i}")
                ops |= {f"s{i}": Op(a, f"strength on {ctx.title(p)}", paper=p.id), f"m{i}": Op(b, f"required strength on {ctx.title(p)}", paper=p.id)}
        for i, (x, _) in enumerate(rs):
            ops[f"q{i}"] = qty_op(ctx, line, x)

        def total(v, ops=ops, strong=strong, rs=rs, label=label):
            hits = [n for n in ops if n[0] == "d" and n != "day" and v[n] == v["day"]]
            if not hits:
                raise Cannot(f"no cube test report in the file is for concrete of {show_date(v['day'])}")
            for n in hits:
                if n in strong and v[strong[n][0]] < v[strong[n][1]]:
                    parts = tuple((x.id, num(v[f"q{i}"])) for i, (x, _) in enumerate(rs))
                    return over(v, sum(q for _, q in parts), ctx.s, parts, tiny=False)
            return Effect()

        j = Judge(ops | ctx.rates(line), total, ctx.s, ctx.worth(line), optional=(*RATES, *(n for n in ops if n[0] in "dsmq" and n != "day")))
        v = j.run()
        if v.result == Result.PASS:
            covered |= {f"{len(covered)}.{n}": j.ops[n] for n in v.used}
            days.append(label)
            continue

        def steps(v, j=j, strong=strong, label=label):
            out = [f"Concrete of {label}: {', '.join(ctx.where(x) for x, _ in rs[:4])}."]
            for s, m in strong.values():
                if s in v.used and v.effect.qty:
                    out.append(f"Cube strength {said(j, s)}, required {said(j, m)}.")
            return out + ([money_step(ctx, line, v.effect)] if v.effect.qty else [])

        out = finding(f"{key}", j, {Result.HOLD: "The cube test failed", Result.NOTE: "Test dates are not all proved", Result.ASK: "A test date is not proved yet", Result.PASS: ""}, steps, "test",
                      cannot=f"No cube test for concrete of {label}" if options else "A concreting date can't be checked")
        if out.verdict.result == Result.CANNOT_CHECK:
            out.steps += ["A missing report is not a failed test. Ask for the report."]
            worth = [qty_value(ctx, line, x) for x, _ in rs]
            if all(w is not None for w in worth):
                out.bound = sum(worth, num(0))
                out.steps += [f"{rupees(out.bound)} of concrete was cast that day. Only this waits."]
        yield out
    if covered:
        def every(v):
            for n in covered:
                v[n]
            return Effect()

        j = Judge(covered, every, ctx.s)
        yield finding("ok", j, "Cube tests cover the concreting dates", lambda v: [f"A cube test report is in the file for: {', '.join(days)}."], "test")


def _batches(ctx: Papers, line: Line, kind: str, found: list[Paper]):
    now, _ = split_invoices(ctx)
    lots, _ = sold_for(ctx, line, now)
    if not found:
        must = traced(ctx); yield plain("", Result.CANNOT_CHECK if must else Result.NOTE, f"The {kind} test report is missing" if must else f"No {kind} test report in the file", [f"{'Can' + chr(39) + 't check: no' if must else 'No'} {kind} test report is in the file.", "A missing report is not a failed test. Ask for the report."], route="test")
        return
    invoices = list({b.paper.id: b.paper for b in lots}.values())
    rows = [r for s in line.segs for r in s.rows]
    for name, label, need in (("batch_no", "batch", [(p, f) for p in invoices for f in everywhere(p, "batch_no")] + [(ctx.owner[r.id], f) for r in rows for f in many(r, "batch_no")]),
                              ("pipe_no", "pipe", [(ctx.owner[r.id], f) for r in rows for f in many(r, "pipe_no")]),
                              ("invoice_no", "invoice", [(p, f) for p in invoices for f in many(p, "invoice_no")[:1]])):
        have = [(p, f) for p in found for f in everywhere(p, name)]
        if need and have:
            break
    else:
        yield plain("", Result.NOTE, "The test report names no batch", [f"{', '.join(ctx.title(p) for p in found)} is in the file.", "Neither side names a batch, pipe or invoice number that ties it to this material."], [p.id for p in found], "test")
        return
    ops = {f"n{i}": Op(f, f"{label} number on {ctx.title(p)}", "ids", paper=p.id) for i, (p, f) in enumerate(need)}
    ops |= {f"h{i}": Op(f, f"{label} number on {ctx.title(p)}", "ids", paper=p.id) for i, (p, f) in enumerate(have)}

    def total(v):
        tested = frozenset().union(*(v[f"h{i}"] for i in range(len(have))))
        for i in range(len(need)):
            if lost := v[f"n{i}"] - tested:
                raise Cannot(f"no {kind} test report in the file covers {label} {', '.join(sorted(lost)[:3])}")
        return Effect()

    j = Judge(ops, total, ctx.s, ctx.worth(line))
    yield finding("", j, {Result.PASS: "Test reports cover the material", Result.NOTE: "Test reports cover the material, as far as we can read", Result.ASK: "A batch number is not proved yet", Result.HOLD: ""},
                  lambda v: [f"{len(need)} {label} number{'s' * (len(need) > 1)} compared with {', '.join(ctx.title(p) for p in found)}. {'All are covered.' if not v.open else ''}".strip()], "test", cannot=f"No test report covers this {label}")
