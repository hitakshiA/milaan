"""Printed tables on a flat page: where the ruled boxes are. Geometry only, nothing is read here.

A ruling is a long, thin, unbroken line. Text on a straight baseline is dark in a row too, but it has gaps, so the test is how unbroken the line is, not how dark.
"""
from __future__ import annotations
from dataclasses import dataclass, field
import cv2
import numpy as np
from .flat import contrast, region


@dataclass
class Seg:
    at: float                                                 # y of a horizontal line, x of a vertical one
    a: float
    b: float


@dataclass
class Table:
    x: list[float]                                            # column edges
    y: list[float]                                            # row edges that run (almost) across the table
    part: list[Seg] = field(default_factory=list)             # shorter horizontal rulings inside
    form: bool = False                                        # a printed form with long columns and no lines between the rows

    @property
    def box(self) -> tuple[float, float, float, float]:
        return self.x[0], self.y[0], self.x[-1], self.y[-1]

    def rows(self) -> list[tuple[float, float]]:
        return list(zip(self.y, self.y[1:]))

    def cols(self) -> list[tuple[float, float]]:
        return list(zip(self.x, self.x[1:]))


def _segments(d: np.ndarray, t: float, run: int) -> list[Seg]:
    s = cv2.blur(d, (9, 1)); m = cv2.dilate((s > t).astype(np.uint8), np.ones((3, 1), np.uint8)); g = 6; pad = lambda k: np.minimum(np.roll(s, k, 0), 1)
    thin = (s > 1.7 * np.minimum(pad(g), pad(-g))) | (s - np.minimum(pad(g), pad(-g)) > .12); m &= cv2.dilate(thin.astype(np.uint8), np.ones((3, 1), np.uint8))
    full = cv2.blur(m.astype(np.float32), (run, 1)) >= .93; m2 = cv2.dilate(full.astype(np.uint8), np.ones((1, run), np.uint8)) & m; n, lab, st, ce = cv2.connectedComponentsWithStats(cv2.dilate(m2, np.ones((3, 5), np.uint8))); out = []
    for i in range(1, n):
        x, y, w, h, area = st[i]
        if w >= run and h <= 14 + .02 * w:
            out.append(Seg(float(ce[i][1]), float(x), float(x + w)))
    out.sort(key=lambda q: (q.at, q.a)); return out


def _join(S: list[Seg], near: float, gap: float) -> list[Seg]:
    """Pieces of one line, side by side."""
    out: list[Seg] = []
    for s in sorted(S, key=lambda q: q.a):
        k = min((o for o in out if abs(o.at - s.at) <= near and s.a - o.b <= gap), key=lambda o: abs(o.at - s.at), default=None)
        if k is None:
            out.append(Seg(s.at, s.a, s.b))
        else:
            w0, w1 = k.b - k.a, s.b - s.a; k.at = (k.at * w0 + s.at * w1) / (w0 + w1); k.b = max(k.b, s.b)
    return out


def _span(S: list[Seg], lo: float, hi: float) -> float:
    """Share of lo..hi that these pieces cover together."""
    got = np.zeros(200, bool)
    for s in S:
        got[max(0, int((s.a - lo) / (hi - lo) * 200)):max(0, int(np.ceil((s.b - lo) / (hi - lo) * 200)))] = True
    return float(got.mean())


def _groups(S: list[Seg], near: float) -> list[list[Seg]]:
    out: list[list[Seg]] = []
    for s in sorted(S, key=lambda q: q.at):
        if out and s.at - np.average([q.at for q in out[-1]], weights=[q.b - q.a for q in out[-1]]) <= near:
            out[-1].append(s)
        else:
            out.append([s])
    return out


def _at(g: list[Seg]) -> float:
    return float(np.average([q.at for q in g], weights=[q.b - q.a for q in g]))


