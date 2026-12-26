"""The reading plan for one page.

The place of everything is a piece of ink found by our own cutting; Patram says what is written there, and points where the cutting missed something.
  1. the whole page once: words, headings, the shape of the tables. This is also the text that search uses
  2. every line outside the tables, and the headings of every column
  3. every box that has ink in it: figures alone in their box, so nothing around them can be guessed from; words as text
  4. the same rows again in strips of five, with everything around them: a second look that sees what a single box can't
  5. figures only the first reading told of: Patram points at each, and the writing it points at is read alone (point.py)
  6. in priced lists: is this figure typed or written by hand?
  7. more looks at every total and every figure carried over, and at every box where 3 and 4 differ
  8. on letters, orders, reports and receipts: the labelled details asked for as a form, each one then looked for on the paper (facts.py)
The result is a flat list of what was seen, with places. Nothing is decided here.
"""
from __future__ import annotations
import logging, re, time
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
import cv2
import numpy as np
from .finder import FIGURES, Finder, Mark
from .ink import Grid, Piece, grid, lines, mask, pieces, struck, through
from .mend import ENOUGH, LEAST, SURE, agree, told, versions
from .look import CELL, LATIN, LINE, PAGE, RATE, Job, Look, Patram, other_script
from .roles import NUMBERS
from .sheet import form_roles, headings
from .table import rulings, tables

log = logging.getLogger(__name__)

ROW = 66                                                      # height of one row in a strip, in dots: the size Patram was tuned at
BOX = 216                                                     # height of a single box
SUMMED = re.compile(r"total|qty|quantity|deduct|\bpage\b|\bltd\b", re.I)      # a line that names a sum or another page is no rate


def _cut(im: np.ndarray, x0: float, y0: float, x1: float, y1: float) -> np.ndarray:
    h, w = im.shape[:2]; return im[int(max(0, y0)):int(min(h, np.ceil(y1))), int(max(0, x0)):int(min(w, np.ceil(x1)))]


def _size(a: np.ndarray, height: float, most: int = 1900, edge: int = 30) -> np.ndarray:
    if not a.size:                                            # a place off the edge of the page: nothing is there
        a = np.full((8, 8, 3), 255, np.uint8)
    k = min(height / a.shape[0], most / a.shape[1]); a = cv2.resize(a, None, fx=max(k, 1.01 / a.shape[1]), fy=max(k, 1.01 / a.shape[0]), interpolation=cv2.INTER_CUBIC if k > 1 else cv2.INTER_AREA); return cv2.copyMakeBorder(a, edge, edge, edge, edge, cv2.BORDER_CONSTANT, value=(255, 255, 255))


def box_picture(im: np.ndarray, g: Grid, r: int, c: int, p: Piece | None, wide: float = 1.12) -> np.ndarray:
    """One box of a table as Patram was taught to see it: as high as the row, centred on the writing, a little wider than the column."""
    a, b = g.rows[r]; gap = min(b - a, float(np.median([v - u for u, v in g.rows[g.head:]] or [b - a])) * 1.6); cy = p.cy if p else (a + b) / 2; hh = max(gap * wide, (p.h * 1.25 if p else 0)); x0, x1 = g.x[c] - 8, g.x[c + 1] + 8
    if p:
        x0, x1 = min(x0, p.x0 - 8), max(x1, p.x1 + 8)
    return _size(_cut(im, x0, cy - hh / 2, x1, cy + hh / 2), BOX)


def _chunks(P: list[Piece]) -> list[list[Piece]]:
    """Writing on one line, split where the gap is wide: a label and its value, or two fields side by side."""
    out: list[list[Piece]] = []
    for l in lines(P):
        z = float(np.median([p.h for p in l])); cur = [l[0]]
        for p in l[1:]:
            if p.x0 - max(q.x1 for q in cur) > 2.2 * z:
                out.append(cur); cur = [p]
            else:
                cur.append(p)
        out.append(cur)
    return out


def usual(size: list[float], weight: list[float]) -> float:
    """The usual height of the writing. Every piece counts by its width: on a dirty page there are more specks than letters, and a plain middle value would be the height of a speck."""
    if not size:
        return 0.
    o = np.argsort(size); w = np.cumsum(np.asarray(weight, float)[o]); return float(np.asarray(size, float)[o][np.searchsorted(w, w[-1] / 2)])


