"""Where the ink is on a flat page: pieces of writing, the paper's edge, and rows. Geometry only, nothing is read here."""
from __future__ import annotations
from dataclasses import dataclass, field
import cv2
import numpy as np
from .flat import contrast, region
from .table import Seg, Table


@dataclass
class Piece:
    """One run of writing: a word or a few, a figure."""
    x0: float
    y0: float
    x1: float
    y1: float
    n: int = 0                                                # dots of ink

    @property
    def cy(self) -> float:
        return (self.y0 + self.y1) / 2

    @property
    def cx(self) -> float:
        return (self.x0 + self.x1) / 2

    @property
    def h(self) -> float:
        return self.y1 - self.y0

    @property
    def w(self) -> float:
        return self.x1 - self.x0

    @property
    def box(self) -> tuple[float, float, float, float]:
        return self.x0, self.y0, self.x1, self.y1

    def join(self, o: "Piece") -> "Piece":
        return Piece(min(self.x0, o.x0), min(self.y0, o.y0), max(self.x1, o.x1), max(self.y1, o.y1), self.n + o.n)


def paper(im: np.ndarray, keep: list[tuple[float, float, float, float]] = ()) -> tuple[int, int, int, int]:
    """Edges of the paper on a flat picture: the big bright area, never cutting into the boxes in `keep`. The whole picture when there is no clear edge."""
    h, w = im.shape[:2]; B = region(im)
    if B is None:
        return 0, 0, w, h
    q, k = B; ys, xs = np.nonzero(q); y, x, hh, ww = ys.min(), xs.min(), np.ptp(ys) + 1, np.ptp(xs) + 1; col = np.nonzero(q[y:y + hh].mean(0) > .5)[0]; row = np.nonzero(q[:, x:x + ww].mean(1) > .5)[0]; p = 1 / k
    b = [col[0] * p, row[0] * p, (col[-1] + 1) * p, (row[-1] + 1) * p]; g = .02 * max(h, w)
    for x0, y0, x1, y1 in keep:
        b = [min(b[0], x0 - g), min(b[1], y0 - g), max(b[2], x1 + g), max(b[3], y1 + g)]
    return int(max(0, b[0] - 4)), int(max(0, b[1] - 4)), int(min(w, b[2] + 4)), int(min(h, b[3] + 4))


def _inside(T: list[Table], h: int, w: int) -> np.ndarray:
    q = np.zeros((h, w), np.uint8)
    for t in T:
        a, b, c, d = (int(v) for v in t.box); q[b:d + 1, a:c + 1] = 1
    return q


def mask(im: np.ndarray, H: list[Seg] = (), V: list[Seg] = (), T: list[Table] = (), dark: float = .22) -> np.ndarray:
    """Ink, without the printed lines. Strokes that cross a line keep their dots. A straight row of text also looks like a line; it is told apart by the ink above and below it."""
    m = (contrast(im) > dark).astype(np.uint8); h, w = m.shape; t = max(1, round(w / 900)); B = region(im)
    if B is not None:                                         # table top, next page, fingers
        q = cv2.morphologyEx(B[0].astype(np.uint8), cv2.MORPH_CLOSE, np.ones((31, 31), np.uint8)); m &= cv2.resize(cv2.erode(q, np.ones((5, 5), np.uint8)), (w, h), interpolation=cv2.INTER_NEAREST) | _inside(T, h, w)
    out = m.copy()
    H = [s for s in H if s.b - s.a > .1 * w] + [Seg(y, q.x[0], q.x[-1]) for q in T for y in q.y]; V = [s for s in V if s.b - s.a > .05 * h] + [Seg(x, q.y[0], q.y[-1]) for q in T for x in q.x]
    for S, turn in ((H, False), (V, True)):
        a = m.T if turn else m; o = out.T if turn else out; n, l = a.shape; r = 2 * t + 1; g = 2 * t + 2
        for s in S:
            y0, y1, x0, x1 = int(max(0, s.at - r)), int(min(n, s.at + r + 1)), int(max(0, s.a - 4)), int(min(l, s.b + 5))
            if y1 <= y0 or x1 <= x0:
                continue
            up, dn = a[max(0, y0 - g):y0, x0:x1], a[y1:min(n, y1 + g), x0:x1]; u, v = (z.any(0) if len(z) else np.zeros(x1 - x0, bool) for z in (up, dn))
            q = a[y0:y1, x0:x1] > 0; tall = q.sum(0) > .8 * (y1 - y0); solid = cv2.dilate(q.astype(np.uint8), np.ones((3, 1), np.uint8)).mean(1).max()
            if (u | v).mean() > .4 or tall.mean() > .08 and solid < .9:      # strokes that stand upright in the band, and gaps between them: letters
                continue
            ok = u & v; ok = cv2.dilate(ok.astype(np.uint8)[None], np.ones((1, 2 * t + 1), np.uint8))[0].astype(bool)
            o[y0:y1, x0:x1][:, ~ok] = 0
    return out


