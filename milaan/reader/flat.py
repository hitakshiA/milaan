"""Flatten a photographed or scanned page with the form's own printed lines as the ruler.

A printed form is ruled straight. If its lines are bent in the picture, the bend is the camera's or the book's, so the bend of the lines tells how to undo it.
All horizontal lines are fitted together with one smooth surface y = Y(x, v), all vertical lines with x = X(y, u); a line that does not follow the others (a strike-out, a signature) is thrown out by the fit.
No model, no learned weights: the same picture always gives the same result. Pages without lines are only turned straight.
"""
from __future__ import annotations
import threading
from dataclasses import dataclass, field
import cv2
import numpy as np


@dataclass
class Curve:
    p: np.ndarray                                             # n x 2, (along, across) in dots
    v: float = 0.                                             # its place on the flat page

    @property
    def length(self) -> float:
        return float(len(self.p))


@dataclass
class Flat:
    im: np.ndarray
    how: str                                                  # lines, turned, as_is
    H: list[float] = field(default_factory=list)              # printed horizontal lines on the flat picture
    V: list[float] = field(default_factory=list)
    bend: float = 0.                                          # largest distance a line was moved, in dots
    left: float = 0.                                          # how far the lines are from straight afterwards, median, in dots


_LAST = threading.local()                                     # several steps ask for the contrast of the same picture, one after the other


def contrast(im: np.ndarray) -> np.ndarray:
    """Darkness against the paper around it, 0 to 1, in the colour channel where the ink stands out most (faint blue ruling shows in red)."""
    if getattr(_LAST, "of", None) is not im:
        _LAST.is_ = _contrast(im); _LAST.is_.flags.writeable = False; _LAST.of = im
    return _LAST.is_


