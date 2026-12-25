"""The checker's pen.

Whoever checks a typed bill goes over it with a red, green or blue pen: a tick at a figure that is right, a ring round one that is not, and the right one written beside it. The typed figure still multiplies out, so no sum notices that it no longer counts.
Here only the ink is kept that is neither the colour of the paper nor the grey of the type. Every piece of it that stands close to a typed figure is cut out alone and read. It never takes the place of the typed figure: which of the two counts is for a person to say (build/pens.py)."""
from __future__ import annotations
import re
import cv2
import numpy as np
from ..solve.figures import DEVANAGARI
from .ink import pieces

STRONG = 30                                                   # how far the colours of a dot lie apart, of 255, once the paper around it is white
FAR = 3.2                                                     # how far above or below the typed figure a correction stands, in heights of that figure


def coloured(im: np.ndarray) -> np.ndarray:
    """1 where there is coloured ink. The paper around every dot is taken as white first, so a yellow photo has no ink of its own."""
    h, w = im.shape[:2]; k = min(1., 900 / max(h, w)); small = cv2.resize(im, None, fx=k, fy=k, interpolation=cv2.INTER_AREA); paper = cv2.resize(cv2.medianBlur(small, 41), (w, h), interpolation=cv2.INTER_LINEAR)
    r = np.clip(im.astype(np.float32) * 255 / np.maximum(paper, 40), 0, 255); return ((r.max(2) - r.min(2) > STRONG) & (r.min(2) < 215)).astype(np.uint8)


def beside(im: np.ndarray, typed: list[tuple[float, float, float, float]]) -> list[tuple[tuple, np.ndarray]]:
    """Pieces of coloured writing close to typed figures (boxes in dots), each as its place and a picture with nothing else on it."""
    if not typed:
        return []
    m = coloured(im); z = float(np.median([y1 - y0 for _, y0, _, y1 in typed])); own = [float(m[int(y0):int(y1) + 1, int(x0):int(x1) + 1].mean()) for x0, y0, x1, y1 in typed]
    if z < 6 or np.median(own) > .12:                         # the typed figures are in colour themselves
        return []
    out = []
    for p in pieces(m, 1.4):
        if not (.7 * z < p.h < 6 * z and .8 * z < p.x1 - p.x0 < 20 * z) or not any(near((p.x0, p.y0, p.x1, p.y1), t) for t in typed):
            continue
        e = .35 * p.h; x0, y0, x1, y1 = (int(max(0, v)) for v in (p.x0 - e, p.y0 - e, p.x1 + e, p.y1 + e)); keep = cv2.dilate(m[y0:y1, x0:x1], np.ones((3, 3), np.uint8)); a = im[y0:y1, x0:x1].copy(); a[keep == 0] = 255
        if min(a.shape[:2]) > 5:
            out.append(((p.x0, p.y0, p.x1, p.y1), a))
    return out


def near(a: tuple, t: tuple) -> bool:
    """Does this writing stand at the typed figure t: over or under it, or right beside it?"""
    z = max(t[3] - t[1], 1e-9); up = max(a[1] - t[3], t[1] - a[3], 0); side = max(a[0] - t[2], t[0] - a[2], 0); return up < FAR * z and side < .4 * z or side < 3 * z and abs((a[1] + a[3]) / 2 - (t[1] + t[3]) / 2) < z


def said(text: str) -> str:
    """What a piece of coloured writing holds when it is a figure: two digits or more, seen or not ("?"). A tick reads as 1, a ring as 0, a broken tick as 1.1."""
    t = re.sub(r"[^\d?.]", "", text.translate(DEVANAGARI)); return t if sum(c.isdigit() or c == "?" for c in t) > 1 and set(t) - set("1.") and set(t) - set("1.?") | (set() if "??" not in t else {"?"}) else ""