def pieces(m: np.ndarray, join: float = .9, least: int = 0) -> list[Piece]:
    """Writing grouped into runs: gaps smaller than `join` times the letter height are closed."""
    n, lab, st, _ = cv2.connectedComponentsWithStats(m, connectivity=8); h, w = m.shape; H = st[1:, 3][(st[1:, 4] > 12) & (st[1:, 3] > 5)]
    if not len(H):
        return []
    z = float(np.median(H)); keep = np.zeros(n, bool); keep[1:] = (st[1:, 4] >= max(least, .012 * z * z)) & (st[1:, 3] < 12 * z); q = keep[lab].astype(np.uint8)
    g = max(3, int(join * z)); c = cv2.morphologyEx(np.pad(q, ((0, 0), (g, g))), cv2.MORPH_CLOSE, np.ones((1, g), np.uint8))[:, g:-g]; c = cv2.dilate(c, np.ones((max(2, int(.18 * z)), 1), np.uint8)); n, lab, st, _ = cv2.connectedComponentsWithStats(c); out = []
    ink = np.bincount(lab.ravel(), weights=q.ravel(), minlength=n)
    for i in range(1, n):
        x, y, ww, hh, _ = st[i]
        if ink[i] >= max(8, .05 * z * z) and (hh > .45 * z or ww > .8 * z):
            ys = np.nonzero((q[y:y + hh, x:x + ww] & (lab[y:y + hh, x:x + ww] == i)).any(1))[0]
            if len(ys):
                out.append(Piece(float(x), float(y + ys[0]), float(x + ww), float(y + ys[-1] + 1), int(ink[i])))
    return sorted(out, key=lambda p: (p.y0, p.x0))


def lines(P: list[Piece]) -> list[list[Piece]]:
    """Pieces that stand on one line, left to right."""
    out: list[list[Piece]] = []
    for p in sorted(P, key=lambda p: p.cy):
        best = None
        for l in out:
            a, b = min(q.y0 for q in l), max(q.y1 for q in l); over = min(b, p.y1) - max(a, p.y0)
            if over > .5 * min(p.h, b - a) and not any(min(q.x1, p.x1) - max(q.x0, p.x0) > .3 * min(q.w, p.w) for q in l):
                best = l
        if best is None:
            out.append([p])
        else:
            best.append(p)
    return [sorted(l, key=lambda p: p.x0) for l in sorted(out, key=lambda l: min(p.y0 for p in l))]


@dataclass
class Grid:
    """A table with its rows found: where each cell is and whether something is written in it."""
    x: list[float]
    rows: list[tuple[float, float]]
    head: int = 0                                             # how many of the first rows are the printed heading
    cells: list[list[Piece | None]] = field(default_factory=list)
    guides: bool = False                                      # rows were taken from the writing, not from the ruling
    form: bool = False                                        # long columns without lines between the rows: people write across them
    cross: list[int] = field(default_factory=list)            # form only: over how many of the inner column lines the writing of each row runs

    @property
    def box(self) -> tuple[float, float, float, float]:
        return self.x[0], self.rows[0][0], self.x[-1], self.rows[-1][1]


