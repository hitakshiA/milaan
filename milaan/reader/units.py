"""Units seen by a look at one line alone: "Cum", "Sq.m", "Nos". No sum proves a word, so these looks are what a unit rests on."""
from __future__ import annotations
import re
from ..links import _UNIT, norm_unit

FAR = .03                                                     # of the height of the page: a unit stands higher or lower in its box than the figures, but not further away than this
KNOWN = set(_UNIT.values())


def shown(reads: list[dict]) -> list[tuple[str, float, float]]:
    """(unit, x, y) of every small look that shows a unit and nothing else but perhaps a figure before it."""
    out = []
    for r in reads:
        if r["kind"] in ("line", "cell", "unit") and r.get("box") and r.get("finish") != "error" and r.get("view") in (None, "words", "words2", "near") and len(r["text"]) < 60:
            t = re.sub(r"\s+", " ", re.sub(r"<[^>]*>", " ", r["text"])).strip(" |"); w = re.sub(r"^[\d\s.,]+", "", t)
            if 0 < len(w) < 14 and (u := norm_unit(w)) in KNOWN:
                out.append((u, (r["box"]["x0"] + r["box"]["x1"]) / 2, (r["box"]["y0"] + r["box"]["y1"]) / 2))
    return out


def by_line(lines: dict[object, list[tuple[float, float]]], units: list[tuple[str, float, float]]) -> dict[object, set[str]]:
    """Every unit that was seen goes to the line nearest to it. lines: name of the line -> places (x, y) of its figures; the figure next to the unit says how high the line is there, even on a crooked sheet."""
    out: dict[object, set[str]] = {}; names = list(lines)
    for u, x, y in units:
        d = sorted((abs(y - min(P, key=lambda p: abs(p[0] - x))[1]), i) for i, P in enumerate(lines.values()) if P)
        if d and d[0][0] < FAR and (len(d) < 2 or d[0][0] < .4 * (d[0][0] + d[1][0])):      # half way between two lines it may belong to either
            out.setdefault(names[d[0][1]], set()).add(u)
    return out
