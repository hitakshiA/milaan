"""When the boxes of a page can't be found: other versions of the same picture, and which of them to believe.

Patram's look at the whole page still reads faded, small or dirty paper that our cutting of lines and boxes fails on. So the two check each other: the look at the page says how many boxes hold something and how many columns there are.
If our cutting finds far fewer, or far more, the page is cut again on a repaired picture, and the version that agrees best stays. Only the picture changes; what is written is still read from the ink, box by box.
"""
from __future__ import annotations
from collections.abc import Iterator
import cv2
import numpy as np
from .flat import contrast

ENOUGH = .62                                                  # good papers score .7 to 1
SURE = .66                                                    # a repaired picture has to fit this well, or the original stays
LEAST = 12                                                    # smaller tables say too little about the page


def told(text: str) -> tuple[int, int]:
    """Filled boxes and columns, by the look at the whole page. The heading and rows that only hold one long sentence do not count."""
    from .led import spread
    import re
    n, best = 0, (0, 0)
    for tb in re.findall(r"<table[^>]*>(.*?)(?:</table>|$)", text, re.S):
        R = [r for head, r in spread(tb) if not head]; k = sum(bool(c) for r in R[1:] for c in r); w = [len(r) for r in R]; n += k
        if k > best[0] and w:
            best = (k, max(set(w), key=w.count))
    return n, best[1]


def agree(grids: list, want: tuple[int, int]) -> float:
    """0 to 1: do the boxes we cut and the page as it was read tell of the same table?"""
    n, cols = want; have = [(sum(p is not None for r in g.cells[g.head:] for p in r), len(g.x) - 1) for g in grids]; k = sum(a for a, _ in have)
    if not k:
        return 0.
    off = abs(max(have)[1] - cols); return min(1., k / n) * (1. if off < 2 else .6 if off == 2 else .3) * (1. if k < 2 * n else .8)      # pieces of a sentence also fill boxes, so more than told is no fault


def lift(im: np.ndarray, want: float = .62) -> np.ndarray:
    """Pale ink made dark again, the paper left as it is."""
    s = 8; h, w = im.shape[:2]; bg = cv2.medianBlur(cv2.dilate(cv2.resize(im, (max(1, w // s), max(1, h // s)), interpolation=cv2.INTER_AREA), np.ones((5, 5), np.uint8)), 15); bg = cv2.resize(bg, (w, h), interpolation=cv2.INTER_LINEAR).astype(np.float32)
    ink = float(np.clip(np.percentile(contrast(im), 98), .04, .9)); g = float(np.clip(np.log(1 - want) / np.log(1 - ink), 1, 5)); return np.clip(bg * np.clip((im.astype(np.float32) + 1) / (bg + 1), .02, 1) ** g, 0, 255).astype(np.uint8)


def _sized(im: np.ndarray, long: int) -> np.ndarray:
    k = long / max(im.shape[:2]); return cv2.resize(im, None, fx=k, fy=k, interpolation=cv2.INTER_CUBIC if k > 1 else cv2.INTER_AREA)


def versions(im: np.ndarray) -> Iterator[tuple[str, np.ndarray, np.ndarray]]:
    """(what was done, the picture to find lines on, the picture to read from), the gentlest first."""
    soft = lambda a, s: cv2.GaussianBlur(a, (0, 0), s); small = max(im.shape[:2]) < 1500; read = _sized(im, 2200) if small else im
    yield "softened", soft(im, 1.4 if not small else .9), im
    pale = lift(im); yield "darkened", pale, pale
    a = _sized(im, 1700); b = lift(a); yield "resized", a, a
    yield "resized and darkened", b, b
    p = lift(soft(im, 1.2)); yield "softened and darkened", p, pale
    if small:
        yield "enlarged", read, read; q = lift(soft(read, 1.)); yield "enlarged and darkened", q, lift(read)
