"""Where a person has to look. A figure nobody found a place for carries the stretch of its whole row, and a ring around three numbers can't ask for a fourth.
Its column is known, though: the same field stands at one place in the other rows of the page. The ring goes there, at the height of its own row."""
from __future__ import annotations
from collections import defaultdict
from statistics import median
from ..places import crowded
from ..types import Box, Figure, Paper, State


def _own(F: list[Figure]) -> dict[str, Figure]:
    """The figures of one row that have a place of their own: no other figure of the row stands in their box."""
    return {f.field: f for f in F if f.box is not None and not crowded(f, F)}


def rings(papers: list[Paper], least: int = 2) -> int:
    """Gives every open figure without a place of its own the cell it should stand in. Accepted figures are never touched. Returns how many were moved."""
    n = 0; mid = lambda b: (b.y0 + b.y1) / 2
    for p in papers:
        at: dict[tuple[str, str], list[Box]] = defaultdict(list); lean: dict[tuple[str, str, str], list[float]] = defaultdict(list); rows = [r for r in p.rows if r.kind == "measurement"]
        for r in rows:
            own = _own(list(r.figures.values()))
            for k, f in own.items():
                at[f.box.page_id, k].append(f.box)
                for j, g in own.items():
                    if j != k and g.box.page_id == f.box.page_id: lean[f.box.page_id, k, j].append(mid(f.box) - mid(g.box))      # writing slopes: how much higher or lower this column stands than that one
        for r in rows:
            F = list(r.figures.values()); own = _own(F)
            for f in F:
                if f.box is None or f.field in own or f.state == State.ACCEPT or len(C := at[f.box.page_id, f.field]) < least: continue
                S = {k: g.box for k, g in own.items() if g.box.page_id == f.box.page_id and f.box.y0 - .01 <= mid(g.box) <= f.box.y1 + .01}; Y = [mid(b) + median(L) for k, b in S.items() if len(L := lean[f.box.page_id, f.field, k]) >= least]
                if not S: continue          # nothing of this row was found at a place of its own: its height is a guess, and a small ring would only point wrongly with more confidence
                h = median(b.y1 - b.y0 for b in C); y0, y1 = (median(Y) - h / 2, median(Y) + h / 2) if Y else (min(b.y0 for b in S.values()), max(b.y1 for b in S.values()))
                x0, x1 = median(b.x0 for b in C), median(b.x1 for b in C); more = max(.12 * (x1 - x0), .5 * h)      # a hand strays from its column, and "2x2" is wider than "2"
                f.box = Box(page_id=f.box.page_id, x0=max(0, x0 - more), y0=max(0, y0), x1=min(1, x1 + more), y1=min(1, y1)); n += 1
    return n