def _cluster(P: list[tuple[int, Piece]], pitch: float) -> list[list[tuple[int, Piece]]]:
    """Writing on one row: centres close together, whatever the column."""
    out: list[list[tuple[int, Piece]]] = []
    for c, p in sorted(P, key=lambda q: q[1].cy):
        if out:
            m = np.median([q.cy for _, q in out[-1]])
            if p.cy - m < .5 * pitch:
                out[-1].append((c, p)); continue
        out.append([(c, p)])
    return out


def _pitch(P: list[tuple[int, Piece]], fall: float) -> float:
    """Usual distance from row to row, from columns that hold several pieces under each other."""
    g = []
    for c in {c for c, _ in P}:
        y = sorted(p.cy for k, p in P if k == c); g += [b - a for a, b in zip(y, y[1:]) if b - a > .4 * fall]
    return float(np.median(g)) if len(g) >= 2 else fall


def _chain(P: list[tuple[int, Piece]], pitch: float) -> list[list[tuple[int, Piece]]]:
    """Rows of handwriting that climbs or falls across the page: followed from column to column, so the slant never adds up."""
    D = [(b.cy - a.cy) / max(1., b.cx - a.cx) for c, a in P for d, b in P if d == c + 1 and abs(b.cy - a.cy) < .55 * pitch and max(a.w, b.w) < 4 * pitch]; k = float(np.clip(np.median(D), -.08, .08)) if len(D) > 4 else 0.; L: list[dict] = []
    for c in sorted({c for c, _ in P}):
        Q: list[list[Piece]] = []
        for p in sorted((p for d, p in P if d == c), key=lambda p: p.cy - k * p.cx):      # side by side in one box: "Rs 53,525"
            if Q and (p.cy - k * p.cx) - np.mean([q.cy - k * q.cx for q in Q[-1]]) < .45 * pitch and all(min(p.x1, q.x1) - max(p.x0, q.x0) < .3 * min(p.w, q.w) for q in Q[-1]):
                Q[-1].append(p)
            else:
                Q.append([p])
        y = [float(np.mean([q.cy - k * q.cx for q in q])) for q in Q]; pair = sorted((abs(v - l["y"]), i, j) for i, v in enumerate(y) for j, l in enumerate(L)); to: dict[int, int] = {}
        for d, i, j in pair:
            if d < .55 * pitch and i not in to and j not in to.values() and all((i < a) == (L[j]["y"] < L[b]["y"]) for a, b in to.items()):
                to[i] = j
        for i, q in enumerate(Q):
            if i in to:
                l = L[to[i]]; l["y"] = .4 * l["y"] + .6 * y[i]; l["p"] += [(c, p) for p in q]
            else:
                L.append({"y": y[i], "p": [(c, p) for p in q]})
        L.sort(key=lambda l: l["y"])
    return [l["p"] for l in L]


def _unpick(q: np.ndarray, p: Piece, z: float, ab: np.ndarray, usual: np.ndarray) -> list[Piece]:
    """The engineer who checks a book draws one long tick down a whole column of figures. All of them then hang together as one tall piece. The tick is mostly another pen: what is not the colour of the figures goes; without a second colour the long stroke itself goes."""
    a, b, c, d = int(p.y0), int(p.y1), int(p.x0), int(p.x1); s = q[a:b, c:d].copy(); n, lab, st, _ = cv2.connectedComponentsWithStats(s, connectivity=8); far = np.linalg.norm(ab[a:b, c:d] - np.median(usual, 0), axis=2); lim = max(6., 1.6 * float(np.percentile(np.linalg.norm(usual - np.median(usual, 0), axis=1), 80)))
    for i in range(1, n):
        if st[i, 3] > 1.6 * z:
            w = lab == i; keep = w & (far < lim); s[w & ~keep] = 0
            if keep.sum() > .8 * w.sum():
                s[w] = 0
    return [Piece(v.x0 + c, v.y0 + a, v.x1 + c, v.y1 + a, v.n) for v in pieces(cv2.morphologyEx(s, cv2.MORPH_OPEN, np.ones((2, 2), np.uint8)), 1.6) if v.h > .4 * z]


