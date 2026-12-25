"""Is the unit really there?

No sum proves a word. "Cum" in the agreement and "Sqm" in the bill can stop a payment, so both have to be seen by a look at that line alone, not only by the reading of the whole page. This notes, for every priced line, whether such a look says the same unit, another one, or was never taken.
"""
from __future__ import annotations
from collections import defaultdict
from ..links import norm_unit
from ..reader.units import by_line, shown
from ..types import Paper, Row


def units_seen(papers: list[Paper], reads: dict[str, list[dict]]) -> None:
    R: dict[str, dict[str, Row]] = defaultdict(dict)
    for p in papers:
        for r in p.rows:
            if r.kind in ("rate_line", "bill_line") and any(f.box and f.box.page_id == r.page_id for f in r.figures.values()):
                R[r.page_id][r.id] = r
    for page, rows in R.items():
        U = by_line({i: [((f.box.x0 + f.box.x1) / 2, (f.box.y0 + f.box.y1) / 2) for f in r.figures.values() if f.box and f.box.page_id == page] for i, r in rows.items()}, shown(reads.get(page, [])))
        for i, r in rows.items():
            for f in r.figures.values():
                if f.unit:
                    f.unit_seen = norm_unit(f.unit) in U[i] if i in U else None
