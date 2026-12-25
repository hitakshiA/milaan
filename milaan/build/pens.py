"""A typed figure with another one written beside it by hand is not settled, however well it multiplies out: on a checked bill the pen is newer than the type. The typed one stays as it was read, loses its proof, and a person says which counts."""
from __future__ import annotations
from ..reader.pens import near, said
from ..solve.figures import clean, value
from ..types import Figure, Paper, State


BESIDE = "another figure is written beside it in pen"


def pens(papers: list[Paper], reads: dict[str, list[dict]]) -> None:
    P = {i: [(r["box"], t) for r in R if r["kind"] == "pen" and (t := said(r["text"]))] for i, R in reads.items()}
    for p in papers:
        F = [f for f in [*p.fields.values(), *(f for r in p.rows for f in r.figures.values())] if f.box is not None and f.value is not None and f.read_by != "person" and P.get(f.box.page_id)]; C = [f for f in F if beside(f, P[f.box.page_id])]
        for f in [*C, *(f for f in F if f not in C and any(again(f, c) for c in C))]:
            f.state = State.REVIEW; f.proofs = []; f.blocker = BESIDE


def again(f: Figure, c: Figure) -> bool:
    """The same figure a second time on the line of a corrected one: "present" and "up to date" say the same on a first bill. The checker corrects both, and one of the two notes is often too pale or too close to a signature to be read."""
    a, b = f.box, c.box; return a.page_id == b.page_id and f.value == c.value and f.value not in (0, 1) and abs((a.y0 + a.y1) - (b.y0 + b.y1)) / 2 < max(a.y1 - a.y0, b.y1 - b.y0)


def beside(f: Figure, P: list[tuple[dict, str]]) -> bool:
    """Is a figure written by hand at this typed one, and a different one?"""
    b = f.box; return any(near((q["x0"], q["y0"], q["x1"], q["y1"]), (b.x0, b.y0, b.x1, b.y1)) and value(clean(t)) != f.value for q, t in P)