def _form(t: Table, m: np.ndarray, P: list[tuple[int, Piece]], fig: list[tuple[int, Piece]], z: float) -> Grid:
    """Rows of a form that has none printed."""
    x, a, b = t.x, t.y[1], t.y[-1]; I = [(c, p) for c, p in P if a - .2 * z <= p.cy <= b + .4 * z]; pitch = _pitch(I, 2.0 * z); L = _chain(I, pitch); G = Grid(list(x), [(t.y[0], a)], 1, guides=True, form=True, cross=[0]); G.cells.append([None] * (len(x) - 1))
    for c, p in P:
        if t.y[0] <= p.cy < a - .2 * z:
            G.cells[0][c] = p if G.cells[0][c] is None else G.cells[0][c].join(p)
    pad = max(3, int(.0022 * m.shape[1])); at = [float(np.median([p.cy for _, p in l])) for l in L]
    for i, l in enumerate(L):
        line: list[Piece | None] = [None] * (len(x) - 1)
        for c, p in l:
            line[c] = p if line[c] is None else line[c].join(p)
        lo = (at[i - 1] + at[i]) / 2 if i else at[i] - .6 * pitch; hi = (at[i] + at[i + 1]) / 2 if i + 1 < len(L) else at[i] + .6 * pitch; n = 0
        for c in range(1, len(x) - 1):                        # ink that runs over a column line, at the height of this row
            near = [q for q in (line[c - 1], line[c]) if q]
            if len(near) == 2:
                y = np.mean([q.cy for q in near]); h = .45 * max(q.h for q in near); w = m[int(max(0, y - h)):int(y + h), int(x[c]) - pad:int(x[c]) + pad + 1]; gap = line[c].x0 - line[c - 1].x1; n += bool(w.size and w.any(0).mean() > .55 or gap < .8 * z)
        G.rows.append((max(lo, at[i] - .75 * pitch), min(hi, at[i] + .75 * pitch))); G.cells.append(line); G.cross.append(n)
    return G


