"""What a rule is, what it returns, and the view of the project file that every rule shares."""
from __future__ import annotations
from collections.abc import Callable, Iterable
from dataclasses import dataclass, field
from decimal import Decimal
from functools import cached_property
from ..links import (ItemMatch, Segment, book_items, by_price, fig, figs, match_items, norm_item, norm_unit, only_alike, ordered_papers, ordered_rows, own_total, page_index, proved, serial, unit_of, whose_price)
from ..types import Figure, Paper, PaperKind, Result, Row
from .judge import ZERO, Effect, Judge, Op, Values, Verdict, num, read
from .num import half_up, rupees, show
from .settings import Settings

K = PaperKind


@dataclass(frozen=True)
class Rule:
    name: str                      # stable: saved results and screens refer to it
    version: str                   # goes up when the same papers could give another result
    stage: str                     # agreement, measurement, materials, running_bill, final_bill, freight
    asks: str                      # the question it answers, in plain words
    needs: tuple[PaperKind, ...]
    not_when: str                  # when it does not apply
    blind_to: str                  # what it can't catch
    run: Callable[..., Iterable["Finding"]]
    skip: Callable[..., bool]      # the not_when, as code
    per_line: bool = True


RULES: list[Rule] = []


def rule(name: str, version: str, stage: str, asks: str, needs: Iterable[PaperKind], not_when: str, blind_to: str,
         skip: Callable[..., bool] = lambda *a: False, per_line: bool = True):
    def add(fn):
        assert name not in {r.name for r in RULES}, name
        RULES.append(Rule(name, version, stage, asks, tuple(needs), not_when, blind_to, fn, skip, per_line))
        return fn
    return add


@dataclass
class Finding:
    key: str                       # makes the check id: rule + line + key
    verdict: Verdict
    title: str
    steps: list[str]
    judge: Judge | None = None
    route: str = "book"            # which way of working out the payable quantity it belongs to, see settle.py
    papers: list[str] = field(default_factory=list)
    gross: Decimal | None = None   # rupees on its own, before other findings on the same money are looked at
    figures: list[str] = field(default_factory=list)   # figures beyond those of the judge
    bound: Decimal | None = None   # open findings only: the most money that can hang on it. None: the whole line
    # filled in by run.py
    rule: Rule | None = None
    line: "Line | None" = None
    rupees: Decimal = ZERO
    result: Result = Result.PASS
    whole: str = "bill"            # the id of the bill, for checks that are about no single line: two project files must never share a check id

    @property
    def id(self) -> str:
        return ":".join(x for x in (self.rule.name, self.line.row.id if self.line else self.whole, self.key) if x)

    @property
    def figure_ids(self) -> list[str]:
        ops = self.judge.ops if self.judge else {}
        names = [n for n in self.verdict.used if n in ops]
        return list(dict.fromkeys([ops[n].fig.id for n in names if ops[n].fig] + self.figures))

    @property
    def paper_ids(self) -> list[str]:
        ops = self.judge.ops if self.judge else {}
        return list(dict.fromkeys([p for p in self.papers if p] + [ops[n].paper for n in self.verdict.used if n in ops and ops[n].paper]))


@dataclass
class Line:
    """One line of the bill, with everything the other papers say about it."""
    row: Row
    paper: Paper
    item: str
    figs: dict[str, Figure]
    agreed: Row | None = None
    agreed_link: ItemMatch | None = None
    last: Row | None = None
    last_link: ItemMatch | None = None
    segs: list[Segment] = field(default_factory=list)
    own: tuple[Segment, Row] | None = None      # the total of the book that is this line's, where one number has several totals
    maybe: str | None = None       # an item of the book that has the same price, and nothing else speaks for it
    place: str = ""                # "row 3, page 2": what it is known by when it has neither a number nor words

    @property
    def name(self) -> str:
        return f"item {self.row.item_no}" if self.row.item_no else f"\"{self.row.description[:40]}\"" if self.row.description.strip() else f"the line in {self.place}" if self.place else "this line"

    @property
    def nameless(self) -> bool:
        """Neither a number nor words were read: nothing can be looked for, on any paper. A person can say what the line is."""
        return not self.row.item_no and not self.row.description.strip()

    @property
    def words(self) -> str:
        """The agreement's own words when we have them: a bill often shortens them."""
        return (self.agreed.description if self.agreed and self.agreed_link and self.agreed_link.certain else "") + " " + self.row.description

    @cached_property
    def unit(self) -> str | None:
        return unit_of(self.row) or (unit_of(self.agreed) if self.agreed else None)