def _contrast(im: np.ndarray) -> np.ndarray:
    s = 8; small = cv2.resize(im, (max(1, im.shape[1] // s), max(1, im.shape[0] // s)), interpolation=cv2.INTER_AREA); bg = cv2.medianBlur(cv2.dilate(small, np.ones((5, 5), np.uint8)), 15)
    bg = cv2.resize(bg, (im.shape[1], im.shape[0]), interpolation=cv2.INTER_LINEAR).astype(np.float32); d = np.clip(1 - (im.astype(np.float32) + 1) / (bg + 1), 0, 1)
    if d.ndim == 2 or d.shape[2] != 3:
        return d.max(2)
    a, b, c = cv2.split(d); return cv2.max(cv2.max(a, b), c)


def region(im: np.ndarray) -> tuple[np.ndarray, float] | None:
    """Where the paper is, as a small mask, and the mask's scale. None when the picture is all paper.
    Starts at the big bright area and grows into shade: shaded paper is dark but smooth, a table top or a floor has a grain."""
    h, w = im.shape[:2]; k = 500 / max(h, w); s = cv2.resize(im, None, fx=k, fy=k, interpolation=cv2.INTER_AREA); v = cv2.GaussianBlur(s, (0, 0), 3).min(2); _, m = cv2.threshold(v, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((25, 25), np.uint8)); n, lab, st, _ = cv2.connectedComponentsWithStats(m)
    if n < 2:
        return None
    i = 1 + int(st[1:, 4].argmax()); x, y, ww, hh, a = st[i]; q = lab == i; outside = v[~q]
    if a < .25 * m.size or a < .7 * ww * hh or outside.size < .02 * m.size or np.median(v[q]) - np.median(outside) < 25:
        return None
    if (_contrast(s) > .15)[cv2.erode(q.astype(np.uint8), np.ones((9, 9), np.uint8)) > 0].mean() < .01:      # an empty white sheet under a scan of a coloured book page is brighter than the page; of 287 pages the ones written on have 2.5 % or more
        return None
    g = np.log(cv2.cvtColor(s, cv2.COLOR_BGR2GRAY).astype(np.float32) + 8); hp = g - cv2.GaussianBlur(g, (0, 0), 2.5); tex = cv2.GaussianBlur(np.abs(hp), (0, 0), 2.5); inner = cv2.erode(q.astype(np.uint8), np.ones((15, 15), np.uint8)) > 0
    calm = float(np.percentile(tex[inner], 40)) if inner.any() else .01; lo = cv2.GaussianBlur(np.exp(g), (0, 0), 4); shade = float(np.median(lo[inner])) / lo if inner.any() else np.ones_like(lo); out = q.astype(np.uint8)
    for most in (2.6, 1.8, 1.):                                 # the camera's own noise looks like grain in deep shade, so more is allowed there; less when that would swallow the whole picture
        smooth = (tex < 1.7 * calm * np.clip(shade, 1, most) + .002) | q; n, lab = cv2.connectedComponents(cv2.erode(smooth.astype(np.uint8), np.ones((5, 5), np.uint8))); ids = np.unique(lab[inner & (lab > 0)]); big = [j for j in ids if (inner & (lab == j)).sum() > .02 * inner.sum()]
        grown = cv2.dilate(np.isin(lab, big).astype(np.uint8), np.ones((5, 5), np.uint8)) | q.astype(np.uint8); grown = cv2.morphologyEx(np.pad(grown, 30), cv2.MORPH_CLOSE, np.ones((25, 25), np.uint8))[30:-30, 30:-30]; grown = cv2.morphologyEx(grown, cv2.MORPH_OPEN, np.ones((15, 15), np.uint8))
        hull = cv2.convexHull(np.argwhere(grown > 0)[:, ::-1].astype(np.int32)); out = np.zeros_like(grown); cv2.fillConvexPoly(out, hull, 1)      # paper has no holes and no dents; text and stamps do not count as grain
        if out.mean() < .97:
            break
    return out > 0, k


def _ridge(d: np.ndarray, L: int, tilt: float = 7., step: float = 1.4, gap: int = 4) -> np.ndarray:
    """Strength of thin, nearly horizontal lines: mean along the line minus the darker of the two sides."""
    best = np.zeros_like(d); d = np.minimum(d, .35)
    for a in np.arange(-tilt, tilt + .01, step):
        k = np.zeros((2 * gap + int(L * np.sin(np.radians(tilt))) + 5, L), np.float32); c = (k.shape[0] - 1) / 2; t = np.tan(np.radians(a)); x = np.arange(L) - (L - 1) / 2
        for i, y in enumerate(c + t * x):
            f = int(np.floor(y)); w = y - f; k[f, i] += 1 - w; k[f + 1, i] += w
        m = cv2.filter2D(d, -1, k / L, borderType=cv2.BORDER_REPLICATE); up = np.roll(m, gap, 0); dn = np.roll(m, -gap, 0); best = np.maximum(best, m - np.maximum(up, dn))
    return best


def curves(d: np.ndarray, least: float = .045) -> list[Curve]:
    """Long thin lines that run roughly left to right, pieces joined."""
    h, w = d.shape; L = max(25, w // 28); r = _ridge(d, L); top = (r >= cv2.dilate(r, np.ones((5, 1)))) & (r > least); n, lab, st, _ = cv2.connectedComponentsWithStats(cv2.dilate(top.astype(np.uint8), np.ones((3, 3), np.uint8)))
    P = []
    for i in range(1, n):
        x, y, ww, hh, area = st[i]
        if ww < .045 * w or hh > .35 * ww + 12:
            continue
        s = np.where(lab[y:y + hh, x:x + ww] == i, r[y:y + hh, x:x + ww], 0); j = s.argmax(0); g = s.max(0) > least; xs = np.arange(ww)[g]
        if len(xs) > .04 * w:
            P.append(np.stack([xs + x, j[g] + y], 1).astype(np.float64))
    P.sort(key=lambda p: -len(p)); out: list[np.ndarray] = []
    for p in P:                                               # join pieces of one line: the longer piece, drawn on, must meet the shorter one
        best = None; a0, a1 = p[0, 0], p[-1, 0]
        for k, q in enumerate(out):
            b0, b1 = q[0, 0], q[-1, 0]; over = min(a1, b1) - max(a0, b0); away = max(0., -over)
            if over > .3 * (a1 - a0) or away > .5 * w:
                continue
            f = np.polyfit(q[:, 0], q[:, 1], 1 if b1 - b0 < .35 * w or away > .25 * (b1 - b0) else 2); e = np.median(np.abs(np.polyval(f, p[:, 0]) - p[:, 1])); lim = 4 + .012 * away
            if e < lim and (best is None or e < best[0]):
                best = (e, k)
        if best:
            q = np.concatenate([out[best[1]], p]); out[best[1]] = q[np.argsort(q[:, 0], kind="stable")]
        else:
            out.append(p)
    return [Curve(p) for p in out]


def _terms(a: np.ndarray, v: np.ndarray, na: int, nv: int) -> np.ndarray:
    """Terms of the bend: zero at a = 0, so v is the place of the line in the middle of the page."""
    return np.stack([a ** i * v ** j for i in range(1, na + 1) for j in range(nv + 1)], -1)


@dataclass
class Bend:
    """across = v + bend(along, v), all in units of half the page."""
    c: np.ndarray
    na: int
    nv: int
    mid: tuple[float, float]
    s: float
    lim: tuple[float, float, float, float]                    # along from, to; v from, to: beyond them the bend goes on straight

    def __call__(self, along: np.ndarray, v: np.ndarray) -> np.ndarray:
        a = (along - self.mid[0]) / self.s; b = (v - self.mid[1]) / self.s; a0, a1, b0, b1 = self.lim; ac = np.clip(a, a0, a1); bc = np.clip(b, b0, b1); f = lambda x, y: _terms(x, y, self.na, self.nv) @ self.c; e = 1e-3; z = f(ac, bc)
        da = (f(ac + e, bc) - f(ac - e, bc)) / (2 * e); db = (f(ac, bc + e) - f(ac, bc - e)) / (2 * e); return v + self.s * (z + da * (a - ac) + db * (b - bc))


def fit(C: list[Curve], along: float, across: float, min_len: float) -> tuple[Bend | None, list[Curve], float]:
    """One smooth bend for all lines. Lines that do not follow it are dropped."""
    C = [c for c in C if c.length >= min_len]
    if not C:
        return None, [], 0.
    mid = (along / 2, across / 2); s = max(along, across) / 2; keep = C; coef = None; na, nv = 1, 0
    A = [((c.p[:, 0] - mid[0]) / s, (c.p[:, 1] - mid[1]) / s) for c in C]; idx = list(range(len(C))); v = []
    slope = np.median([np.polyfit(a, b, 1)[0] for a, b in A if np.ptp(a) > 0]) if A else 0.
    v = [float(np.median(b - slope * a)) for a, b in A]; res = np.zeros(len(C))
    pw = [np.stack([a ** i for i in range(1, 5)], -1) for a, _ in A]; size = [len(a) for a, _ in A]      # powers of the place along the line; a line has one v, so its terms are these times a few numbers
    for stage, (na, nv) in enumerate(((1, 1), (2, 1), (3, 2), (3, 3), (4, 3), (4, 3))):
        nv = min(nv, max(0, len(idx) - 2)); na = min(na, 2) if len(idx) < 2 else na; j = np.arange(nv + 1); n = [size[i] for i in idx]
        Q = np.concatenate([pw[i][:, :na] for i in idx]); Y = np.concatenate([A[i][1] for i in idx]); w = np.repeat([1 / np.sqrt(m + 50) for m in n], n)
        for _ in range(4):
            u = np.array([v[i] for i in idx]); X = (Q[:, :, None] * np.repeat(u[:, None] ** j, n, 0)[:, None, :]).reshape(len(Q), -1); y = Y - np.repeat(u, n); e = np.ones(len(y))
            for _ in range(2):
                W = X * (w * e)[:, None]; coef = np.linalg.solve(W.T @ W + .004 ** 2 * np.eye(X.shape[1]), W.T @ (y * w * e)); r = np.abs(X @ coef - y) * s; e = 1 / np.sqrt(1 + (r / 2.) ** 2)
            K = coef.reshape(na, nv + 1)
            for i in range(len(C)):                           # place of every line, also the dropped ones: they may come back
                t = v[i]; b = A[i][1]; q = pw[i][:, :na]
                for _ in range(3):
                    t = float(np.clip(np.median(b - q @ (K @ t ** j)), -4., 4.))      # a line that does not belong runs away with the powers
                v[i] = t; res[i] = np.median(np.abs(q @ (K @ t ** j) + t - b)) * s
        lim = (12, 7, 4, 3, 2.5, 2.5)[stage]; good = [i for i in range(len(C)) if res[i] < max(lim, 1.5 * np.median(res[idx]))]; idx = good if len(good) >= max(2, .5 * len(idx)) else idx
    a = np.concatenate([A[i][0] for i in idx]); b = Bend(coef, na, nv, mid, s, (float(a.min()), float(a.max()), min(v[i] for i in idx), max(v[i] for i in idx)))
    for i in idx:
        C[i].v = v[i] * s + mid[1]
    return b, [C[i] for i in idx], float(np.median(res[idx]))


def _merge(v: list[float], near: float) -> list[float]:
    out: list[float] = []
    for x in sorted(v):
        if out and x - out[-1] < near:
            out[-1] = (out[-1] + x) / 2
        else:
            out.append(x)
    return out


def text_tilt(d: np.ndarray) -> float:
    """Tilt of a page with no printed lines: the angle where the rows of ink are sharpest."""
    b = cv2.resize((d > .25).astype(np.float32), None, fx=600 / d.shape[1], fy=600 / d.shape[1], interpolation=cv2.INTER_AREA); h, w = b.shape; best = (0., 0.)
    for step, span in ((1., 7.), (.2, 1.)):
        c = best[1]
        for a in np.arange(c - span, c + span + .01, step):
            r = cv2.warpAffine(b, cv2.getRotationMatrix2D((w / 2, h / 2), a, 1), (w, h)).sum(1); q = float((np.diff(r) ** 2).sum())
            if q > best[0]:
                best = (q, float(a))
    return best[1]


def lean(im: np.ndarray, most: float = 7., clear: float = 1.35) -> tuple[float, float]:
    """A page photographed at a slant: degrees to turn it so that its lines run level or upright (-45 to 45), and how much sharper its rows of ink then are than at the best angle near level.
    0 for a page that is level to within `most` degrees; `flatten` undoes that much by itself. Level and upright count the same here, because the quarter turns are settled afterwards."""
    k = 600 / max(im.shape[:2]); s = cv2.resize(im, None, fx=k, fy=k, interpolation=cv2.INTER_AREA) if k < 1 else im; d = np.minimum(_contrast(s), .35); R = region(s)
    if R is not None:                                         # the edge of the paper and the table around it are no writing
        m = cv2.resize(R[0].astype(np.uint8), (d.shape[1], d.shape[0]), interpolation=cv2.INTER_NEAREST); d = d * cv2.erode(np.pad(m, 1), np.ones((15, 15), np.uint8))[1:-1, 1:-1]
    h, w = d.shape; n = int(np.hypot(h, w)) + 2

    def sharp(a: float) -> float:
        M = cv2.getRotationMatrix2D((w / 2, h / 2), a, 1); M[:, 2] += ((n - w) / 2, (n - h) / 2); r = cv2.warpAffine(d, M, (n, n)); return max(float((np.diff(r.sum(i)) ** 2).sum()) for i in (0, 1))
    A = np.arange(-45, 45, 1.); q = np.array([sharp(a) for a in A]); i = int(q.argmax()); far = np.abs(A) > most; more = float(q[i] / max(q[~far].max(), 1e-6))
    if not far[i] or more < clear:
        return 0., more
    F = A[i] + np.arange(-.8, .81, .2); return float(F[int(np.argmax([sharp(a) for a in F]))]), more


def levelled(im: np.ndarray, a: float) -> np.ndarray:
    """The whole picture turned by `a` degrees, nothing cut off; the new corners get the colour of the paper."""
    h, w = im.shape[:2]; c, s = abs(np.cos(np.radians(a))), abs(np.sin(np.radians(a))); W, H = int(w * c + h * s) + 1, int(h * c + w * s) + 1; M = cv2.getRotationMatrix2D((w / 2, h / 2), a, 1); M[:, 2] += ((W - w) / 2, (H - h) / 2)
    return cv2.warpAffine(im, M, (W, H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_CONSTANT, borderValue=[float(v) for v in np.percentile(im[::8, ::8].reshape(-1, im.shape[2]), 70, 0)])


def flatten(im: np.ndarray, work: int = 1500) -> Flat:
    """im: colour picture, upright to within a few degrees."""
    h, w = im.shape[:2]; k = work / max(h, w); s = cv2.resize(im, None, fx=k, fy=k, interpolation=cv2.INTER_AREA); d = contrast(s); sh, sw = d.shape
    BH, H, rh = fit(curves(d), sw, sh, .25 * sw); BV, V, rv = fit(curves(d.T.copy()), sh, sw, .2 * sh)
    if BH is None and BV is None:
        t = text_tilt(d)
        if abs(t) < .15:
            return Flat(im, "as_is")
        return Flat(cv2.warpAffine(im, cv2.getRotationMatrix2D((w / 2, h / 2), t, 1), (w, h), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE), "turned", bend=abs(np.radians(t)) * w / 2)
    g = 24; u, v = np.meshgrid(np.linspace(0, sw - 1, sw // g + 2), np.linspace(0, sh - 1, sh // g + 2)); x, y = u.copy(), v.copy()
    turn = lambda B: float(B.c[0]) if B is not None else 0.
    for _ in range(12):                                       # where the two families of lines cross
        x = BV(y, u) if BV is not None else u - turn(BH) * (y - sh / 2); y = BH(x, v) if BH is not None else v - turn(BV) * (x - sw / 2)
    move = float(np.percentile(np.hypot(x - u, y - v), 98)); mx = cv2.resize((x / k).astype(np.float32), (w, h), interpolation=cv2.INTER_CUBIC); my = cv2.resize((y / k).astype(np.float32), (w, h), interpolation=cv2.INTER_CUBIC)
    # cv2.resize lines up dot centres, our grid lines up the ends: put the ends right
    gx = np.linspace(0, x.shape[1] - 1, w, dtype=np.float32); gy = np.linspace(0, x.shape[0] - 1, h, dtype=np.float32); G = np.meshgrid(gx, gy); mx = cv2.remap((x / k).astype(np.float32), G[0], G[1], cv2.INTER_LINEAR); my = cv2.remap((y / k).astype(np.float32), G[0], G[1], cv2.INTER_LINEAR)
    out = cv2.remap(im, mx, my, cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE); r = [q for q, b in ((rh, BH), (rv, BV)) if b is not None]
    return Flat(out, "lines", [q / k for q in _merge([c.v for c in H], 5)], [q / k for q in _merge([c.v for c in V], 5)], move / k, max(r) / k)


if __name__ == "__main__":
    import sys, time, os
    for f in sys.argv[2:]:
        a = cv2.imread(f); t = time.time(); r = flatten(a); t = time.time() - t; o = r.im.copy()
        for y in r.H: cv2.line(o, (0, int(y)), (o.shape[1], int(y)), (0, 0, 255), 2)
        for x in r.V: cv2.line(o, (int(x), 0), (int(x), o.shape[0]), (255, 0, 0), 2)
        n = os.path.basename(f).rsplit(".", 1)[0]; q = 900 / max(o.shape[:2]); cv2.imwrite(f"{sys.argv[1]}/{n}.jpg", cv2.resize(o, None, fx=q, fy=q, interpolation=cv2.INTER_AREA)); print(f"{n:28s} {r.how:7s} lines {len(r.H)}+{len(r.V)} moved {r.bend:.0f} left {r.left:.2f} dots, {t:.2f} s", a.shape)