def grid(t: Table, m: np.ndarray, figures: list[Piece] = (), skip: list[Piece] = (), im: np.ndarray | None = None) -> Grid:
    """Rows and filled cells of one table. `figures`: figure boxes from the finder. `skip`: ticks, stamps, signatures. `im`: the picture, to tell two pens apart."""
    x = t.x; q = m.copy(); X0, Y0, X1, Y1 = (int(v) for v in t.box)
    for s in skip:
        q[int(s.y0):int(s.y1) + 1, int(s.x0):int(s.x1) + 1] = 0
    P: list[tuple[int, Piece]] = []; pad = max(2, int(.002 * m.shape[1]))
    for c, (a, b) in enumerate(t.cols()):
        a, b = int(a) + pad, int(b) - pad
        if b - a < 6:
            continue
        for p in pieces(q[Y0:Y1 + 1, a:b], 1.6):
            P.append((c, Piece(p.x0 + a, p.y0 + Y0, p.x1 + a, p.y1 + Y0, p.n)))
    col = lambda v: int(np.clip(np.searchsorted(x, v) - 1, 0, len(x) - 2)); hs = [p.h for _, p in P]; z = float(np.median(hs)) if hs else 20.
    if t.form and im is not None and len(P) > 12:
        tall = [(c, p) for c, p in P if p.h > 1.9 * z and p.cy > t.y[1]]; X, Y = int(t.x[0]), int(t.y[1]); usual = [(c, p) for c, p in P if .6 * z < p.h < 1.4 * z and p.cy > t.y[1] and c > 0]
        if tall and len(usual) > 8:
            ab = cv2.cvtColor(im, cv2.COLOR_BGR2LAB)[..., 1:].astype(np.float32); ink = np.concatenate([ab[int(p.y0):int(p.y1), int(p.x0):int(p.x1)][q[int(p.y0):int(p.y1), int(p.x0):int(p.x1)] > 0] for _, p in usual[:60]])
            for c, p in tall:
                N = _unpick(q, p, z, ab, ink)
                if N:
                    P.remove((c, p))
                    for n in sorted(N, key=lambda n: -n.n):   # what is left of the tick beside a figure belongs to that figure
                        k = next((k for k, (d, o) in enumerate(P) if d == c and min(o.y1, n.y1) - max(o.y0, n.y0) > .45 * min(o.h, n.h) and max(o.y1, n.y1) - min(o.y0, n.y0) < 1.9 * z), None)
                        if k is None:
                            P.append((c, n))
                        elif n.n > .35 * P[k][1].n:
                            P[k] = (c, P[k][1].join(n))
    P = [(c, p) for c, p in P if p.h < 3.2 * z]; bands = t.rows(); body = bands[1:] if len(bands) > 1 else bands; inner = t.y[2:-1]
    near = [(c, p) for c, p in P if body and p.cy > body[0][0]]; cut = sum(any(p.y0 + .18 * p.h < y < p.y1 - .18 * p.h for y in inner) for _, p in near); loose = bool(near) and (cut > .12 * len(near) or figures and len(inner) < 2)
    fig = [(col(f.cx), f) for f in figures if Y0 <= f.cy <= Y1 and X0 <= f.cx <= X1]
    if t.form:
        return _form(t, m, P, fig, z)
    if loose:
        body = [(body[0][0], body[-1][1])]
    rows: list[tuple[float, float]] = []; hand = False
    for a, b in body:
        I = [(c, p) for c, p in P if a <= p.cy <= b]; F = [(c, p) for c, p in fig if a <= p.cy <= b]; pitch = _pitch(F or I, 2.0 * z); L = _cluster(I + F, pitch); many = sum(len({round(p.cy / max(1., .5 * pitch)) for k, p in I if k == c}) > 1 for c in {c for c, _ in I})
        if len(L) < 2 or not loose and many < 2:
            rows.append((a, b)); continue
        hand = True; cy = [float(np.median([p.cy for _, p in l])) for l in L]
        for i, y in enumerate(cy):
            u = (cy[i - 1] + y) / 2 if i else max(a, y - .62 * pitch); v = (y + cy[i + 1]) / 2 if i + 1 < len(cy) else min(b, y + .62 * pitch); rows.append((max(u, y - .75 * pitch), min(v, y + .75 * pitch)))
    if len(bands) > 1:
        rows.insert(0, bands[0])
    G = Grid(list(x), rows, 1 if len(bands) > 1 else 0, guides=hand or loose)
    for a, b in rows:
        line: list[Piece | None] = [None] * (len(x) - 1)
        for c, p in P:
            if a <= p.cy < b:
                line[c] = p if line[c] is None else line[c].join(p)
        for c, f in fig:                                      # a figure the finder saw stays, however faint the ink
            if a <= f.cy < b and line[c] is None:
                line[c] = f
        G.cells.append(line)
    return G


def through(im: np.ndarray, T: list[Table], dark: float = .22) -> list[Table]:
    """A pen line drawn through a whole row looks like a printed ruling and would cut the row in two. In a book with even rows it is told apart by its place, half way between two rulings, and by the writing it runs through."""
    m = contrast(im) > dark; out = []
    for t in T:
        y = list(t.y); gap = np.diff(y)
        if len(y) > 7:
            p = float(np.median(gap)); i = 1
            while i < len(y) - 1:
                a, b = y[i] - y[i - 1], y[i + 1] - y[i]
                if a < .8 * p and b < .8 * p and .75 * p < a + b < 1.3 * p:
                    q = m[int(y[i] - .32 * p):int(y[i] - .12 * p), int(t.x[0]) + 4:int(t.x[-1]) - 4].any(0).mean() + m[int(y[i] + .12 * p):int(y[i] + .32 * p), int(t.x[0]) + 4:int(t.x[-1]) - 4].any(0).mean()
                    if q > .15:
                        del y[i]; continue
                i += 1
        out.append(Table(t.x, y, t.part, t.form))
    return out