def _price_of(row: Row | None) -> Decimal | None:
    f = fig(row, "rate", "agreed_rate") if row else None
    return f.value if f else None


class Papers:
    """The project file as the rules see it. Built once, never changed."""
    BILL, LINE = K.RUNNING_BILL, "bill_line"        # the paper that asks for money, and the kind its rows have

    def __init__(self, papers: list[Paper], s: Settings):
        self.s = s
        self.all = ordered_papers(papers)
        self.owner: dict[str, Paper] = {r.id: p for p in self.all for r in p.rows}
        bills = self.of(self.BILL)
        self.bill: Paper | None = max(bills, key=lambda p: (serial(p) or 0, p.id), default=None)
        self.bill_no = serial(self.bill) if self.bill else None
        self.earlier = sorted([p for p in self.of(K.LAST_BILL) + [b for b in bills if b is not self.bill]
                               if self.bill_no is None or serial(p) is None or serial(p) < self.bill_no], key=lambda p: (serial(p) or 0, p.id))
        self.last: Paper | None = self.earlier[-1] if self.earlier else None
        if self.last and self.bill_no and serial(self.last) and serial(self.last) != self.bill_no - 1:
            self.last = None       # an older bill is not the last bill
        self.agreed_rows = [r for p in self.of(K.AGREEMENT) for r in ordered_rows(p) if r.kind == "rate_line"]
        self.lines = self._lines()

    def of(self, kind: PaperKind) -> list[Paper]:
        return [p for p in self.all if p.kind == kind]

    @cached_property
    def is_first(self) -> bool:
        """The bill says so, or it has no number and says it line by line: this bill and "up to date" are the same everywhere, so nothing was billed before."""
        if self.bill_no is not None or self.earlier or self.bill is None:
            return self.bill_no == 1
        L = [figs(r) for r in ordered_rows(self.bill) if r.kind == "bill_line"]; both = [(a.value, b.value) for f in L if (a := f.get("quantity")) and (b := f.get("upto_quantity")) and a.value is not None and b.value is not None and a.value > 0]
        return len(both) >= 2 and all(a == b for a, b in both) and not any((x := f.get("previous_quantity")) and x.value for f in L)

    @cached_property
    def is_final(self) -> bool:
        f = fig(self.bill, "final") if self.bill else None
        return bool(self.bill) and ("final" in f"{self.bill.title} {self.bill.number}".lower() or bool(f and (f.text or "").strip().lower() in ("yes", "final", "true", "1")))

    def _lines(self) -> list[Line]:
        if not self.bill:
            return []
        rows = [r for r in ordered_rows(self.bill) if r.kind == self.LINE]
        agreed = match_items(rows, self.agreed_rows)
        last_rows = [r for r in ordered_rows(self.last) if r.kind == "bill_line"] if self.last else []
        last = match_items(rows, last_rows)
        by_id = {r.id: r for r in self.agreed_rows + last_rows}
        # The book uses item numbers. The bill's number is tried first, then the number of the agreement line it was matched to.
        known = {norm_item(r.item_no) for r in rows + self.agreed_rows if r.item_no}
        self.book, self.unplaced = book_items(self.all, known)
        self.doubt: dict[str, list[tuple[Paper, Row]]] = {}     # item -> headings in the book that may name it; an open number leaves every item it could be open
        for p in self.of(K.MEASUREMENT_BOOK):
            for r in ordered_rows(p):
                if r.kind == "note" and (f := fig(r, "item_no")) and not proved(f):
                    for n in dict.fromkeys([*(norm_item(c.text) for c in f.candidates), norm_item(r.item_no)]):
                        self.doubt.setdefault(n, []).append((p, r))
        out = []; own = self._book_counts_like_the_bill(rows, agreed, by_id); priced = by_price(rows, self.all)
        for r in rows:
            a, l = agreed.get(r.id), last.get(r.id)
            if a is None:          # a second line for an item that is already matched
                a = match_items([r], self.agreed_rows).get(r.id)
                b = by_id.get(a.right) if a and a.certain else None; taken = b is not None and norm_item(r.item_no) and norm_item(b.item_no) and norm_item(r.item_no) != norm_item(b.item_no) and any(m.right == b.id and norm_item(x.item_no) == norm_item(b.item_no) for x in rows if (m := agreed.get(x.id)))
                a = a if b is not None and not taken else None      # item 10 of the agreement is item 10 of the bill. Item 3, in much the same words, is other work at another price
            if r.said_item and (b := next((x for x in self.agreed_rows if x.item_no and norm_item(x.item_no) == norm_item(r.said_item)), None)):
                a = ItemMatch(r.id, b.id, True, "what a person said", ())
            ar, lr = by_id.get(a.right) if a else None, by_id.get(l.right) if l else None
            item = norm_item(r.item_no)
            if a and a.certain and ar.item_no and norm_item(ar.item_no) != item and not (own and item):
                item = norm_item(ar.item_no)       # the bill is numbered differently; the book follows the agreement
            k, same = priced.get(r.id, (None, False)); segs = self.book.get(item, [])
            if k and same:                         # price and quantity of the line stand in the book under this number
                item, segs = k, self.book.get(k, segs)
            q = fig(r, "quantity"); total = own_total(segs, q.value if q else None)
            out.append(Line(r, self.bill, item, figs(r), ar, a, lr, l, segs, total, None if segs else k, self.where(r)))
        return out

    def short(self, *kinds: PaperKind, line: Line | None = None) -> str | None:
        """A person said that a row of such a paper is not among those we have, or a picture shows rows of another page only in part. Then what is there can't be too little. A picture that is cut off counts for the lines that have rows on it."""
        near = {r.page_id for s in line.segs for r in s.rows} if line is not None else set()
        L = [self.page(p, i) for p in self.all if p.kind in kinds for i in p.short_pages]; C = [self.page(p, i) for p in self.all if p.kind in kinds for i in p.cut_pages if i in near]
        return f"somebody said that a row is missing in what was read on {' and '.join(L[:3])}" if L else f"the picture of {' and '.join(C[:3])} also shows a part of another page, and the rows on that part can't all be read" if C else None

    def strange_price(self, line: Line) -> tuple[Row, str] | None:
        """A rate in the book under this item that is exactly the agreed price of another one: the total beside it may belong there."""
        own = _price_of(line.agreed)
        for p in self.of(K.MEASUREMENT_BOOK):
            for r in p.rows:
                if r.kind == "book_rate" and r.item_no and norm_item(r.item_no) == line.item and (f := fig(r, "rate")) and f.value and f.value != own and (k := whose_price(f.value, line.item, self.agreed_rows)):
                    return r, k
        return None

    def _book_counts_like_the_bill(self, rows: list[Row], agreed: dict[str, ItemMatch], by_id: dict[str, Row]) -> bool:
        """Where bill and agreement number an item differently: whose number does the book write? Its own rates and totals tell."""
        seen: dict[str, set] = {}
        for p in self.of(K.MEASUREMENT_BOOK):
            for r in p.rows:
                if r.item_no and r.kind in ("total", "book_rate", "book_amount"):
                    seen.setdefault(norm_item(r.item_no), set()).update(f.value for f in r.figures.values() if f.value is not None and f.value > 1)
        bill = agreement = 0
        for r in rows:
            m = agreed.get(r.id); mine = {f.value for n in ("rate", "quantity", "amount") if (f := fig(r, n)) and f.value is not None}
            if m and m.certain and r.item_no and (theirs := norm_item(by_id[m.right].item_no)) and theirs != norm_item(r.item_no):
                bill += bool(mine & seen.get(norm_item(r.item_no), set())); agreement += bool(mine & seen.get(theirs, set()))
        return bill > agreement

    # ---- names a clerk knows

    def page(self, paper: Paper, page_id: str) -> str:
        f = next((x for r in paper.rows if r.page_id == page_id and (x := r.figures.get("page_no"))), None)
        if f and f.text:
            return f"page {f.text}"
        i = page_index(paper, page_id)[0]
        first = paper.fields.get("first_page")
        if first and first.value is not None:
            return f"page {int(first.value) + i}"
        return f"sheet {i + 1}"

    def where(self, row: Row) -> str:
        return self._labels[row.id]

    @cached_property
    def _labels(self) -> dict[str, str]:
        """"row 3, page 44" for every row, counted once per page and kind."""
        out: dict[str, str] = {}
        for p in self.all:
            seen: dict[tuple[str, str], int] = {}
            pages = {x: self.page(p, x) for x in {r.page_id for r in p.rows}}
            for r in ordered_rows(p):
                seen[r.page_id, r.kind] = n = seen.get((r.page_id, r.kind), 0) + 1
                out[r.id] = f"row {n}, {pages[r.page_id]}"
        return out

    @staticmethod
    def title(p: Paper) -> str:
        if p.number and p.title and p.title.lower() in p.number.lower():
            return p.number
        return f"{p.title} {p.number}" if p.number and p.title and p.number not in p.title else p.title or p.number or p.kind.replace("_", " ")

    # ---- figures of a bill line

    def claim(self, line: Line, name: str) -> Op:
        plain = {"quantity": "quantity in this bill", "previous_quantity": "\"up to last bill\" quantity", "upto_quantity": "\"up to date\" quantity",
                 "rate": "rate in the bill", "amount": "amount in the bill"}[name]
        return Op(line.figs.get(name), f"{plain}, {line.name}", missing=f"the bill does not show the {plain} for {line.name}", paper=line.paper.id)

    def agreed(self, line: Line, *names: str) -> Op:
        label = f"{names[0].replace('_', ' ')} in the agreement, {line.name}"
        if not self.agreed_rows:
            return Op(None, label, missing="the agreement is not in the file")
        if not line.agreed:
            return Op(None, label, missing=f"{line.name} was not found in the agreement we have", here=line.nameless)
        if not line.agreed_link.certain and not line.agreed_link.figures:
            return Op(None, label, missing=f"it is not clear which agreement line {line.name} is", here=True)
        return Op(fig(line.agreed, *names), label, missing=f"the agreement does not show the {names[0].replace('_', ' ')} for {line.name}", paper=self.owner[line.agreed.id].id)

    def link_ops(self, match: ItemMatch | None) -> dict[str, Op]:
        """The open item numbers a match rests on."""
        if not match or match.certain:
            return {}
        every = {f.id: f for p in self.all for r in p.rows for f in r.figures.values()}
        return {f"link{i}": Op(every[x], "item number", "id") for i, x in enumerate(match.figures)}

    def rates(self, line: Line) -> dict[str, Op]:
        """Both rates. Quantities are priced at the lower one: that is what the papers support."""
        return {"agreed_rate": self.agreed(line, "rate"), "claimed_rate": self.claim(line, "rate")}

    def worth(self, line: Line | None) -> Decimal:
        """Rupees behind a line, for sorting only. Never shown as proof."""
        if not line:
            f = fig(self.bill, "total") if self.bill else None
            return f.value if f and f.value is not None else ZERO
        for op in (self.claim(line, "amount"),):
            r = read(op, self.s)
            if r.options:
                return num(r.options[0][0])
        q, p = read(self.claim(line, "quantity"), self.s), read(self.claim(line, "rate"), self.s)
        return num(q.options[0][0] * p.options[0][0]) if q.options and p.options else ZERO


