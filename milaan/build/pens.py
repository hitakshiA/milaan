"""A typed figure with another one written beside it by hand is not settled, however well it multiplies out: on a checked bill the pen is newer than the type. The typed one stays as it was read, loses its proof, and a person says which counts."""
from __future__ import annotations
from ..reader.pens import near, said
from ..solve.figures import clean, value
from ..types import Figure, Paper, State


BESIDE = "another figure is written beside it in pen"


def pens(papers: list[Paper], reads: dict[str, list[dict]]) -> None:
    P = {i: [(r["box"], t) for r in R if r["kind"] == "pen" and (t := said(r["text"]))] for i, R in reads.items()}
    for p in papers:
        for f in [*p.fields.values(), *(f for r in p.rows for f in r.figures.values())]:
            if f.box is None or f.value is None or f.read_by == "person" or not P.get(f.box.page_id):
                continue
            if beside(f, P[f.box.page_id]):
                f.state = State.REVIEW; f.proofs = []; f.blocker = BESIDE


def beside(f: Figure, P: list[tuple[dict, str]]) -> bool:
    """Is a figure written by hand at this typed one, and a different one?"""
    b = f.box; return any(near((q["x0"], q["y0"], q["x1"], q["y1"]), (b.x0, b.y0, b.x1, b.y1)) and value(clean(t)) != f.value for q, t in P)