def crossed(d: np.ndarray, y: np.ndarray, x: np.ndarray) -> bool:
    """Does this line run through writing? A line drawn to strike out a row has ink both just above and just below it where the words are, and goes on by itself in the gaps between them. A printed line of the table has nothing across it; a row of close print has no line in its gaps. `y`, `x`: the points of the line on the contrast picture `d`."""
    h = d.shape[0]; at = lambda e: d[np.clip(y + e, 0, h - 1), x]; line = np.max([at(e) for e in (-2, -1, 0, 1, 2)], 0); low = .35 * float(np.median(line)); up, down = (np.max([at(s * e) for e in (4, 5)], 0) > low for s in (-1, 1)); bare = np.max([at(e) for e in range(-10, 11) if abs(e) > 4], 0) <= low
    return min(up.mean(), down.mean()) >= .25 and bare.mean() > .08 and float(np.mean(line[bare] > low)) > .55


def struck(im: np.ndarray, g: Grid, work: int = 1600) -> list[Piece]:
    """Rows with a pen line drawn through them: one unbroken dark line that runs through the middle of the row, across several boxes. Writing has gaps, a ruling stands at the edge of the row and not in it."""
    k = work / max(im.shape[:2]); X0, X1 = int(g.x[0] * k), int(g.x[-1] * k); out = []; d = contrast(cv2.resize(im, None, fx=k, fy=k, interpolation=cv2.INTER_AREA)); s = cv2.blur(cv2.dilate(d, np.ones((3, 1), np.uint8)), (31, 1)); h = d.shape[0]; xs = np.arange(X0 + 4, X1 - 4)
    for r in range(g.head, len(g.rows)):
        F = [p for p in g.cells[r] if p]
        if len(F) < 2 or len(xs) < 60:
            continue
        a, b = (v * k for v in g.rows[r]); q = .2 * (b - a); y0, y1 = int(max(0, a + q)), int(min(h, b - q)) + 1
        if y1 - y0 < 5:
            continue
        w = s[y0:y1, xs[0]:xs[-1] + 1]; y = w.argmax(0).astype(np.float64); on = w.max(0) > .2
        if on.mean() < .35:
            continue
        x, y = np.arange(len(on))[on], y[on]; best = 0; lim = max(2.5, .05 * (b - a)); rng = np.random.default_rng(0)
        for _ in range(60):                                   # the straight line that most of the dark places lie on
            i, j = rng.integers(0, len(x), 2)
            if abs(x[i] - x[j]) < .2 * len(on):
                continue
            m = (y[j] - y[i]) / (x[j] - x[i])
            if abs(m) > .05:
                continue
            ok = np.abs(y - y[i] - m * (x - x[i])) < lim
            if ok.sum() > best:
                best = int(ok.sum()); at = x[ok], y[ok]; line = y[i] + m * (np.arange(len(on)) - x[i])
        if not best:
            continue
        lo, hi = np.percentile(at[0], (1, 99)); X = np.arange(int(lo), int(hi) + 1); L = int(np.ceil(1.6 * lim)); cover = np.mean(np.max([w[np.clip((line[X] + e).round().astype(int), 0, len(w) - 1), X] for e in range(-L, L + 1)], 0) > .18); wide = (hi - lo) / len(on); c0, c1 = (int(np.searchsorted(g.x, (v + xs[0]) / k)) for v in (lo, hi))
        Y = (line[X] + y0).round().astype(int); solid = np.mean(np.max([d[np.clip(Y + e, 0, h - 1), xs[0] + X] for e in range(-L, L + 1)], 0) > .15)      # without the blur: close writing has small gaps, a pen line has none
        if wide > .4 and cover > .95 and solid > .9 and c1 - c0 >= 2 and crossed(d, Y, xs[0] + X):
            out.append(Piece(float(lo + xs[0]) / k, float(at[1].min() + y0) / k, float(hi + xs[0]) / k, float(at[1].max() + y0 + 1) / k, best))
    return out
