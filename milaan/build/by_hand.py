"""A person says which item of the bill a block of measurements belongs to.

Many books carry no item number over a block, or one that is not on the bill. Milaan does not guess then: the block has an open figure `item_no`,
and the answer of a person gives all rows of the block to that item. From there on the usual checks decide: what is measured has to match what is billed.
"""
from __future__ import annotations
from ..links import norm_item
from ..types import Box
from .rows import Draft, Seg
from .view import Spot

ROWS = ("measurement", "total", "part_total", "brought_forward", "carried_forward", "book_rate", "book_amount")


def _round(boxes: list[Box]) -> Box | None:
    return Box(page_id=boxes[0].page_id, x0=min(b.x0 for b in boxes), y0=min(b.y0 for b in boxes), x1=max(b.x1 for b in boxes), y1=max(b.y1 for b in boxes)) if boxes else None


def by_hand(rows: list[Draft], segs: list[Seg], told: dict[str, str | None]) -> None:
    """rows: in the order of the book. A block without a number is what stands on one page up to a total."""
    said = lambda d: norm_item(told[k]) if told.get(k := f"{d.id}.item_no") else None; was = now = None; block: list[Draft] = []; blocks: list[list[Draft]] = []; new: dict[str, str] = {}
    for d in rows:
        if "item_no" in d.figs:                               # a heading: what a person reads there holds for the rows under it
            was, now, block = d.item, said(d), []
            if now:
                new[d.id] = now
            continue
        if d.kind not in ROWS or d.kind == "struck_out":
            continue
        if now and d.item in (was, None):
            new[d.id] = now; block = []; continue
        if d.item is not None:
            block = []; continue
        if not block or block[-1].page_id != d.page_id:
            block = []; blocks.append(block)
        block.append(d)
        if d.kind == "total":
            block = []
    for b in blocks:
        if not any(d.kind == "measurement" or d.kind == "total" for d in b):
            continue
        b[0].figs["item_no"] = Spot([], _round([d.box for d in b if d.box])); n = said(b[0])
        for d in b if n else []:
            new[d.id] = n
    for d in rows:
        d.item = new.get(d.id, d.item)
    for s in segs:
        mine = [d for d in (*s.rows, s.bf, s.total) if d is not None]
        for d in mine:
            d.item = new.get(d.id, d.item)
        s.item = next((new[d.id] for d in mine if d.id in new), s.item)
