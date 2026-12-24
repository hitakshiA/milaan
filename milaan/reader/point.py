"""Point, zoom in, read again.

The reading of the whole page mostly has every figure right, but it does not say where one stands. Our own cutting says where writing is, and misses some of it: a rate written across a line, a figure that touches its neighbour. A figure known only from the reading of the whole page can't be shown to anybody, and one reading is not a second witness.
For each of those Patram is asked to point at it, first on the whole page and then once more on the part it pointed at. The writing nearest to that point is read alone, without the rest of the page. What comes out is a place and an independent look. When the look says something else, that counts too."""
from __future__ import annotations
import re
from collections import Counter, defaultdict
from dataclasses import dataclass
from difflib import SequenceMatcher
from ..solve.figures import DEVANAGARI, clean, value

SMALL = ("cell", "line", "print", "found", "across", "rate", "led")      # looks at a piece of the page, not at all of it
TOKEN = re.compile(r"\d[\d,]*(?:\s?[.=\-:]\s?\d{1,3}(?!\d))?|\.\d+")
DAY = re.compile(r"\b\d{1,2}\s?[-/.]\s?\d{1,2}\s?[-/.]\s?(?:\d{4}|\d{2})\b")


def digits(t: str) -> str:
    return re.sub(r"\D", "", t)


def amounts(t: str) -> list[tuple[str, object]]:
    """Every figure in a text, as written and as a number. 7909-12 and 87470=00 are how people write 7909.12 and 87470.00."""
    out = []
    for m in TOKEN.finditer(DAY.sub(" ", re.sub(r"<[^>]*>", " ", t or "").translate(DEVANAGARI))):
        s = re.sub(r"\s?[=\-:]\s?(?=\d{1,3}$)", ".", m[0]); v = value(clean(s))
        if v is not None:
            out.append((m[0], v))
    return out


def alike(a: str, b: str) -> float:
    """How much two readings of one figure have in common, 0 to 1. The digits count, not the point."""
    x, y = digits(a), digits(b); return 1. if x == y and x else SequenceMatcher(None, x, y, False).ratio() if x and y else 0.


def close(said: str, read: str) -> bool:
    """Can the two be one figure, misread once? Short figures share digits by chance, so they have to be the same."""
    a, b = digits(said), digits(read); n = max(len(a), len(b)); return a == b if min(len(a), len(b)) < 4 else abs(len(a) - len(b)) < 2 and alike(a, b) >= (.74 if n < 6 else .8)


def cut_off(said: str, read: str) -> bool:
    """Is this look only a part of the figure? 2.94 of 952.94: the box was too narrow."""
    a, b = digits(said), digits(read); return 0 < len(b) < len(a) and (a.startswith(b) or a.endswith(b))


def points(t: str) -> list[tuple[float, float]]:
    """<points coords="1 1 830 683 2 512 690">28040.50</points>: number of the picture, then number, x and y of every point, in thousandths."""
    out: list[tuple[float, float]] = []
    for c in re.findall(r'coords="([\d ]+)', t):
        n = [int(x) for x in c.split()][1:]
        for i in range(0, len(n) - 2, 3):
            p = (n[i + 1] / 1000, n[i + 2] / 1000)
            if p[0] <= 1 and p[1] <= 1 and all(abs(p[0] - q[0]) + abs(p[1] - q[1]) > .012 for q in out):
                out.append(p)
    return out


@dataclass
class Want:
    """A figure of the whole-page reading that no small look has shown yet."""
    text: str
    v: object
    times: int                                                # how often the page has it
    cell: tuple[int, int, int] | None                         # its table, row and column, when it stands there once


def places(reads: list[dict]) -> dict[object, list[dict]]:
    """Number -> the places where a small look saw it."""
    out: dict[object, list[dict]] = defaultdict(list)
    for r in reads:
        if r["kind"] in SMALL and r.get("box") and r["finish"] != "error" and r["box"]["y1"] - r["box"]["y0"] < .12:
            for v in {v for _, v in amounts(r["text"])}:
                b = r["box"]; cx, cy = (b["x0"] + b["x1"]) / 2, (b["y0"] + b["y1"]) / 2
                if not any(q["x0"] - .01 <= cx <= q["x1"] + .01 and q["y0"] - .004 <= cy <= q["y1"] + .004 for q in out[v]):
                    out[v].append(b)
    return out


def wanted(reads: list[dict], most: int = 40) -> list[Want]:
    """The figures with three digits or more that are still without a look of their own. Shorter ones stand too often on a page to be pointed at; they get their place from the rest of the row."""
    from .printed import _tables, figure
    page = next((r for r in reads if r["kind"] == "page"), None)
    if page is None:
        return []
    at: dict[object, list[tuple[str, tuple[int, int, int]]]] = defaultdict(list)
    for l in _tables(page["text"]):
        for i, row in enumerate(l.rows):
            for c, t in enumerate(row):
                alone = bool(figure(t))
                for s, v in amounts(t):
                    if 2 < len(digits(s)) < 12 and (alone or re.search(r"[.=]\s?\d{1,3}$", s)):      # "100-125" and "M400" inside a sentence are no figures anybody adds up
                        at[v].append((s, (l.first, i, c)))
    have = places(reads); W = [Want(L[0][0], v, len(L), L[0][1] if len(L) == 1 else None) for v, L in at.items() if len(have.get(v, [])) < len(L)]; order = Counter(digits(w.text) for w in W); return sorted(W, key=lambda w: (order[digits(w.text)] > 1, w.times, -len(digits(w.text))))[:most]


def pointed(reads: list[dict]) -> list[tuple[str, list[dict]]]:
    """What the page said, and the looks at the place Patram pointed at."""
    G: dict[tuple, list[dict]] = defaultdict(list)
    for r in reads:
        if r["kind"] == "found" and r["finish"] != "error":
            G[(r["said"], r["box"]["x0"], r["box"]["y0"])].append(r)
    return [(k[0], L) for k, L in G.items()]
