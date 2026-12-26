"""What a person put right on a page beyond a single figure: a row that Milaan left out, typed from the page, and the item a row belongs to.

Both are kept with the page and laid over the papers after the reader's own result, so another reading of the page never loses them. Every figure that comes from here says who typed it.
A typed row goes through the same rules as any other: quantity x rate, the total of the bill, the agreement and the book are compared with it.
"""
from __future__ import annotations
import re
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
from .links import canon, ordered_rows
from .types import Box, Figure, Page, Paper, PaperKind as K, Proof, ProofKind, Row, State, TypedRow

# The kind of row that a paper is made of, and the figures it can have. The first of them make a row of their own
TYPED: dict[K, tuple[str, tuple[str, ...]]] = {
    K.RUNNING_BILL: ("bill_line", ("quantity", "rate", "amount", "qty_agreement", "agreed_rate", "agreed_amount", "qty_last_bill", "previous_rate", "previous_amount", "qty_this_bill", "qty_upto_date", "upto_rate", "upto_amount", "previous_quantity", "upto_quantity")),
    K.LAST_BILL: ("bill_line", ("quantity", "rate", "amount", "qty_upto_date", "upto_amount", "upto_quantity")),
    K.MEASUREMENT_BOOK: ("measurement", ("number", "length", "breadth", "depth", "quantity", "total")),
    K.AGREEMENT: ("rate_line", ("quantity", "rate", "amount")),
    K.INVOICE: ("invoice_line", ("quantity", "rate", "amount")),
    K.FREIGHT_BILL: ("bill_line", ("lr_no", "weight", "rate", "amount")),
}
TEXT = {"lr_no"}      # these are names, not numbers
NUMBER = re.compile(r"-?[\d,]*\.?\d+")


class NotANumber(ValueError):
    """The field that holds no number."""


def value(text: str) -> Decimal | None:
    t = text.strip().replace("\u20b9", "").strip()
    if not NUMBER.fullmatch(t): return None
    try: return Decimal(t.replace(",", ""))
    except InvalidOperation: return None


def typed_row(page_id: str, kind: K, n: int, who: str, item_no: str, description: str, unit: str, figures: dict[str, str], box: list[float] | None) -> TypedRow:
    """Checks what was typed. Only figures that such a row can have, and only numbers."""
    row, fields = TYPED[kind]; kept = {k: v.strip() for k, v in figures.items() if v.strip()}; known = {canon(x) for x in fields}
    for k, v in kept.items():
        if canon(k) not in known or k not in TEXT and value(v) is None: raise NotANumber(k)
    if not set(kept) - TEXT: raise NotANumber(next(x for x in fields if x not in TEXT))
    if kind == K.MEASUREMENT_BOOK and set(kept) == {"total"}: row = "total"
    at = [max(0., min(1., x)) for x in box] if box else None
    if at and (at[2] - at[0] < .002 or at[3] - at[1] < .002): at = None
    return TypedRow(id=f"{page_id}.p{n}", kind=row, item_no=item_no.strip() or None, description=" ".join(description.split()), unit=unit.strip() or None, figures=kept, box=at, who=who, at=datetime.now(timezone.utc).isoformat(timespec="seconds"))


def _figure(row: TypedRow, page_id: str, name: str, text: str) -> Figure:
    b = row.box; return Figure(id=f"{row.id}.{name}", field=name, text=text, value=None if name in ("item_no", *TEXT) else value(text), unit=None if name in ("item_no", *TEXT) else row.unit, state=State.ACCEPT, read_by="person", proofs=[Proof(kind=ProofKind.PERSON, text=f"{row.who} typed it from the page")],
                               box=Box(page_id=page_id, x0=b[0], y0=b[1], x1=b[2], y1=b[3]) if b else None)


def _top(r: Row) -> float | None:
    return min((f.box.y0 for f in r.figures.values() if f.box and f.box.page_id == r.page_id), default=None)


def _with_typed(paper: Paper, page: Page) -> list[Row]:
    """The rows of the paper with the typed ones in their place: by the mark on the page, and without a mark after the last row of the same kind."""
    rows = list(ordered_rows(paper))
    for t in page.typed_rows:
        figures = {n: _figure(t, page.id, n, x) for n, x in ([("item_no", t.item_no)] if t.item_no else []) + list(t.figures.items())}
        new = Row(id=t.id, paper_id=paper.id, page_id=page.id, order=0, kind=t.kind, item_no=t.item_no, description=t.description, figures=figures); mine = [i for i, r in enumerate(rows) if r.page_id == page.id]
        if t.box: at = next((i for i in mine if (y := _top(rows[i])) is not None and y > t.box[1]), mine[-1] + 1 if mine else None)
        else: at = max((i for i in mine if rows[i].kind == t.kind), default=mine[-1] if mine else -1) + 1 if mine else None
        if at is None:                                        # nothing else was read on this page: behind the pages before it
            before = set(paper.page_ids[:paper.page_ids.index(page.id)]) if page.id in paper.page_ids else set(); at = max((i for i, r in enumerate(rows) if r.page_id in before), default=-1) + 1
        rows.insert(at, new)
    seen: dict[str, int] = {}; out = []
    for r in rows: n = seen[r.page_id] = seen.get(r.page_id, -1) + 1; out.append(r.model_copy(update={"order": n}) if r.page_id == page.id else r)
    return out


def _with_items(paper: Paper, said: dict[str, tuple[str, str]]) -> list[Row]:
    """The item a person named. A line of the bill keeps a number of its own, because bill and agreement can count differently. In a book the rows below that have no number go with it, down to the next number or the end of the page."""
    out = []; under: tuple[str, str] | None = None
    for r in ordered_rows(paper):
        if out and out[-1].page_id != r.page_id: under = None
        got = said.get(r.id)
        if r.kind == "measurement": under = got or (None if r.item_no else under); got = under if got or not r.item_no else None
        if got:
            no, who = got; own = r.kind == "bill_line" and r.item_no; old = r.figures.get("item_no")
            f = Figure(id=old.id if old else f"{r.id}.item_no", field="item_no", text=no, state=State.ACCEPT, read_by="person", proofs=[Proof(kind=ProofKind.PERSON, text=f"{who} said which item this is")], box=old.box if old else None)
            r = r.model_copy(update={"said_item": no if r.kind == "bill_line" else None, **({} if own else {"item_no": no, "figures": {"item_no": f, **{k: x for k, x in r.figures.items() if k != "item_no"}}})})
        out.append(r)
    return out


def put_right(papers: list[Paper], pages: list[Page]) -> list[Paper]:
    """Lays over the papers what people said about their rows."""
    by = {g.id: g for g in pages if g.typed_rows or g.said_items or g.rows_missing}
    if not by: return papers
    out = []
    for p in papers:
        mine = [by[i] for i in p.page_ids if i in by]
        if not mine: out.append(p); continue
        p = p.model_copy(update={"short_pages": [g.id for g in mine if g.rows_missing]})
        for g in mine:
            if g.typed_rows: p = p.model_copy(update={"rows": _with_typed(p, g)})
        said = {r: (no, who) for g in mine for r, (no, who) in g.said_items.items()}
        out.append(p.model_copy(update={"rows": _with_items(p, said)}) if said else p)
    return out