class Reading:
    """One page being read. `reads` collects everything seen; boxes are fractions of the page picture."""

    def __init__(self, page_id: str, im: np.ndarray, patram: Patram, finder: Finder | None = None):
        self.id = page_id; self.im = im; self.h, self.w = im.shape[:2]; self.patram = patram; self.finder = finder; self.reads: list[dict] = []; self.grids: list[Grid] = []; self.marks: list[Mark] = []; self.roles: list[list[str | None]] = []; self.heads: list[list[str]] = []; self._runs: tuple | None = None

    def box(self, b) -> dict:
        x0, y0, x1, y1 = b; f = lambda v, m: round(float(min(max(v / m, 0), 1)), 5); return {"page_id": self.id, "x0": f(x0, self.w), "y0": f(y0, self.h), "x1": f(x1, self.w), "y1": f(y1, self.h)}

    def put(self, kind: str, l: Look, b, **more) -> dict:
        r = {"by": "patram", "kind": kind, "box": self.box(b), "text": l.text, "candidates": [{"text": t, "p": p} for t, p in l.alts], "sure": round(l.sure, 4), "finish": l.finish, "seconds": l.seconds, "tokens": l.tokens} | ({"first": l.first} if l.first else {}) | more; self.reads.append(r); return r

    def latin(self) -> bool:
        """Is this hand's script for figures 0 to 9?"""
        D = [c for r in self.reads if r["kind"] == "page" for c in r["text"] if c.isdecimal()]; return len(D) >= 10 and sum(not c.isascii() for c in D) <= .02 * len(D)

    def look(self, J: list[Job]) -> list[Look]:
        """A hand writes its figures in one script, and the reading of the whole page shows which. A box alone sometimes comes back in the other one: 0.30 as ७.३०. Then it is asked again, for 0 to 9 only."""
        L = self.patram.many(J)
        if not self.latin():
            return L
        at = [i for i, (j, l) in enumerate(zip(J, L)) if j.prompt == CELL and other_script(l.text) or j.tag.get("line") and (other_script(l.text) or l.text.startswith("<img"))]
        for i, l in zip(at, self.patram.many([replace(J[i], only=LINE if J[i].tag.get("line") else LATIN) for i in at]) if at else []):
            if l.finish != "error":
                l.tokens += L[i].tokens; l.first = L[i].text; L[i] = l
        return L

    # 1. where things are -------------------------------------------------------
    def cut(self, im: np.ndarray) -> None:
        """Lines, boxes, marks and loose writing on this version of the picture."""
        self.im = im; self.h, self.w = im.shape[:2]; self.marks = self.finder(im) if self.finder else []; ln = rulings(im); T = through(im, tables(im, ln)); m = self.ink = mask(im, *ln, T); not_text = [k.at for k in self.marks if k.kind in ("tick", "stamp", "signature") and k.p > .4]; drawn = [k.at for k in self.marks if k.kind in ("stamp", "signature") and k.p > .5]; figs = [k.at for k in self.marks if k.kind in FIGURES and k.p > .35]
        self.grids = [grid(t, m, [f for f in figs if t.x[0] <= f.cx <= t.x[-1] and t.y[0] <= f.cy <= t.y[-1]], [k for k in not_text if k.h < .2 * (t.y[-1] - t.y[0])], im) for t in T]; q = m.copy()
        self.marks += [Mark("struck_out", .9, p) for g in self.grids for p in struck(im, g)]
        for g in self.grids:
            a, b, c, d = (int(v) for v in g.box); q[max(0, b - 3):d + 4, max(0, a - 3):c + 4] = 0
        for d in drawn:
            q[int(d.y0):int(d.y1) + 1, int(d.x0):int(d.x1) + 1] = 0
        P = pieces(q, 1.1); z = usual([p.h for p in P], [p.w for p in P]); P = [p for p in P if p.h > .45 * z or p.w > 1.5 * z and p.h > .15 * z]; self.free = [c for c in _chunks([p for p in P if p.h < 3.4 * z]) if sum(p.w for p in c) > .6 * z and max(p.h for p in c) > .3 * z]

    def layout(self, page: Callable[[], str | None] | None = None) -> None:
        """`page` gives what Patram read on the whole page. When our boxes do not fit it, repaired versions of the picture are tried and the one that fits best stays."""
        self.cut(self.im); text = page() if page else None; want = told(text) if text else (0, 0); fit = agree(self.grids, want) if want[0] >= LEAST else 1.; done = None
        if fit < ENOUGH:
            keep = lambda: (self.im, self.h, self.w, self.marks, self.ink, self.grids, self.free); best = keep()
            for name, lines_on, read_from in versions(self.im):
                self.cut(lines_on); new = agree(self.grids, want)
                if new > fit + .05 and new >= SURE:
                    if lines_on.shape == read_from.shape:
                        self.im = read_from
                    fit, best, done = new, keep(), name
                if fit > .85:
                    break
            self.im, self.h, self.w, self.marks, self.ink, self.grids, self.free = best
        self.reads.append({"by": "lines", "kind": "layout", **({"mended": done} if done else {}), **({"fit": round(fit, 3)} if want[0] >= LEAST else {}), "size": [self.w, self.h], "grids": [{"x": [round(x / self.w, 5) for x in g.x], "rows": [[round(a / self.h, 5), round(b / self.h, 5)] for a, b in g.rows], "head": g.head, "guides": g.guides, **({"form": True, "cross": g.cross, "at": [[[round(p.x0 / self.w, 5), round(p.y0 / self.h, 5), round(p.x1 / self.w, 5), round(p.y1 / self.h, 5)] if p else None for p in l] for l in g.cells]} if g.form else {}), "ink": [[bool(c) for c in l] for l in g.cells]} for g in self.grids], "marks": [{"kind": k.kind, "p": k.p, "box": self.box(k.at.box)} for k in self.marks if k.kind not in ("row", "table")]})

    # 2. page, free lines, headings ----------------------------------------------
    def whole(self) -> Look:
        """The whole page at once. A reading that went round in circles was stopped and may lack half the page, so the page is asked for once more, a little smaller. The second reading counts only when it comes to its end by itself."""
        def at(long: int) -> Look: k = min(1., long / max(self.h, self.w)); return self.patram.many([Job(cv2.resize(self.im, None, fx=k, fy=k, interpolation=cv2.INTER_AREA), PAGE, 5000, False)])[0]
        l = at(1900); return again if l.finish == "loop" and (again := at(1600)).finish == "stop" else l

    def first(self) -> None:
        im = self.im; J, put = [], []
        for i, c in enumerate(self.free):
            b = (min(p.x0 for p in c), min(p.y0 for p in c), max(p.x1 for p in c), max(p.y1 for p in c)); z = b[3] - b[1]; J.append(Job(_size(_cut(im, b[0] - .5 * z, b[1] - .35 * z, b[2] + .5 * z, b[3] + .35 * z), min(110, max(56, 1.6 * z)), 1700, 16), PAGE, 160)); put.append(("line", b, {"line": i}))
        for t, g in enumerate(self.grids):
            for r in range(g.head):
                for c, p in enumerate(g.cells[r]):
                    if p:
                        J.append(Job(_size(_cut(im, g.x[c] + 2, g.rows[r][0] + 2, g.x[c + 1] - 2, g.rows[r][1] - 2), min(150, max(70, 1.3 * (g.rows[r][1] - g.rows[r][0]))), 1500, 16), PAGE, 60)); put.append(("head", (g.x[c], g.rows[r][0], g.x[c + 1], g.rows[r][1]), {"table": t, "row": r, "col": c}))
        for t, g in enumerate(self.grids):
            if g.form:                                        # the same rows a second time in two halves, each under the printed headings: larger, and with other neighbours
                for part, (a, b, q) in enumerate(self.halves(g)):
                    k = min(1., 2300 / q.shape[1], (3.0e6 / (q.shape[0] * q.shape[1])) ** .5); J.append(Job(cv2.resize(q, None, fx=k, fy=k, interpolation=cv2.INTER_AREA), PAGE, 3000, False)); put.append(("half", (g.x[0], a, g.x[-1], b), {"table": t, "part": part}))
        for (kind, b, more), l in zip(put, self.look(J)):
            self.put(kind, l, b, **more)
        for t, g in enumerate(self.grids):
            H, R = headings(self.reads, t, len(g.x) - 1); self.heads.append(H); self.roles.append(form_roles(R) if g.form else R)

    def halves(self, g: Grid) -> list[tuple[float, float, np.ndarray]]:
        """The body of a form cut in two where the least is written, and the printed heading put above each part."""
        x0, x1 = max(0, int(g.x[0]) - 12), min(self.w, int(g.x[-1]) + 12); a, b, d = int(g.rows[0][0]), int(g.rows[0][1]), int(g.box[3]); s = self.ink[b:d, x0:x1].sum(1).astype(float); n = max(5, int(.012 * self.h)); s = np.convolve(s, np.ones(n) / n, "same"); u, v = int(.36 * len(s)), int(.64 * len(s))
        if v - u < 10:
            return []
        c = b + u + int(np.argmin(s[u:v])); head = self.im[max(0, a - 6):b + 4, x0:x1]; return [(a, c, self.im[max(0, a - 6):c, x0:x1]), (c, d, np.vstack([head, self.im[c:min(self.h, d + 20), x0:x1]]))]

    # 3 and 4. boxes and strips ----------------------------------------------------
    def figure_box(self, t: int, r: int, c: int) -> bool:
        """Is this box read digit by digit? By the column's heading, or because the finder saw a figure there."""
        g = self.grids[t]; a, b = g.rows[r]; role = self.roles[t][c]
        if role in NUMBERS:
            return True
        return role is None and any(k.kind in FIGURES and k.p > .5 and a <= k.at.cy <= b and g.x[c] <= k.at.cx <= g.x[c + 1] for k in self.marks)

    def second(self) -> None:
        im = self.im; J, put = [], []
        for t, g in enumerate(self.grids):
            gap = float(np.median([b - a for a, b in g.rows[g.head:]] or [1])); used = [r for r in range(g.head, len(g.rows)) if any(g.cells[r])]
            if g.form:                                        # figures alone; the sentences between them come from the reading of the whole page
                for r in used:
                    for c, p in enumerate(g.cells[r]):
                        if p and g.cross[r] < 3 and (self.roles[t][c] in NUMBERS or self.roles[t][c] == "reference" and p.w > 1.6 * p.h):
                            J.append(Job(box_picture(im, g, r, c, p), CELL, 24)); put.append(("cell", p.box, {"table": t, "row": r, "col": c, "view": "box"}))
                continue
            for r in used:
                for c, p in enumerate(g.cells[r]):
                    if p is None:
                        continue
                    if self.figure_box(t, r, c):
                        J.append(Job(box_picture(im, g, r, c, p), CELL, 24)); put.append(("cell", p.box, {"table": t, "row": r, "col": c, "view": "box"}))
                    else:
                        a, b = g.rows[r]; z = .12 * gap; q = _cut(im, max(g.x[c] + 2, p.x0 - 14), max(a, p.y0 - z), min(g.x[c + 1] + 6, p.x1 + 14), min(b, p.y1 + z)); J.append(Job(_size(q, min(150, max(64, 1.5 * q.shape[0])), 1700, 16), PAGE, 120)); put.append(("cell", p.box, {"table": t, "row": r, "col": c, "view": "words"}))
            cut = []                                          # strips of five rows, only where something is written
            for r in used:
                if cut and len(cut[-1]) < 5 and g.rows[r][0] - g.rows[cut[-1][-1]][1] < .8 * gap:
                    cut[-1].append(r)
                else:
                    cut.append([r])
            for R in cut:
                y0, y1 = g.rows[R[0]][0], g.rows[R[-1]][1]; pad = .12 * gap if g.guides else 3; q = _cut(im, g.x[0] - 10, y0 - pad, g.x[-1] + 10, y1 + pad); tall = max(ROW * len(R), .55 * q.shape[0]); J.append(Job(_size(q, tall, 1750, 0), PAGE, 1500, False)); put.append(("strip", (g.x[0], y0, g.x[-1], y1), {"table": t, "rows": R}))
        for (kind, b, more), l in zip(put, self.look(J)):
            self.put(kind, l, b, **more)

    # 5. closer looks --------------------------------------------------------------
    def third(self, cells: list[tuple[int, int, int]]) -> None:
        """Three more looks at each of these boxes: closer, wider, and with more contrast."""
        J, put = [], []
        for t, r, c in cells:
            g = self.grids[t]; p = g.cells[r][c]
            if p is None:                                     # only the strip saw something here: look at the whole box
                a, b = g.rows[r]
                for view, k in (("box", 1.12), ("wide", 1.35)):
                    J.append(Job(box_picture(self.im, g, r, c, None, k), CELL, 24)); put.append(("cell", (g.x[c], a, g.x[c + 1], b), {"table": t, "row": r, "col": c, "view": view}))
                continue
            z = max(p.h, 12); near = _cut(self.im, p.x0 - .6 * z, p.y0 - .45 * z, p.x1 + .6 * z, p.y1 + .45 * z); wide = box_picture(self.im, g, r, c, p, 1.35); sharp = cv2.convertScaleAbs(box_picture(self.im, g, r, c, p), alpha=1.3, beta=-30)
            for view, a in (("near", _size(near, BOX)), ("wide", wide), ("sharp", sharp)):
                J.append(Job(a, CELL, 24)); put.append(("cell", p.box, {"table": t, "row": r, "col": c, "view": view}))
        for (kind, b, more), l in zip(put, self.look(J)):
            self.put(kind, l, b, **more)

    def across(self) -> None:
        """Forms: a line that runs over several columns ("@ Rs 583.00/sqm", "Total qty") is no figure in a box, and the look at the whole page often leaves it out. Every such line gets a look of its own, straightened, over the size columns."""
        J, put = [], []; S = ("number", "length", "breadth", "depth")
        for t, g in enumerate(self.grids):
            C = [c for c, k in enumerate(self.roles[t]) if k in S]
            if not g.form or len(C) < 3:
                continue
            for r in range(g.head, len(g.rows)):
                P = [g.cells[r][c] for c in C if g.cells[r][c] is not None]; wide = sum(p.w for p in P) / max(1., g.x[C[-1] + 1] - g.x[C[0]])
                if len(P) < 2 or wide < .22:
                    continue
                a = float(np.clip(np.polyfit([p.cx for p in P], [p.cy for p in P], 1)[0], -.09, .09)) if P[-1].cx - P[0].cx > 2 * P[0].h else 0.; h = float(np.median([p.h for p in P])); x0, x1 = min(p.x0 for p in P) - .6 * h, max(p.x1 for p in P) + 1.2 * h; m = (x0 + x1) / 2; cy = float(np.median([p.cy - a * (p.cx - m) for p in P]))
                q = _cut(self.im, x0, cy - 2.4 * h, x1, cy + 2.4 * h); y = cy - max(0, int(cy - 2.4 * h)); M = np.float32([[1, 0, 0], [-a, 1, a * (m - max(0, x0))]]); q = cv2.warpAffine(q, M, (q.shape[1], q.shape[0]), borderValue=(255, 255, 255)); q = q[int(max(0, y - .85 * h)):int(y + .85 * h)]
                if q.size and min(q.shape[:2]) > 8:
                    J.append(Job(_size(q, 110, 1700, 16), PAGE, 60, tag={"line": True})); put.append(("across", (x0, cy - .7 * h, x1, cy + .7 * h), {"table": t, "row": r}))
        L = self.look(J); again = []
        for j, (kind, b, more), l in zip(J, put, L):
            self.put(kind, l, b, **more); t = re.sub(r"<[^>]*>", " ", l.text); F = re.findall(r"\d+(?:\.\d+)?", t); alone = {r["text"] for r in self.reads if r["kind"] == "cell" and r["table"] == more["table"] and r["row"] == more["row"]}
            if l.finish != "error" and 0 < len(F) < 5 and not (len(F) > 1 and set(F) <= alone) and not SUMMED.search(t) and self.latin():      # sizes that were read alone in their boxes are no rate
                again.append((j, b, more))
        K = [Job(im, PAGE, 24, only=RATE) for j, _, _ in again for im in (j.im, _size(j.im, 170, 1700, 0))]      # the same line once more, now as a rate and nothing else; led.py decides whether it is one
        for n, l in enumerate(self.look(K)):
            self.put("rate", l, again[n // 2][1], **again[n // 2][2], view=("line", "large")[n % 2])

    def closer(self) -> None:
        """Forms: more looks at every figure the readings of the page and of the box do not agree on, and at every rate, total and amount."""
        from .led import FIGS, lead
        from .point import close
        from ..solve.figures import clean, value
        J, put = [], []; P, z0 = self.runs()
        tall = lambda x0, y0, x1, y1: x1 - x0 > 4 and y1 - y0 > 4
        for t, g in enumerate(self.grids):
            if not g.form or "quantity" not in self.roles[t]:
                continue
            rows = lead(self.reads, t, self.roles[t], self.id); mine = [c.at for r in rows for c in r.cells.values() if c.at and c.from_]
            for r in rows:
                for k, c in r.cells.items():
                    T = [clean(l["text"]) for l in c.looks]; T = [x for x in T if x]
                    if k == "rate" and c.at:
                        x0, y0, x1, y1 = (c.at[n] * m for n, m in (("x0", self.w), ("y0", self.h), ("x1", self.w), ("y1", self.h))); h = y1 - y0
                        if not tall(x0, y0, x1, y1):
                            continue
                        for view, e in (("near", .1), ("wide", .5)):
                            J.append(Job(_size(_cut(self.im, x0 - h, y0 - e * h, x1 + h, y1 + e * h), 120, 1700, 16), PAGE, 80)); put.append(("led", (x0, y0, x1, y1), {"table": t, "role": k, "view": view}))
                    elif k in FIGS and c.from_ and (k in ("quantity", "reference") or len(T) < 2 or len(set(T)) > 1):
                        R, C = c.from_; p = g.cells[R][C]; z = max(p.h, 12)
                        for view, a in (("near", _size(_cut(self.im, p.x0 - .6 * z, p.y0 - .45 * z, p.x1 + .6 * z, p.y1 + .45 * z), BOX)), ("wide", box_picture(self.im, g, R, C, p, 1.35))):
                            J.append(Job(a, CELL, 24)); put.append(("cell", p.box, {"table": t, "row": R, "col": C, "view": view}))
                    elif k in FIGS and k != "reference" and c.at and not c.from_ and T and value(T[0]) is not None and not any(l["view"] not in ("page", "half") for l in c.looks):      # told by the reading of the page alone: the writing in this row and column that no other figure claims
                        a, b = c.at, max(dict.fromkeys(T), key=T.count); x, y = (a["x0"] + a["x1"]) / 2 * self.w, (a["y0"] + a["y1"]) / 2 * self.h
                        for q in self.around(P, x, y, len(b)):
                            cx, cy = (q[0] + q[2]) / 2 / self.w, (q[1] + q[3]) / 2 / self.h
                            if a["x0"] - .01 < cx < a["x1"] + .01 and abs(cy * self.h - y) < 1.2 * z0 and not any(m["x0"] < cx < m["x1"] and m["y0"] < cy < m["y1"] for m in mine):
                                h = max(q[3] - q[1], 12.)
                                for view, e in (("near", .2), ("wide", .5)):
                                    J.append(Job(_size(_cut(self.im, q[0] - 1.3 * e * h, q[1] - e * h, q[2] + 1.3 * e * h, q[3] + e * h), BOX), CELL, 24)); put.append(("led", q, {"table": t, "role": k, "view": view, "said": b}))
                                break
        for (kind, b, more), l in zip(put, self.look(J)):
            said = more.pop("said", None); self.put(kind if said is None or value(clean(l.text)) == value(said) or close(said, clean(l.text)) else "astray", l, b, **more)      # other writing than the page told of: the place was guessed wrong

    def printed(self, again: bool = False) -> None:
        """Printed lists our cutting could not rule: every figure that has been seen only in the reading of the whole page is cut out and read alone.
        The figures found in the first round say better where rows and columns stand, so a second round looks for those that were not at the place first worked out."""
        from ..solve.figures import value
        from .point import close, cut_off
        from .printed import all_lists, covered, figure, figured
        from .sheet import sheets
        J, put = [], []; S = [s for s in sheets(self.reads, self.roles) if s.head or s.led is not None]
        if not again and not any(s.led is not None for s in S):
            self.columns()
        for l in all_lists(self.reads) if not any(s.led is not None for s in S) else []:
            F = figured(l)
            if len(F) < 2 or sum(bool(figure(r[c])) for r in l.rows for c in F) < 3 or covered(l, S):
                continue
            P, _ = self.runs()
            for (i, c), b in l.at.items():
                if again and (i, c) in l.looks:
                    continue
                said = figure(l.rows[i][c]); x0, y0, x1, y1 = b["x0"] * self.w, b["y0"] * self.h, b["x1"] * self.w, b["y1"] * self.h; have = [k for k in l.looks.get((i, c), []) if k["candidates"]]; T = {said, *(figure(k["text"]) for k in l.looks.get((i, c), []))}; guess = (i, c) not in l.looks
                if guess and (near := self.around(P, (x0 + x1) / 2, (y0 + y1) / 2, len(said))):      # the place was worked out from the row and the column: go to the ink that is there
                    u, w = near[0], x1 - x0; x0, x1 = (max(u[0], x0 - .15 * w), min(u[2], x1 + .15 * w)) if u[2] - u[0] > 1.6 * w else (u[0], u[2]); y0, y1 = u[1], u[3]      # two figures that hang together are one piece of ink: then the width of the column decides
                z = max(y1 - y0, 12)
                for view, e, edge in (("box", .5, 30), ("near", .6, 200))[: 2 if not have or len(T) > 1 else 0]:      # white all around: of small blurred print Patram reads a third fewer figures wrong that way (FINDINGS.md)
                    J.append(Job(_size(_cut(self.im, x0 - 1.4 * e * z, y0 - e * z, x1 + 1.4 * e * z, y1 + e * z), BOX, edge=edge), CELL, 24)); put.append(("print", (x0, y0, x1, y1), {"tab": l.first, "row": i, "col": c, "view": view, "said": said, "guess": guess}))
        part: dict[tuple, tuple] = {}; L = self.look(J)
        for (kind, b, more), l in zip(put, L):
            if cut_off(more["said"], figure(l.text)):
                part.setdefault((more["tab"], more["row"], more["col"]), (b, more))
        K = []
        for b, more in part.values():                        # only a part of the figure was in the box: twice as wide
            z = max(b[3] - b[1], 12); w = max(b[2] - b[0], .6 * z * len(more["said"])); K.append(Job(_size(_cut(self.im, (b[0] + b[2]) / 2 - .95 * w, b[1] - .4 * z, (b[0] + b[2]) / 2 + .95 * w, b[3] + .4 * z), BOX), CELL, 24))
        wider = {k: l for k, l in zip(part, self.look(K))}; more_said = {k: more["said"] for k, (_, more) in part.items()}
        for (kind, b, more), l in zip(put, L):
            k = (more["tab"], more["row"], more["col"]); said, guess = more.pop("said"), more.pop("guess"); t = figure(l.text)
            if k in wider and value(figure(wider[k].text)) == value(said) and cut_off(said, t):
                kind = "cut"
            elif guess and value(t) != value(said) and not close(said, t):      # something else stands there: the place was guessed wrong, and that says nothing about the figure
                kind = "astray"
            self.put(kind, l, b, **more)
        for (k, (b, more)), l in zip(part.items(), wider.values()):
            if value(figure(l.text)) == value(figure(more_said[k])):
                self.put("print", l, b, tab=k[0], row=k[1], col=k[2], view="wide")

    def columns(self) -> None:
        """Where the columns of a written-out table stand, from the ink itself (columns.py)."""
        from .columns import columns, numbers
        from .printed import all_lists, figure, figured, pool
        P, z = self.runs(); seen = [(t.v, t.x, t.y) for t in pool(self.reads)]
        for l in all_lists(self.reads):
            F = figured(l); lines, sign = l.known
            if lines:
                at, tilt = columns([numbers(r, F, l.roles.index("item_no") if "item_no" in l.roles else None, figure) for r in l.rows], len(l.roles), seen, lines, P, z, sign * self.w, (self.w, self.h))
                if at:
                    self.reads.append({"by": "lines", "kind": "columns", "tab": l.first, "tilt": tilt, "x": {str(c): x for c, x in at.items() if c in F}, "words": {str(c): x for c, x in at.items() if c not in F}})

    def units(self) -> None:
        """No sum proves a word, and a payment can hang on "Cum" or "Sqm". Units of a written-out list that no look at the line alone has shown yet are cut out and read."""
        from ..links import norm_unit
        from .printed import all_lists
        from .units import KNOWN, by_line, shown
        T = {r["tab"]: r for r in self.reads if r["kind"] == "columns"}; S = shown(self.reads); J, put = [], []
        for l in all_lists(self.reads):
            c = l.roles.index("unit") - l.moved if "unit" in l.roles else None
            if c is None:
                continue
            B = {i: [((b["x0"] + b["x1"]) / 2, (b["y0"] + b["y1"]) / 2, b["y1"] - b["y0"]) for (j, _), b in l.at.items() if j == i] for i, row in enumerate(l.rows) if norm_unit(row[c + l.moved]) in KNOWN}; B = {i: P for i, P in B.items() if P}
            told = by_line({i: [p[:2] for p in P] for i, P in B.items()}, S); X = [x for u, x, y in S if any(abs(y - p[1]) < .03 for P in B.values() for p in P)]
            x = T.get(l.first, {}).get("words", {}).get(str(c)) or (float(np.median(X)) if len(X) > 2 else None)
            if x is None:
                continue
            for i, P in B.items():
                if i in told:
                    continue
                bx, by, h = min(P, key=lambda b: abs(b[0] - x)); y = by + T.get(l.first, {}).get("tilt", 0.) * (x - bx); z = max(12., h * self.h)
                near = [p for p in self.runs()[0] if p.h < 2 * z and abs(p.cy - y * self.h) < .9 * z and abs(p.cx - x * self.w) < 2.5 * z]
                if near:
                    b = (min(p.x0 for p in near), min(p.y0 for p in near), max(p.x1 for p in near), max(p.y1 for p in near)); J.append(Job(_size(_cut(self.im, b[0] - .6 * z, b[1] - .5 * z, b[2] + .6 * z, b[3] + .5 * z), 110, edge=90), PAGE, 16)); put.append((b, {"tab": l.first, "row": i, "col": c, "view": "near"}))
        for (b, more), l in zip(put, self.look(J) if J else []):
            self.put("unit", l, b, **more)

    def sums(self) -> None:
        """Totals mostly stand outside the ruled boxes. A figure on a line by itself gets two looks as a figure, not only as text.
        Numbers of pipes, invoices and receipts can't be added up, so in a box that was read as text they get a second look with more room around them."""
        J, put = [], []
        for r in [r for r in self.reads if r["kind"] == "cell" and r["view"] == "words" and re.search(r"[\d०-९]{3,}", r["text"])]:
            g = self.grids[r["table"]]; p = g.cells[r["row"]][r["col"]]; a, b = g.rows[r["row"]]; h = b - a; q = _cut(self.im, g.x[r["col"]] - 6, max(a - .1 * h, p.y0 - .5 * p.h), g.x[r["col"] + 1] + 6, min(b + .1 * h, p.y1 + .5 * p.h)); J.append(Job(_size(q, min(170, max(80, 2 * q.shape[0])), 1700, 24), PAGE, 120)); put.append(("cell", p.box, {"table": r["table"], "row": r["row"], "col": r["col"], "view": "words2"}))
        for r in [r for r in self.reads if r["kind"] == "line"]:
            t = re.sub(r"<[^>]*>", "", r["text"]).strip()
            if re.fullmatch(r"\W{0,3}(rs\.?|₹)?\s*[\d०-९][\d०-९,.\s]*[.,]\s?[\d०-९]{1,3}\W{0,4}", t, re.I):
                c = self.free[r["line"]]; b = (min(p.x0 for p in c), min(p.y0 for p in c), max(p.x1 for p in c), max(p.y1 for p in c)); z = max(b[3] - b[1], 10)
                for view, k in (("box", .55), ("near", .3)):
                    J.append(Job(_size(_cut(self.im, b[0] - k * 1.4 * z, b[1] - k * z, b[2] + k * 1.4 * z, b[3] + k * z), BOX), CELL, 24)); put.append(("line", b, {"line": r["line"], "view": view}))
        for (kind, b, more), l in zip(put, self.look(J)):
            self.put(kind, l, b, **more)

    def pointed(self) -> None:
        """Figures that only the reading of the whole page tells of: Patram points at them, twice, and the writing it points at is read alone."""
        from .point import alike, amounts, close, cut_off, digits, places, points, wanted
        from .prompts import POINT
        W = wanted(self.reads)
        if not W:
            return
        k = min(1., 1512 / max(self.h, self.w)); small = cv2.resize(self.im, None, fx=k, fy=k, interpolation=cv2.INTER_AREA); have = places(self.reads); P, _ = self.runs(); far: list[tuple[int, float, float]] = []
        A = [Job(small, POINT.format(w.text), min(300, 26 + 14 * w.times), False) for w in W]
        for i, l in enumerate(self.patram.many(A[:1]) + self.patram.many(A[1:])):      # the first one alone: then the server has seen the picture and the others cost next to nothing
            old = [b for b in have.get(W[i].v, [])]; new = [(x, y) for x, y in points(l.text) if not any(b["x0"] - .02 <= x <= b["x1"] + .02 and b["y0"] - .006 <= y <= b["y1"] + .006 for b in old)]; far += [(i, x, y) for x, y in new[: W[i].times]]
        near, J = [], []
        for i, x, y in far:                                   # the part of the page around the point, and the same question again
            x0, x1, y0, y1 = max(0., x - .13) * self.w, min(1., x + .13) * self.w, max(0., y - .05) * self.h, min(1., y + .05) * self.h; q = _cut(self.im, x0, y0, x1, y1); near.append((i, x * self.w, y * self.h, int(x0), int(y0), q.shape[1], q.shape[0])); J.append(Job(_size(q, 378, 756, 0), POINT.format(W[i].text), 26, False))
        J2, put = [], []
        for (i, x, y, x0, y0, w, h), l in zip(near, self.patram.many(J)):
            S = points(l.text); x, y = (x0 + S[0][0] * w, y0 + S[0][1] * h) if S else (x, y)
            for n, b in enumerate(self.around(P, x, y, len(W[i].text))):
                z = max(b[3] - b[1], 12.); J2.append(Job(_size(_cut(self.im, b[0] - .5 * z, b[1] - .4 * z, b[2] + .5 * z, b[3] + .4 * z), BOX), CELL, 24)); put.append((i, n, b))
        seen: dict[int, list] = {}
        for (i, n, b), l in zip(put, self.look(J2)):
            T = amounts(l.text); s = max((2. if v == W[i].v else alike(t, W[i].text) if close(W[i].text, t) or cut_off(W[i].text, t) and len(digits(t)) > 2 else 0. for t, v in T), default=0.) - .05 * n
            if l.finish != "error" and s > .5:
                seen.setdefault(i, []).append((s, b, l))
        J3, put3 = [], []
        for i, L in seen.items():                             # the best places, as many as the page has this figure, never the same ink twice
            keep: list[tuple] = []
            for s, b, l in sorted(L, key=lambda x: -x[0]):
                if len(keep) < W[i].times - len(have.get(W[i].v, [])) and not any(min(b[2], c[2]) - max(b[0], c[0]) > .3 * (b[2] - b[0]) and min(b[3], c[3]) - max(b[1], c[1]) > .3 * (b[3] - b[1]) for _, c, _ in keep):
                    keep.append((s, b, l))
            for s, b, l in keep:
                more = {"said": W[i].text, **(dict(zip(("tab", "row", "col"), W[i].cell)) if W[i].cell else {})}; self.put("found", l, b, view="found", **more)
                if s < 1.5:                                   # it reads differently alone: two more looks, so that one slip does not decide
                    z = max(b[3] - b[1], 12.)
                    for view, e in (("found near", .2), ("found wide", .75)):
                        J3.append(Job(_size(_cut(self.im, b[0] - 1.3 * e * z, b[1] - e * z, b[2] + 1.3 * e * z, b[3] + e * z), BOX), CELL, 24)); put3.append((b, {"view": view, **more}))
        whole: dict[tuple, bool] = {}
        for (b, more), l in zip(put3, self.look(J3)):
            r = self.put("found", l, b, **more); whole[more["said"], r["box"]["x0"], r["box"]["y0"]] = whole.get((more["said"], r["box"]["x0"], r["box"]["y0"]), False) or any(t == more["said"] or close(more["said"], t) and digits(t) == digits(more["said"]) for t, _ in amounts(l.text))
        for r in self.reads:                                  # the first box had only a part of the figure in it
            if r["kind"] == "found" and whole.get((r["said"], r["box"]["x0"], r["box"]["y0"])) and any(cut_off(r["said"], t) for t, _ in amounts(r["text"])):
                r["kind"] = "cut"

    def facts(self) -> None:
        """The labelled details of a page that is no list and no book: asked for as a form, then each looked for on the paper. One that no line shows is pointed at and read there. Typed or by hand is asked too."""
        from .facts import UNCLEAR, beside, details, lines_of, words
        from .point import points
        from .prompts import BY_HAND, FACTS, POINT
        page = next((r["text"] for r in self.reads if r["kind"] == "page"), "")
        if any({"length", "breadth", "depth"} & {x for x in R if x} for R in self.roles) or len(words(re.sub(r"<table.*?</table>", " ", page, flags=re.S))) < 12 and len(words(page)) > 60:
            return                                            # a book, or a page that is nothing but a list
        k = min(1., 1900 / max(self.h, self.w)); small = cv2.resize(self.im, None, fx=k, fy=k, interpolation=cv2.INTER_AREA); l = self.patram.many([Job(small, FACTS, 1400, False)])[0]
        if l.finish == "error":
            return
        self.put("facts", l, (0, 0, self.w, self.h)); D = [d for d in details(l.text)[1] if not UNCLEAR.match(d[1])]; L = [r for r in self.reads if r["kind"] in ("line", "cell", "print") and r["finish"] != "error"]
        own = lambda k, v: any(beside(k, r["box"], L) for r in lines_of(v, L, k)); lost = [d for d in D if not own(*d)][:24]          # a "3" at the start of a note is not the number of cubes
        if lost:
            P, _ = self.runs(); J, put = [], []; A = [Job(small, POINT.format(v if len(words(v)) > 2 else f"{v}, the {k}"), 40, False) for k, v in lost]
            for (_, v), a in zip(lost, self.patram.many(A[:1]) + self.patram.many(A[1:])):
                if (S := points(a.text)):
                    for b in self.around(P, S[0][0] * self.w, S[0][1] * self.h, len(v))[:2]:
                        z = max(b[3] - b[1], 12.); J.append(Job(_size(_cut(self.im, b[0] - .6 * z, b[1] - .5 * z, b[2] + .6 * z, b[3] + .5 * z), 110, 1700, 60), PAGE, 160, tag={"line": True})); put.append((v, b))
            for (v, b), a in zip(put, self.look(J)):
                self.put("fact", a, b, said=v)
        L = [r for r in self.reads if r["kind"] in ("line", "cell", "print", "fact") and r["finish"] != "error"]; B = {(round(b["x0"], 3), round(b["y0"], 3)): b for k, v in D for r in lines_of(v, [r for r in L if r.get("said", v) == v], k) for b in (r["box"],) if b["y1"] - b["y0"] < .06}; J, put = [], []
        for b in list(B.values())[:80]:
            x0, y0, x1, y1 = b["x0"] * self.w, b["y0"] * self.h, b["x1"] * self.w, b["y1"] * self.h; z = y1 - y0; q = _cut(self.im, x0 - .3 * z, y0 - .3 * z, x1 + .3 * z, y1 + .3 * z)
            if min(q.shape[:2]) > 4:
                f = min(160 / q.shape[0], 1500 / q.shape[1]); J.append(cv2.resize(q, None, fx=f, fy=f, interpolation=cv2.INTER_CUBIC)); put.append(b)
        for b, v in zip(put, self.patram.lean(J, BY_HAND.replace("number", "text"), "yes", "no") if J else []):
            if v is not None:
                self.reads.append({"by": "patram", "kind": "written", "box": b, "text": "", "candidates": [], "sure": 0., "finish": "stop", "lean": v})

    def runs(self) -> tuple[list[Piece], float]:
        """The writing of the whole page as runs of ink, not cut at any column, and its usual height. Rulings our cutting did not take out hold neighbours together; they are taken out here."""
        if self._runs is None:
            Q = [p for p in pieces(self.ink, .8) if p.h > 5]; z = usual([p.h for p in Q], [p.w for p in Q]) or 20.; q = self.ink.copy()
            for k in (np.ones((max(9, int(3 * z)), 1), np.uint8), np.ones((1, max(9, int(7 * z))), np.uint8)):
                q[cv2.dilate(cv2.morphologyEx(self.ink, cv2.MORPH_OPEN, k), np.ones((3, 3), np.uint8)) > 0] = 0
            self._runs = [p for p in pieces(q, .8) if p.h > .35 * z], z
        return self._runs

    def fit(self) -> None:
        """A box that is much too narrow for what was read in it (a ruling cut the figure in two) grows to the whole run of ink it stands on."""
        P, z = self.runs()
        for r in self.reads:
            t = re.sub(r"\s", "", re.sub(r"<[^>]*>", "", r.get("text") or ""))
            if r["kind"] not in ("cell", "print", "found") or not re.fullmatch(r"\W{0,2}\d[\d,.=\-]{1,14}\W{0,2}", t):
                continue
            b = r["box"]; x0, y0, x1, y1 = b["x0"] * self.w, b["y0"] * self.h, b["x1"] * self.w, b["y1"] * self.h; h = min(y1 - y0, 1.5 * z); n = len(t)
            if x1 - x0 >= .42 * h * n:
                continue
            Q = [p for p in P if p.h < 2 * z and min(p.y1, y1) - max(p.y0, y0) > .4 * min(p.h, y1 - y0) and p.x0 < x1 + .3 * z and p.x1 > x0 - .3 * z]
            if Q:
                u = (min(x0, *(p.x0 for p in Q)), min(p.y0 for p in Q), max(x1, *(p.x1 for p in Q)), max(p.y1 for p in Q))
                if .36 * z * n < u[2] - u[0] < 1.5 * z * n:
                    r["box"] = self.box(u)

    def around(self, P: list[Piece], x: float, y: float, n: int) -> list[tuple[float, float, float, float]]:
        """The writing at a point, for a figure of n signs: the nearest runs of ink, joined where a gap cuts a figure in two, cut where a figure hangs on to its neighbour."""
        far = lambda p: max(0., abs(p.cx - x) - (p.x1 - p.x0) / 2) / self.w + 3 * max(0., abs(p.cy - y) - (p.y1 - p.y0) / 2) / self.h; out: list[tuple[float, float, float, float]] = []; z = self.runs()[1]
        for p in sorted((p for p in P if far(p) < .04), key=lambda p: (far(p), abs(p.cy - y)))[:6]:
            b = [p.x0, p.y0, p.x1, p.y1]; h = b[3] - b[1]
            if h > 1.9 * z:                                   # it hangs together with the line above or below
                b[1], b[3] = max(b[1], y - .75 * z), min(b[3], y + .75 * z); h = max(8., b[3] - b[1])
            want = .62 * h * n
            for _ in range(3):
                if b[2] - b[0] >= .75 * want:
                    break
                q = min((q for q in P if min(q.y1, b[3]) - max(q.y0, b[1]) > .4 * min(q.h, h) and (0 <= q.x0 - b[2] < 1.1 * h or 0 <= b[0] - q.x1 < 1.1 * h) and q.x1 - q.x0 < 1.2 * want), key=lambda q: max(q.x0 - b[2], b[0] - q.x1), default=None)
                if q is None:
                    break
                b = [min(b[0], q.x0), min(b[1], q.y0), max(b[2], q.x1), max(b[3], q.y1)]
            if b[2] - b[0] > 2.1 * want:
                b[0], b[2] = max(b[0], x - .85 * want), min(b[2], x + .85 * want)
            if b[2] - b[0] > 6 and b[3] - b[1] > 6 and tuple(b) not in out:
                out.append(tuple(b))
            if len(out) == 3:
                break
        return out

    def typed(self) -> None:
        """The quantity an agreement allows stands in no sum. Whether a figure may be taken without one depends on whether it is typed, so Patram is asked that, figure by figure, for the priced lists of a page."""
        from .printed import all_lists, figure, figured
        from .prompts import BY_HAND
        from .sheet import sheets
        B: list[dict] = []; S = sheets(self.reads, self.roles)
        if any(s.led is not None for s in S):
            return
        for s in S:
            if {"rate", "quantity", "qty_this_bill"} & set(s.roles) and not {"length", "breadth", "depth"} & set(s.roles):
                B += [b.at for R in s.boxes[s.head:] for b, k in zip(R, s.roles) if b.at and k in NUMBERS and any(figure(l["text"]) for l in b.looks)]
        for l in all_lists(self.reads):
            if not {"length", "breadth", "depth"} & set(l.roles):
                B += [b for (i, c), b in l.at.items() if c in figured(l) and figure(l.rows[i][c])]
        U = {(round(b["x0"], 2), round(b["y0"], 3)): b for b in B if b["y1"] - b["y0"] < .05}; J, put = [], []
        for b in list(U.values())[:240]:
            x0, y0, x1, y1 = b["x0"] * self.w, b["y0"] * self.h, b["x1"] * self.w, b["y1"] * self.h; z = y1 - y0; q = _cut(self.im, x0 - .5 * z, y0 - .35 * z, x1 + .5 * z, y1 + .35 * z)
            if min(q.shape[:2]) > 4:
                k = min(200 / q.shape[0], 1500 / q.shape[1]); J.append(cv2.resize(q, None, fx=k, fy=k, interpolation=cv2.INTER_CUBIC)); put.append(b)
        for b, v in zip(put, self.patram.lean(J, BY_HAND, "yes", "no") if J else []):
            if v is not None:
                self.reads.append({"by": "patram", "kind": "typed", "box": b, "text": "", "candidates": [], "sure": 0., "finish": "stop", "lean": v})

    def pens(self) -> None:
        """What a checker wrote beside the typed figures with a coloured pen. The typed ones are known from the step before."""
        from .pens import beside
        T = [(b["x0"] * self.w, b["y0"] * self.h, b["x1"] * self.w, b["y1"] * self.h) for r in self.reads if r["kind"] == "typed" and r["lean"] < -1.5 for b in (r["box"],)]; L = beside(self.im, T)[:90]
        for (b, _), l in zip(L, self.look([Job(_size(a, BOX), CELL, 24) for _, a in L]) if L else []):
            self.put("pen", l, b)

    def run(self) -> list[dict]:
        from .sheet import doubtful
        t = time.time()
        with ThreadPoolExecutor(1) as ex:                     # Patram reads the page while our own lines are being found
            page = ex.submit(self.whole); self.layout(lambda: page.result().text if page.result().finish != "error" else None); l = page.result()
        self.put("page", l, (0, 0, self.w, self.h))
        for name, step in (("boxes", self.first), ("strips", self.second), ("sums", self.sums), ("pointing", self.pointed), ("lines across", self.across), ("narrow boxes", self.closer), ("printed lists", self.printed), ("printed lists again", lambda: self.printed(True)),
                           ("units", self.units), ("closer looks", lambda: self.third(doubtful(self.reads, self.roles))), ("sheets", self.fit), ("typed or by hand", self.typed), ("pens", self.pens), ("details", self.facts)):
            try:
                step()
            except (IndexError, KeyError, TypeError, ValueError, AttributeError, ZeroDivisionError, cv2.error) as e:      # a paper nobody thought of must not cost the whole page: this step is left out, its figures stay open, and the fault is on record
                log.exception("step %r failed on page %s", name, self.id); self.reads.append({"by": "milaan", "kind": "fault", "step": name, "error": repr(e)[:200]})
        self.reads.append({"by": "clock", "kind": "time", "seconds": round(time.time() - t, 2)}); return self.reads