RATES = ("agreed_rate", "claimed_rate")


def price(v: Values) -> Decimal | None:
    have = [num(x) for x in (v.maybe("agreed_rate"), v.maybe("claimed_rate")) if x is not None]
    return min(have) if have else None


def over(v: Values, qty, s: Settings, rows: tuple[tuple[str, Decimal], ...] = (), tiny: bool | None = None) -> Effect:
    """A quantity claimed too much (or too little, when negative), priced only when there is one."""
    qty = num(qty)
    if qty == 0:
        return Effect()
    p = price(v)
    return Effect(qty, None if p is None else half_up(qty * p), abs(qty) <= s.qty_step if tiny is None else tiny, rows)


def said(judge: Judge, name: str) -> str:
    """A figure as written, for the steps. An open figure is shown as "not proved yet", never as our guess."""
    op = judge.ops[name]
    if op.fixed is not None:
        return show(op.fixed) if not isinstance(op.fixed, str) else op.fixed
    r = read(op, judge.s)
    if r.blocked:
        return "(nothing)"
    if not r.proven:
        return "(not proved yet)"
    return (op.fig.text or show(op.fig.value)).strip()


def finding(key: str, judge: Judge, titles: dict[Result, str] | str, steps: Callable[[Verdict], list[str]], route: str = "book",
            papers: Iterable[str] = (), cannot: str = "Can't be checked") -> Finding:
    v = judge.run()
    t = titles if isinstance(titles, str) else titles.get(v.result) or titles[Result.HOLD]
    if v.result == Result.CANNOT_CHECK:
        lines = [f"Can't check: {v.blocked}."]
        t = cannot
    else:
        lines = [x for x in steps(v) if x]
    if v.result == Result.ASK:
        t = titles.get(Result.ASK, "A figure is still open") if isinstance(titles, dict) else "A figure is still open"
    if v.open:
        lines += [f"Not proved yet: {judge.ops[n].role}{_why(judge.ops[n])}. " + ("Money is held only on proved figures." if v.firm else "Another reading would change the result.") for n in v.open[:5]]
        if len(v.open) > 5:
            lines.append(f"And {len(v.open) - 5} more open figures.")
    if v.idle and v.result != Result.CANNOT_CHECK:
        some = "; ".join(judge.ops[n].role for n in v.idle[:3]) + ("; ..." if len(v.idle) > 3 else "")
        lines.append(f"Not proved, but no likely reading changes the result, so nobody is asked: {some}.")
    if v.result == Result.NOTE and v.effect.qty < 0 or (v.effect.money or ZERO) < 0 and v.result == Result.NOTE:
        lines.append("The difference does not raise the bill, so no money is held for it.")
    elif v.result == Result.NOTE and v.effect.kind(judge.s) == "note" and not v.idle:
        lines.append("Too small to stop a payment.")
    return Finding(key, v, t, lines, judge, route, list(papers), gross=v.effect.money)


