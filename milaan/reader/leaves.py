"""One photo, one page.

A thick book does not lie flat, so a photo of one page often shows half of the page beside it. Read as one picture, the headings run "Contents | Reference | Date | Description | Number ..." and Patram goes round in circles, or puts sizes of one page to words of the other.
Patram is asked to point at the headings of the form. "Contents" near the left edge, and once more to the right of it: two pages. The form is always built alike, so the distance between its headings says roughly where the fold is; the ruled lines that end and begin there say it exactly.
What is left of the page beside it is cut off: that page has a photo of its own. Two whole pages in one photo become two pages.
"""
from __future__ import annotations
import re
import cv2
import numpy as np
from .look import Job, Patram, away
from .point import points
from .prompts import PAGE, POINT
from .table import rulings

LONG = 1000
WHOLE = (0., 1.)


HEADS = {"Contents": r"cont|tents?\b|\bents\b|>\s*7\s*</td><td>\s*8\s*<|>\s*6\s*</td><td>\s*7\s*<", "Full description": r"descr|full|work", "Reference to last Measurement": r"\bre[fl]|last|meas|ference"}      # also what a fold leaves of them, and the printed numbers of the columns below


def _sure(patram: Patram, J: list[Job]) -> list:
    L = patram.many(J)
    if any(away(l) for l in L):                               # not asked is not the same as one page in the photo
        raise ConnectionError("Patram did not answer")
    return L


def _ask(im: np.ndarray, patram: Patram, Q: list[tuple[str, float, float]]) -> list[list[float]]:
    """Where these headings stand, each looked for in a part of the width. Asked for a heading that is not there, Patram may point all the same: so the place it points at is read, and must say that heading."""
    small = lambda q: cv2.resize(q, None, fx=k, fy=k, interpolation=cv2.INTER_AREA) if (k := LONG / max(q.shape[:2])) < 1 else q; h, w = im.shape[:2]
    A = _sure(patram, [Job(small(im[:, int(a * w):max(int(a * w) + 8, int(b * w))]), POINT.format(t), 120, False) for t, a, b in Q]); P = [(i, a + (b - a) * x, y) for i, ((_, a, b), l) in enumerate(zip(Q, A)) if l.finish != "error" for x, y in points(l.text)]
    near = [im[int(max(0, y - .08) * h):int((y + .08) * h) + 8, int(max(Q[i][1], x - .09) * w):int(min(Q[i][2], x + .09) * w) + 8] for i, x, y in P]; T = _sure(patram, [Job(small(q), PAGE, 110, False) for q in near])
    return [[x for (j, x, _), l in zip(P, T) if j == i and re.search(HEADS[t], l.text, re.I)] for i, (t, _, _) in enumerate(Q)]


def _fold(im: np.ndarray, lo: float, hi: float, about: float) -> float:
    """The place between lo and hi where the most ruled lines end or begin and the fewest run through."""
    h, w = im.shape[:2]; S = [(s.a / w, s.b / w, s.at / h) for s in rulings(im)[0] if s.b - s.a > .03 * w]; best = (0., about); many = lambda L: len({round(s[2] / .01) for s in L})
    for x in np.arange(lo, hi, .002):
        v = many(s for s in S if abs(s[1] - x) < .007) + many(s for s in S if abs(s[0] - x) < .007) - 2 * many(s for s in S if s[0] < x - .02 and s[1] > x + .02) - 6 * abs(x - about)
        if v > best[0]:
            best = (v, float(x))
    return best[1]


def leaves(im: np.ndarray, patram: Patram) -> list[tuple[float, float]]:
    """The parts of the width that are pages of their own, left to right. [(0, 1)] for a photo of one page."""
    C = _ask(im, patram, [("Contents", 0., 1.)])[0]
    if not C:
        return [WHOLE]
    c = C[0]
    if c > .5:                                                # it may have pointed at the second page first
        C = _ask(im, patram, [("Contents", 0., c - .3)])[0]; c = C[0] if C else c
    a = c + .03; again, words, last = _ask(im, patram, [("Contents", a, 1.), ("Full description", a, 1.), ("Reference to last Measurement", a, 1.)])
    d = next((x for x in again if x > c + .25), None)
    if d is not None:                                         # c and d: the same heading on the left and on the right page
        s = d - next((x for x in words if c < x < d - .1), d - .36); p, q = sorted((d - 1.40 * s, c + .36 * s)); f = _fold(im, p - .01, q + .01, (p + q) / 2)
        return [(0., f), (f, 1.)] if c - s > .04 else [(f, 1.)]
    if words and last and words[0] > last[0] + .04:           # the words of the next page begin after the last column of this one
        g = last[0] - c; return [(0., _fold(im, last[0] + .15 * g, min(last[0] + .7 * g, words[0] - .01), last[0] + .4 * g))]
    return [WHOLE]