def rulings(im: np.ndarray, work: int = 1600) -> tuple[list[Seg], list[Seg]]:
    """All printed lines on a flat page, horizontal and vertical, in dots of the picture."""
    k = work / max(im.shape[:2]); d = contrast(cv2.resize(im, None, fx=k, fy=k, interpolation=cv2.INTER_AREA)); run = max(35, work // 34); up = lambda S: [Seg(s.at / k, s.a / k, s.b / k) for s in _join(S, 4, 45)]
    H, V = up(_segments(d, .055, run)), up(_segments(d.T.copy(), .055, run)); B = region(im)
    if B is None:
        return H, V
    q, z = B; q = cv2.erode(q.astype(np.uint8), np.ones((3, 3), np.uint8))                                                                           # wood grain beside the paper is full of straight lines

    def clip(S: list[Seg], m: np.ndarray) -> list[Seg]:
        out = []
        for s in S:
            row = m[min(int(s.at * z), m.shape[0] - 1)]; a, b = int(s.a * z), min(int(np.ceil(s.b * z)), len(row)); on = np.nonzero(row[a:b])[0]
            if len(on) and len(on) > .5 * (b - a) or len(on) * 1 / z > .2 * m.shape[1] / z:
                out.append(Seg(s.at, max(s.a, (a + on[0]) / z), min(s.b, (a + on[-1] + 1) / z)))
        return out
    return clip(H, q), clip(V, q.T)


def _written(m: np.ndarray, y: float, x0: float, x1: float) -> bool:
    """Is this "line" a row of small print? Letters have upright strokes and gaps, a ruling has neither."""
    r = max(3, round(m.shape[1] / 900) * 2 + 1); q = m[int(max(0, y - r)):int(y + r + 1), int(max(0, x0)):int(x1)]
    return q.size > 0 and (q.sum(0) > .8 * len(q)).mean() > .08 and cv2.dilate(q.astype(np.uint8), np.ones((3, 1), np.uint8)).mean(1).max() < .8


def tables(im: np.ndarray, lines: tuple[list[Seg], list[Seg]] | None = None) -> list[Table]:
    """A table is a set of upright lines that start and end together, with lines across them. A frame around a whole form is not a table; the small table inside it is."""
    H, V = lines or rulings(im); h, w = im.shape[:2]; big = max(h, w); near = .0035 * big; out: list[Table] = []; ink = contrast(im) > .22; forms: list[Table] = []; free = sorted((s for s in V if s.b - s.a > .025 * h), key=lambda s: s.a - s.b)
    while free:
        g = [free[0]]
        for s in free[1:]:
            a, b = float(np.median([q.a for q in g])), float(np.median([q.b for q in g]))
            if min(b, s.b) - max(a, s.a) > .75 * (max(b, s.b) - min(a, s.a)):
                g.append(s)
        free = [s for s in free if s not in g]; y0, y1 = float(np.median([q.a for q in g])), float(np.median([q.b for q in g])); g = [q for q in g if q.a > y0 - .02 * h or q.b < y1 + .02 * h]; xs = [_at(c) for c in _groups(g, 1.5 * near)]
        tol = 3 * near; ins = [c for c in _groups([s for s in H if y0 - tol <= s.at <= y1 + tol], near)]
        if len(xs) < 1 or y1 - y0 < .012 * h:
            continue
        if (o := _open(V, H, g, h, w, near)) is not None and not any(t.x[0] - tol < o.x[0] and t.x[-1] + tol > o.x[-1] and t.y[0] - tol < o.y[0] and t.y[-1] + tol > o.y[-1] for t in out):
            forms.append(o)
        lo, hi = (xs[0], xs[-1]) if len(xs) > 1 else (xs[0] - .1 * w, xs[0] + .1 * w); rows = [c for c in ins if _span(c, lo, hi) >= (.72 if len(xs) > 1 else .95)]
        if len(rows) < 2:
            continue
        L = float(np.median([min(s.a for s in c) for c in rows])); R = float(np.median([max(s.b for s in c) for c in rows]))      # how far the lines across really go: an outer edge may be the frame of the form, or not drawn at all
        reach = .03 * w; rows = [c for c in rows if min(s.a for s in c) > L - reach and max(s.b for s in c) < R + reach or len(rows) <= 2]      # a fold or the edge of the paper runs on past the table
        xs = [x for x in xs if L - 2 * tol < x < R + 2 * tol]                                                                                        # wood grain beside the paper is full of straight lines, but nothing crosses them
        if not xs:
            continue
        xs = ([L] if xs[0] - L > 1.2 * reach else []) + xs + ([R] if R - xs[-1] > 1.2 * reach else [])
        for c in _groups([s for s in V if s not in g and xs[0] + tol < s.at < xs[-1] - tol], near):      # a column line that is broken in many pieces
            if _span(c, y0, y1) > .6 and min(abs(_at(c) - x) for x in xs) > 2 * tol:
                xs.append(_at(c))
        if not rows:
            continue
        xs.sort(); ys = [_at(c) for c in rows]; meets = lambda v: min(abs(v - y) for y in ys) < 1.5 * tol
        if np.mean([meets(q.a) and meets(q.b) for q in g]) < .5:                                                                                    # upright strokes of large letters also start and end together, but touch no line
            continue
        if len(ys) < 3 or np.mean([_written(ink, y, xs[0], xs[-1]) for y in ys]) >= .5:                                                             # one box is a frame around something, not a table
            continue
        if len(xs) > 2 and not any(t.x[0] - tol < xs[0] and t.x[-1] + tol > xs[-1] and t.y[0] - tol < ys[0] and t.y[-1] + tol > ys[-1] for t in out):
            part = [s for c in ins if c not in rows for s in c if s.a > xs[0] - tol and s.b < xs[-1] + tol and s.b - s.a > .5 * min(np.diff(xs))]; out.append(Table([float(x) for x in xs], ys, part))
            if len(xs) >= 6 and y1 - y0 > .3 * h and len([y for y in ys if ys[0] + .45 * (y1 - y0) < y < ys[-1] - .06 * (y1 - y0)]) < 2 and len([y for y in ys if y < ys[0] + .45 * (y1 - y0)]) > 1:
                out[-1].y = [ys[0], _head([y for y in ys if y < ys[0] + .45 * (y1 - y0)], y1 - y0), ys[-1]]; out[-1].form = True
    for o in sorted(forms, key=lambda t: -len(t.x)):          # only where the usual way found nothing of the same width
        if not any(min(o.x[-1], t.x[-1]) - max(o.x[0], t.x[0]) > .5 * (o.x[-1] - o.x[0]) and min(o.y[-1], t.y[-1]) - max(o.y[0], t.y[0]) > .3 * (o.y[-1] - o.y[0]) for t in out):
            out.append(o)
    return sorted([_contents(t) if t.form else t for t in out], key=lambda t: t.box[1])


def _head(top: list[float], high: float) -> float:
    """Where the printed heading of a form ends. A line far below the first ones is not part of it: somebody crossed out a row, or drew a line under an item."""
    k = 1
    while k + 1 < len(top) and top[k + 1] - top[k] < max(2.5 * (top[k] - top[0]), .12 * high):
        k += 1
    return top[k]


def _contents(t: Table) -> Table:
    """Number, length, breadth and depth are equally wide on these forms and "Contents" is half as wide again. One column three times as wide after them: the line between Contents and Reference was too faint to be found."""
    d = np.diff(t.x)
    for i in range(1, len(d) - 4):
        a = d[i:i + 4]; k = float(np.mean(a))
        if a.min() > .8 * k and a.max() < 1.25 * k and d[i + 4] > 2.4 * k:
            return Table([*t.x[:i + 5], t.x[i + 4] + 1.5 * k, *t.x[i + 5:]], t.y, t.part, True)
    return t


def _open(V: list[Seg], H: list[Seg], g: list[Seg], h: int, w: int, near: float) -> Table | None:
    """The page of a printed book whose columns run down the whole page with no lines between the rows: six or more long upright lines side by side and a line under the heading.
    The foot may be cut off, torn, or hidden by the next page, so the lines need not end together."""
    y0, y1 = float(np.median([q.a for q in g])), float(np.median([q.b for q in g]))
    if len(g) < 3 or y1 - y0 < .3 * h:
        return None
    L = [c for c in _groups([s for s in V if s.b - s.a > .08 * h and min(s.b, y1) - max(s.a, y0) > .5 * (s.b - s.a)], 1.5 * near) if _span(c, y0, y1) > .55]; xs = [_at(c) for c in L]
    if len(xs) < 6:
        return None
    R = [c for c in _groups([s for s in H if y0 - .05 * h < s.at < y1 + .05 * h and s.b - s.a > .02 * w], 1.5 * near) if _span(c, xs[0], xs[-1]) > .7]; ys = [_at(c) for c in R]
    top = [y for y in ys if y < y0 + .45 * (y1 - y0)]
    if not top:
        return None
    if top[0] > y0 + .06 * (y1 - y0):
        top.insert(0, y0)
    head = _head(top, y1 - y0) if len(top) > 1 else None
    if head is None:
        return None
    if sum(_span(c, xs[0], xs[-1]) > .8 for c in _groups([s for s in H if head + .03 * h < s.at < y1 - .02 * h and s.b - s.a > .08 * (xs[-1] - xs[0]) and s.a > xs[0] - near and s.b < xs[-1] + .1 * w], 2 * near)) > 5:
        return None                                           # lines between the rows: a printed list, and not a form
    foot = [y for y in ys if y > y1 - .06 * (y1 - y0)]; a, b = min(min(s.a for s in c) for c in R), max(max(s.b for s in c) for c in R); wide = float(np.median(np.diff(xs)))
    if xs[0] - a > .5 * wide:                                 # the first and the last column often have no outer line
        xs.insert(0, max(a, 0.))
    if b - xs[-1] > .5 * wide:
        xs.append(min(b, float(w)))
    return Table([float(x) for x in xs], [float(top[0]), float(head), float(foot[-1] if foot else max(s.b for c in L for s in c))], form=True)


if __name__ == "__main__":
    import sys, time, os
    from .flat import flatten
    for f in sys.argv[2:]:
        r = flatten(cv2.imread(f)); t = time.time(); T = tables(r.im); t = time.time() - t; o = r.im.copy()
        for q in T:
            for y in q.y: cv2.line(o, (int(q.x[0]), int(y)), (int(q.x[-1]), int(y)), (0, 0, 255), 3)
            for x in q.x: cv2.line(o, (int(x), int(q.y[0])), (int(x), int(q.y[-1])), (255, 0, 0), 3)
        n = os.path.basename(f).rsplit(".", 1)[0]; q = 900 / max(o.shape[:2]); cv2.imwrite(f"{sys.argv[1]}/{n}.jpg", cv2.resize(o, None, fx=q, fy=q, interpolation=cv2.INTER_AREA)); print(f"{n:28s}", [(len(q.x) - 1, len(q.y) - 1) for q in T], f"{t:.2f} s")
