"""Typed figures no sum covers.

Handwriting is only ever accepted on a proof: a sum, a second paper or a person. A typed figure is another matter. The quantity an agreement allows stands there once, in no sum, and asking a person for forty of them would help nobody.
So a second, weaker rule: the figure is typed (Patram is asked, reader/page.py: typed), at least three separate looks read it, all of them the same, and the closest one is certain enough. How often this rule is wrong is measured, on public receipts and on typed figures that are also proven (docs/RESULTS.md), and the screen says which figures rest on it.
Equal looks speak for the digits and say nothing about the column. On a paper whose kind Milaan knows, the form tells what each column is. On any other paper the heading is only what was read off that page, so its figures stay open. In a random sample of accepted figures (results/city/lot.py) 6 of 24 such table figures stood under another heading."""
from __future__ import annotations
from collections import defaultdict
from ..reader.point import SMALL, amounts
from ..solve.figures import clean, value
from ..types import Figure, Paper, PaperKind, Proof, ProofKind, State
from .prove import WORDS
from .trace import TWICE, _on, twice

TYPED = -1.5                                                  # log odds of "written by hand". 280 figures looked at: every typed one below .5, every handwritten one above
BAR = .995                                                    # how certain the closest look has to be
LEAST = 3
UNKNOWN = "Milaan does not know this kind of paper, so nothing confirms what its columns mean"


def looks_at(f: Figure, reads: list[dict]) -> tuple[list, float]:
    """What every separate look at the place of this figure read, and the certainty of the surest look that saw it alone. A look that saw several figures counts for the one that is there."""
    out, sure = [], 0.
    for r in reads:
        if r["kind"] not in SMALL or not r.get("box") or r["finish"] == "error" or r["box"]["y1"] - r["box"]["y0"] > .05:
            continue
        b = r["box"]; w = min(b["x1"], f.box.x1) - max(b["x0"], f.box.x0); h = min(b["y1"], f.box.y1) - max(b["y0"], f.box.y0); own = (f.box.x1 - f.box.x0) * (f.box.y1 - f.box.y0)
        if w <= 0 or h <= 0 or w * h < .6 * own:
            continue
        V = [v for _, v in amounts(r["text"])]
        if len(V) > 1:
            out.append(f.value if f.value in V else V[0])
        elif V or clean(r["text"]) or "?" in r["text"]:
            out.append(V[0] if V else None)
            if V and V[0] == f.value:
                sure = max(sure, r["candidates"][0]["p"] if r.get("candidates") else r.get("sure") or 0.)
    return out, sure


def alike(papers: list[Paper], reads: dict[str, list[dict]], bar: float = BAR) -> None:
    T: dict[str, list[dict]] = {i: [r for r in R if r["kind"] == "typed"] for i, R in reads.items()}; told: dict[str, set] = {}
    for p in papers:
        for f, r in [*((f, None) for f in p.fields.values()), *((f, r) for r in p.rows for f in r.figures.values())]:
            if f.state == State.ACCEPT or f.value is None or f.box is None or f.field in WORDS or f.field == "item_no" or f.read_by != "patram" or not T.get(f.box.page_id):
                continue
            if r is not None and twice(f, r):
                f.blocker = TWICE; continue
            if p.kind == PaperKind.OTHER:
                f.blocker = f.blocker or UNKNOWN; continue
            if (n := rule(f, reads[f.box.page_id], T[f.box.page_id], told, bar)):
                f.state = State.ACCEPT; f.blocker = None; f.proofs = [Proof(kind=ProofKind.ALIKE, text=f"typed, and {n} separate looks all read {f.text}")]


def rule(f: Figure, reads: list[dict], T: list[dict], told: dict[str, set], bar: float) -> int:
    """Number of looks that agree, or 0 when the figure may not be taken this way."""
    from ..types import Box
    t = [r["lean"] for r in T if _on(Box(**r["box"]), f.box) > .5]
    if not t or max(t) > TYPED:
        return 0
    page = f.box.page_id
    if page not in told:
        told[page] = {v for r in reads if r["kind"] in ("page", "strip", "half") for _, v in amounts(r["text"])}
    L, sure = looks_at(f, reads); n = len(L) + (f.value in told[page]); return n if n >= LEAST and all(v == f.value for v in L) and f.value in told[page] and sure >= bar else 0
