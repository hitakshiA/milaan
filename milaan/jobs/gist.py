"""What the list of bills keeps of each one, so it opens at once and can be searched without solving anything again."""
from __future__ import annotations
from ..store import dumps
from .policy import asks, totals

FRONT = ("measurement_book", "lorry_receipt")      # what a bill is known by on the list: its handwritten pages


def gist(v) -> dict:
    """What the list shows of one bill."""
    gaps = v.gaps(); kept = {g for p in v.solved.papers for g in p.page_ids}
    return {**totals(v.lines, v.checks), "questions": len(v.questions()), "undecided": sum(1 for x in v.lines if x.decision is None and asks(x) and x.result in ("pass", "note", "hold")), "draft": any(g.draft for g in gaps), "open_points": [g.text for g in gaps], "pages": len(kept), "lines": len(v.lines), "cover": [g for p in sorted(v.solved.papers, key=lambda p: p.kind not in FRONT) for g in p.page_ids][:3]}


def words(v) -> str:
    """What the search of the list looks in: the papers with their numbers and names, and what was done."""
    out = [x for p in v.solved.papers for x in (p.title, p.number, p.party, p.date)] + [f"{x.item_no} {x.description}" for x in v.lines]
    return " ".join(dict.fromkeys(" ".join(str(x).lower().split()) for x in out if x))[:20000]


def note_down(c, v) -> None:
    c.execute("update project set summary = %s, words = %s where id = %s", (dumps(gist(v)), words(v), v.project["id"]))
