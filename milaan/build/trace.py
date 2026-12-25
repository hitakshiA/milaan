"""Every figure back to the ink.

After the sums are done, each figure is looked up once more on its page: is there a small look, at one tight place, that says this very figure? Then that place is its box. This keeps two promises. What a person clicks shows the figure and not its neighbour. And a figure that only the reading of the whole page tells of, with no piece of ink that shows it alone, is not accepted, even when a sum calls for it: a model that writes down a table can also write down a figure that would fit.
"""
from __future__ import annotations
import re
from collections import defaultdict
from dataclasses import dataclass
from ..reader.point import SMALL, amounts, close
from ..solve.figures import DEVANAGARI
from ..types import Box, Figure, Paper, State
from .prove import WORDS

UNSEEN = "only the reading of the whole page has it, no look at one place shows it"
TALL = .05                                                    # a figure is never higher than a twentieth of the page: such a box is a guess


@dataclass
class Seen:
    """A figure at one tight place, as one or more small looks have it."""
    v: object
    box: Box
    used: int = 0

    @property
    def cx(self) -> float:
        return (self.box.x0 + self.box.x1) / 2

    @property
    def cy(self) -> float:
        return (self.box.y0 + self.box.y1) / 2


def seen(reads: list[dict]) -> tuple[dict[object, list[Seen]], list[tuple[Box, str]]]:
    """Number -> places that show it; and every small look with its box. A look that holds several figures is shared out over its width."""
    E: dict[object, list[Seen]] = defaultdict(list); near: list[tuple[Box, str]] = []
    small = [r for r in reads if r["kind"] in SMALL and r.get("box") and r.get("finish") != "error" and r["box"]["y1"] - r["box"]["y0"] < .12]
    for r in sorted(small, key=lambda r: (r["box"]["x1"] - r["box"]["x0"]) * (r["box"]["y1"] - r["box"]["y0"])):      # the tightest place first
        t = re.sub(r"\s+", " ", re.sub(r"<[^>]*>", " ", r["text"]).translate(DEVANAGARI)).strip(); b = r["box"]; A = amounts(t); n = max(1, len(t)); at = 0
        if not A or len(t) > 160:
            continue
        near.append((Box(**b), t))
        for s, v in A:
            i = max(0, t.find(s, at)); at = i + len(s); w = b["x1"] - b["x0"]
            x0, x1 = (b["x0"], b["x1"]) if len(A) == 1 and len(t) < len(s) + 8 else (b["x0"] + w * max(0, i - .6) / n, b["x0"] + w * min(n, at + .6) / n); cx, cy = (x0 + x1) / 2, (b["y0"] + b["y1"]) / 2
            if not any(q.box.x0 - .012 <= cx <= q.box.x1 + .012 and q.box.y0 - .004 <= cy <= q.box.y1 + .004 for q in E[v]):
                E[v].append(Seen(v, Box(page_id=b["page_id"], x0=round(x0, 5), y0=b["y0"], x1=round(x1, 5), y1=b["y1"])))
    return E, near


def _on(a: Box, b: Box) -> float:
    """Share of the smaller box that lies in the other."""
    w = min(a.x1, b.x1) - max(a.x0, b.x0); h = min(a.y1, b.y1) - max(a.y0, b.y0); return 0. if w <= 0 or h <= 0 else w * h / max(1e-9, min((a.x1 - a.x0) * (a.y1 - a.y0), (b.x1 - b.x0) * (b.y1 - b.y0)))


def trace(papers: list[Paper], reads: dict[str, list[dict]]) -> None:
    P: dict[str, list[tuple[Figure, object]]] = defaultdict(list); done: set[int] = set()
    for p in papers:
        for r, L in [(None, p.fields.values()), *((r, r.figures.values()) for r in p.rows)]:
            for f in L:
                page = f.box.page_id if f.box else r.page_id if r is not None else ""
                if id(f) not in done and f.field not in WORDS and f.field != "item_no" and f.value is not None and f.read_by == "patram" and page in reads:
                    done.add(id(f)); P[page].append((f, r))
    for page, L in P.items():
        E, near = seen(reads[page]); by: dict[object, list[tuple[Figure, object]]] = defaultdict(list)
        for f, r in L:
            by[f.value].append((f, r))
        for v, F in by.items():
            S = E.get(v, []); rest = []
            for f, r in F:                                    # its box shows it
                b = f.box; C = [s for s in S if b is not None and b.y1 - b.y0 < TALL and (_on(s.box, b) > .45 or b.x0 - .01 <= s.cx <= b.x1 + .01 and b.y0 - .003 <= s.cy <= b.y1 + .003)]
                if C:
                    s = min(C, key=lambda s: (s.used, abs(s.cx - (b.x0 + b.x1) / 2) + 3 * abs(s.cy - (b.y0 + b.y1) / 2))); s.used += 1; f.box = s.box
                else:
                    rest.append((f, r))
            free = sorted((s for s in S if not s.used), key=lambda s: (s.cy, s.cx)); far = lambda f, s: 9. if f.box is None else max(0., abs(s.cx - (f.box.x0 + f.box.x1) / 2) - (f.box.x1 - f.box.x0) / 2) + 3 * max(0., abs(s.cy - (f.box.y0 + f.box.y1) / 2) - (f.box.y1 - f.box.y0) / 2)
            rare = len(re.sub(r"\D", "", str(v)).strip("0")) > 2
            if rest and len(rest) == len(free) and rare:      # as many places as figures: in the order in which they stand
                rest.sort(key=lambda x: (x[0].box.y0, x[0].box.x0) if x[0].box else (0., 0.))
                for (f, _), s in zip(list(rest), free):
                    f.box = s.box; s.used += 1
                continue
            for f, r in sorted(rest, key=lambda x: min((far(x[0], s) for s in free), default=9.)):
                C = [s for s in free if not s.used and far(f, s) < (.5 if rare else .06)]
                if C:
                    s = min(C, key=lambda s: far(f, s)); s.used += 1; f.box = s.box; continue
                b = f.box
                if b is not None and b.y1 - b.y0 < TALL and any(_on(q, b) > .5 and any(close(str(v), a) for a, _ in amounts(t)) for q, t in near):
                    continue                                  # the place is known, and the looks at it differ a little from what the sums call for
                _unseen(f, r)


def _unseen(f: Figure, r) -> None:
    """No place shows it. What is left to show a person is the row it belongs to."""
    if f.state == State.ACCEPT:
        f.state = State.REVIEW; f.proofs = []; f.blocker = UNSEEN
    if r is not None:
        B = [g.box for g in r.figures.values() if g is not f and g.box is not None and g.box.page_id == r.page_id and g.box.y1 - g.box.y0 < TALL]
        if B:
            f.box = Box(page_id=r.page_id, x0=min(b.x0 for b in B), y0=min(b.y0 for b in B), x1=max(b.x1 for b in B), y1=max(b.y1 for b in B))