def _why(op: Op) -> str:
    return f" ({op.fig.blocker})" if op.fig and op.fig.blocker else " (typed and read the same every time, but no sum and no second paper shows it)" if only_alike(op.fig) else ""


def plain(key: str, result: Result, title: str, steps: list[str], papers: Iterable[str] = (), route: str = "other") -> Finding:
    """A finding that rests on what is in the file, not on a sum."""
    assert result in (Result.CANNOT_CHECK, Result.ASK, Result.NOTE), "pass and hold need proved figures"
    return Finding(key, Verdict(result, Effect(), [], [], []), title, steps, None, route, list(papers))


def claims_nothing(ctx: Papers, line: Line) -> bool:
    q, a = read(ctx.claim(line, "quantity"), ctx.s), read(ctx.claim(line, "amount"), ctx.s)
    return q.proven and q.options[0][0] == 0 and (bool(a.blocked) or a.proven and a.options[0][0] == 0)


def qty_value(ctx: Papers, line: Line, row: Row) -> Decimal | None:
    """Rupee value of one measurement, only when its quantity and a rate are proved."""
    f = figs(row)
    q = read(Op(f.get("quantity") or f.get("length") or f.get("number"), "quantity"), ctx.s)
    p = [r.options[0][0] for o in ctx.rates(line).values() if (r := read(o, ctx.s)).proven]
    return half_up(abs(q.options[0][0]) * min(p)) if q.proven and p else None  # type: ignore[type-var,arg-type]


__all__ = [n for n in dir() if not n.startswith("__")]
