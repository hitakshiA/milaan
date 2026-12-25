"""Which figure stands in whose box."""
from __future__ import annotations
from .types import Box, Figure


def holds(a: Box, b: Box) -> bool:
    """The middle of b lies in a."""
    return a.page_id == b.page_id and a.x0 <= (b.x0 + b.x1) / 2 <= a.x1 and a.y0 - .01 <= (b.y0 + b.y1) / 2 <= a.y1 + .01


def crowded(f: Figure, F: list[Figure]) -> bool:
    """Another figure of the row stands in this one's box."""
    return f.box is not None and any(g is not f and g.box is not None and holds(f.box, g.box) for g in F)
