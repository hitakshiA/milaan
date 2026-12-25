"""Where the columns of a written-out table stand on the page.

The reading of the whole page gives the table, not its places. Some figures get a place from a look of their own; a column without a single one has none. Counting columns between two known ones goes wrong as soon as widths differ. The ink knows better: in the rows whose height is known, writing stands above writing. Which stretch of ink is which column follows from the order of the columns and from how wide the figures there have to be: 248792.00 needs nine signs, 24.00 five."""
from __future__ import annotations
import re
import numpy as np
from ..solve.figures import value
from .ink import Piece


def columns(cells: list[dict[int, str]], n: int, seen: list[tuple[object, float, float]], lines: dict[int, list[tuple[float, float]]], runs: list[Piece], z: float, sign: float, size: tuple[int, int]) -> tuple[dict[int, float], float]:
    """cells: for every row, column -> the figure in it. seen: figures that were read by themselves, with their place. lines: row -> places (x, y) known to lie on it. All places run from 0 to 1; z is the usual height of the writing and sign the width of one digit, in dots.
    Returns the middle of every column that can be told, and how much the lines slope: of all slopes a sheet on a scanner can have, the one that explains the ink best.
    A figure seen at a place is evidence for the column, not proof: the same figure often stands three times in one row."""
    best = (0., {}, 0.)
    for k in sorted(np.arange(-12, 13) * .0025, key=abs):     # the straight one first: another has to be better
        s, at = _columns(cells, n, seen, {i: float(np.median([y - k * x for x, y in P])) for i, P in lines.items()}, k, runs, z, sign, size)
        if s > best[0] + 1e-6:
            best = (s, at, float(k))
    return best[1], best[2]


def _columns(cells, n, seen, lines, tilt, runs, z, sign, size) -> tuple[float, dict[int, float]]:
    W, H = size; I = [i for i in lines if any(cells[i].values())]
    if len(I) < 3:
        return 0., {}
    segs: dict[int, list[list[float]]] = {}; near: dict[int, list[tuple[object, float]]] = {}
    for i in I:                                               # the writing on the line of this row, words that belong together joined
        S: list[list[float]] = []; y = lambda p: (lines[i] + tilt * p.cx / W) * H
        for p in sorted((p for p in runs if (abs(p.cy - y(p)) < .55 * z if p.h < 1.9 * z else p.h < 5 * z and p.y0 < y(p) - .2 * z and p.y1 > y(p) + .2 * z)), key=lambda p: p.x0):      # a figure ticked with a pen is taller than the line
            off = abs(p.cy - y(p)) / z if p.h < 1.9 * z else .4
            if S and p.x0 - S[-1][1] < .45 * z:
                S[-1][1:] = max(S[-1][1], p.x1), max(S[-1][2], off)
            else:
                S.append([p.x0, p.x1, off])
        segs[i] = S; near[i] = [(v, x * W) for v, x, y in seen if abs(y - tilt * x - lines[i]) * H < .6 * z]
    cover = np.zeros(int(W) + 2)
    for S in segs.values():
        for a, b, _ in S:
            cover[max(0, int(a)):int(b) + 1] += 1
    on = cover >= max(2., .25 * len(I)); edge = np.flatnonzero(np.diff(np.r_[0, on.astype(int), 0])); T = [(a, b) for a, b in zip(edge[::2], edge[1::2]) if b - a > .25 * z]      # stretches where rows have writing above each other
    if not T:
        return 0., {}
    at = lambda i, t: max((s for s in segs[i] if min(s[1], t[1]) > max(s[0], t[0])), key=lambda s: min(s[1], t[1]) - max(s[0], t[0]), default=None); C = [c for c in range(n) if any(cells[i].get(c) for i in I)]; num = {(i, c): value(t) if t[-1].isdigit() else None for i in I for c, t in cells[i].items() if t}

    def fits(c: int, t: tuple[int, int]) -> float:
        s, m, low = 0., 0, 0.
        for i in I:
            x = cells[i].get(c); g = at(i, t); V = {v for v, p in near[i] if t[0] - .5 * z < p < t[1] + .5 * z}
            if x:
                m += 1; w = (g[1] - g[0]) / (len(x) * sign) if g else 0.; s += -.6 if g is None else 1. if (.35 < w < 2.6 if not x[-1].isdigit() else .6 < w < 1.6 if len(x) > 2 else .35 < w < 1.5) else -.5; low += .3 * g[2] if g else 0.; s += 1.5 if num[i, c] in V else -1. if V else 0.
            elif g and g[1] - g[0] > 1.2 * z:
                s -= .4
        return s - low if s >= .5 * m else -1e6                  # writing off the line counts a little less, so that of two slopes the nearer one wins
    best = np.zeros((len(C) + 1, len(T) + 1)); way = np.zeros((len(C) + 1, len(T) + 1), int)
    for a, c in enumerate(C, 1):
        for b in range(1, len(T) + 1):
            o = (best[a - 1, b], best[a, b - 1], best[a - 1, b - 1] + fits(c, T[b - 1])); way[a, b] = int(np.argmax(o)); best[a, b] = o[way[a, b]]
    a, b, out = len(C), len(T), {}
    while a and b:
        if way[a, b] == 2:
            c, t = C[a - 1], T[b - 1]; M = [(g[0] + g[1]) / 2 for i in I if cells[i].get(c) and (g := at(i, t)) and g[1] - g[0] < 2.6 * len(cells[i][c]) * sign]; out[c] = round(float(np.median(M) if M else (t[0] + t[1]) / 2) / W, 5); a, b = a - 1, b - 1
        elif way[a, b] == 1:
            b -= 1
        else:
            a -= 1
    return float(best[-1, -1]), out


def numbers(row: list[str], figs: list[int], item: int | None, figure) -> dict[int, str]:
    """The figures of one row, and its short words. The number of the item and the unit are no figures anybody adds up, but they take a column each, and that helps to tell the others apart."""
    out = {c: figure(row[c]) for c in figs}
    if item is not None and (m := re.fullmatch(r"\W*(\d{1,3})\W*", re.sub(r"<[^>]*>", "", row[item]))):
        out[item] = m[1]
    for c, t in enumerate(row):
        if c not in figs and c != item and 1 < len(t := re.sub(r"<[^>]*>", "", t).strip()) < 9 and re.search(r"[^\W\d_]", t):
            out[c] = t
    return out
