"""Every figure back to the ink.

After the sums are done, each figure is looked up once more on its page: is there a small look, at one tight place, that says this very figure? Then that place is its box. This keeps two promises. What a person clicks shows the figure and not its neighbour. And a figure that only the reading of the whole page tells of, with no piece of ink that shows it alone, is not accepted, even when a sum calls for it: a model that writes down a table can also write down a figure that would fit.
"""
from __future__ import annotations
import re
from collections import defaultdict
from dataclasses import dataclass
from ..reader.point import SMALL, amounts, close
from ..solve.figures import DEVANAGARI
from ..types import Box, Figure, Paper, PaperKind, ProofKind, State
from .prove import WORDS, _item

UNSEEN = "only the reading of the whole page has it, no look at one place shows it"
UNSURE = "one of the numbers it was worked out with was seen only in the reading of the whole page"
TWICE = "the same writing was taken for the number in another column too"
MEANS = {"qty_this_bill": "size", "quantity": "size", "qty_upto_date": "size", "rate": "rate", "amount": "money", "upto_amount": "money"}
TIMES, ORDINAL = re.compile(r"\d{1,3}\s*[xX×]\s*\d{1,3}"), re.compile(r"\s?(?:st|nd|rd|th)\b", re.I)
TALL = .05                                                    # a figure is never higher than a twentieth of the page: such a box is a guess


@dataclass
class Seen:
    """A figure at one tight place, as one or more small looks have it."""
    v: object
    box: Box
    used: int = 0
    line: bool = False                                        # only the line is known, not the place in it
    sort: str = ""                                            # "times": a part of "1x1"; "th": a part of "1st". Both hold a 1, and neither is the 1 of another column

    @property
    def cx(self) -> float:
        return (self.box.x0 + self.box.x1) / 2

    @property
    def cy(self) -> float:
        return (self.box.y0 + self.box.y1) / 2


def seen(reads: list[dict]) -> tuple[dict[object, list[Seen]], list[tuple[Box, str]]]:
    """Number -> places that show it; and every small look with its box. A look that holds several figures is shared out over its width."""
    E: dict[object, list[Seen]] = defaultdict(list); near: list[tuple[Box, str]] = []; maybe: list[tuple[object, Box]] = []
    small = [r for r in reads if r["kind"] in SMALL and r.get("box") and r.get("finish") != "error" and r["box"]["y1"] - r["box"]["y0"] < .12]
    for r in sorted(small, key=lambda r: (r["box"]["x1"] - r["box"]["x0"]) * (r["box"]["y1"] - r["box"]["y0"])):      # the tightest place first
        t = re.sub(r"\s+", " ", re.sub(r"<[^>]*>", " ", r["text"]).translate(DEVANAGARI)).strip(); b = r["box"]; A = amounts(t); n = max(1, len(t)); at = 0
        if not A or len(t) > 160:
            continue
        near.append((Box(**b), t)); T = re.findall(r"<tr[^>]*>(.*?)(?=<tr|</table|$)", r["text"].translate(DEVANAGARI), re.S)
        if len(T) > 1:                                        # a look at a few lines, written down as a table: the line is known, the place in it is not
            h = (b["y1"] - b["y0"]) / len(T)
            for i, row in enumerate(T):
                row = re.sub(r"\s+", " ", re.sub(r"<[^>]*>", " ", row)).strip(); to = 0
                for s, v in amounts(row):
                    i0 = max(0, row.find(s, to)); to = i0 + len(s)
                    q = Box(page_id=b["page_id"], x0=b["x0"], y0=round(b["y0"] + i * h, 5), x1=b["x1"], y1=round(b["y0"] + (i + 1) * h, 5))
                    if not any(_on(s.box, q) > .5 for s in E[v]):
                        E[v].append(Seen(v, q, line=True, sort=_sort(row, i0, to)))
            continue
        for c in r.get("candidates", [])[1:]:                 # what this look also thought possible
            if c["p"] >= .04:
                maybe += [(v, Box(**b)) for _, v in amounts(re.sub(r"<[^>]*>", " ", c["text"].translate(DEVANAGARI)))]
        for s, v in A:
            i = max(0, t.find(s, at)); at = i + len(s); w = b["x1"] - b["x0"]
            alone = TIMES.fullmatch(t) or len(A) == 1 and len(t) < len(s) + 8
            x0, x1 = (b["x0"], b["x1"]) if alone else (b["x0"] + w * max(0, i - .6) / n, b["x0"] + w * min(n, at + .6) / n); cx, cy = (x0 + x1) / 2, (b["y0"] + b["y1"]) / 2
            if not any(q.box.x0 - .012 <= cx <= q.box.x1 + .012 and q.box.y0 - .004 <= cy <= q.box.y1 + .004 for q in E[v]):
                E[v].append(Seen(v, Box(page_id=b["page_id"], x0=round(x0, 5), y0=b["y0"], x1=round(x1, 5), y1=b["y1"]), sort=_sort(t, i, at)))
    for v, S in E.items():                                    # a line gives way to a tight look at the same line that says the same, then to one near it that had the figure as its second thought
        tight = [s for s in S if not s.line]; over = lambda s, q: s.box.x0 - .01 <= q.cx <= s.box.x1 + .01 and max(s.box.y0 - q.cy, q.cy - s.box.y1) < .4 * (s.box.y1 - s.box.y0)
        E[v] = S = [s for s in S if not s.line or not any(over(s, q) for q in tight)]
        for s in S:
            if s.line:
                q = min((q for w, q in maybe if w == v and abs((q.y0 + q.y1) / 2 - s.cy) < .05), key=lambda q: abs((q.y0 + q.y1) / 2 - s.cy), default=None)
                if q is not None:
                    s.box, s.line = q, False
    return E, near


def _sort(t: str, i: int, j: int) -> str:
    return "times" if any(m.start() <= i < m.end() for m in TIMES.finditer(t)) else "th" if ORDINAL.match(t[j:]) else ""


def _times(f: Figure | None) -> bool:
    return f is not None and bool(TIMES.fullmatch((f.text or "").strip()))


def _wide(b: Box | None) -> bool: return b is not None and b.x1 - b.x0 > .5


def _lines(L: list, E: dict) -> float:
    """A page without a grid of ours: its rows were only shared out evenly over the sheet. Where every row has a "1x1", those that were seen say how high the first and the last row stand. Gives the height of one row, or 0."""
    R = sorted({id(r): r for f, r in L if r is not None and f.field == "number" and _times(f) and _wide(f.box)}.values(), key=lambda r: r.order); Y = sorted({round(s.cy, 3) for S in E.values() for s in S if s.sort == "times"})
    if len(R) < 4 or len(Y) < .6 * len(R): return 0.
    step = (Y[-1] - Y[0]) / (len(R) - 1)
    for i, r in enumerate(R):
        for f in r.figures.values():
            if _wide(f.box): f.box = f.box.model_copy(update={"y0": round(max(0., Y[0] + (i - .5) * step), 5), "y1": round(min(1., Y[0] + (i + .5) * step), 5)})
    return step


def _on(a: Box, b: Box) -> float:
    """Share of the smaller box that lies in the other."""
    w = min(a.x1, b.x1) - max(a.x0, b.x0); h = min(a.y1, b.y1) - max(a.y0, b.y0); return 0. if w <= 0 or h <= 0 else w * h / max(1e-9, min((a.x1 - a.x0) * (a.y1 - a.y0), (b.x1 - b.x0) * (b.y1 - b.y0)))


def trace(papers: list[Paper], reads: dict[str, list[dict]]) -> None:
    P: dict[str, list[tuple[Figure, object]]] = defaultdict(list); done: set[int] = set()
    for p in papers:
        for r, L in [(None, p.fields.values()), *((r, r.figures.values()) for r in p.rows)]:
            for f in L:
                if f.box and (f.box.y0 >= f.box.y1 or f.box.x0 >= f.box.x1):      # a row that was carried on past the edge of the sheet
                    f.box = None
                page = f.box.page_id if f.box else r.page_id if r is not None else ""
                if id(f) not in done and f.field not in WORDS and f.field != "item_no" and f.value is not None and f.read_by == "patram" and page in reads:
                    done.add(id(f)); P[page].append((f, r))
    for page, L in P.items():
        E, near = seen(reads[page]); step = _lines(L, E); by: dict[object, list[tuple[Figure, object]]] = defaultdict(list)
        for f, r in L:
            by[f.value].append((f, r))
        def off(f: Figure, r, s: Seen) -> bool:               # the figure is there, but it is another one: the 1 of "1x1" or "1st", or it stands left of the number of pieces, or in the row below
            n = r.figures.get("number") if r is not None and f.field in ("length", "breadth", "depth", "quantity") else None
            return s.sort != ("times" if _times(f) else "") or _times(n) and n.box is not None and not _wide(n.box) and (s.cx <= (n.box.x0 + n.box.x1) / 2 or step > 0 and abs(s.cy - (n.box.y0 + n.box.y1) / 2) > .6 * step)
        def beside(f: Figure, r) -> None:                     # its own place is not known: the line is marked, right of the number
            n = r.figures.get("number") if r is not None else None
            if n is not None and n is not f and n.box is not None and _times(n) and not _wide(n.box): f.box = f.box.model_copy(update={"x0": n.box.x1, "x1": .97, "y0": round(max(0., n.box.y0 - .006), 5), "y1": round(min(1., n.box.y1 + .006), 5)})
        for v, F in by.items():
            S = E.get(v, []); rest = []; F.sort(key=lambda x: not _times(x[0]))
            for f, r in F:                                    # its box shows it
                b = f.box; C = [s for s in S if b is not None and b.y1 - b.y0 < TALL and (_on(s.box, b) > .45 or b.x0 - .01 <= s.cx <= b.x1 + .01 and b.y0 - .003 <= s.cy <= b.y1 + .003)]
                if C:
                    s = min(C, key=lambda s: (_wide(b) and off(f, r, s), s.used, abs(s.cx - (b.x0 + b.x1) / 2) + 3 * abs(s.cy - (b.y0 + b.y1) / 2)))
                    if _wide(b) and off(f, r, s): beside(f, r); continue
                    s.used += 1; f.box = s.box
                else:
                    rest.append((f, r))
            free = sorted((s for s in S if not s.used), key=lambda s: (s.cy, s.cx)); far = lambda f, s: 9. if f.box is None else max(0., abs(s.cx - (f.box.x0 + f.box.x1) / 2) - (f.box.x1 - f.box.x0) / 2) + 3 * max(0., abs(s.cy - (f.box.y0 + f.box.y1) / 2) - (f.box.y1 - f.box.y0) / 2)
            rare = len(re.sub(r"\D", "", str(v)).strip("0")) > 2
            if rest and len(rest) == len(free) and rare:      # as many places as figures: in the order in which they stand
                rest.sort(key=lambda x: (x[0].box.y0, x[0].box.x0) if x[0].box else (0., 0.))
                for (f, _), s in zip(list(rest), free):
                    f.box = s.box; s.used += 1
                continue
            for f, r in sorted(rest, key=lambda x: min((far(x[0], s) for s in free), default=9.)):
                C = [s for s in free if not s.used and far(f, s) < (.5 if rare else .06)]
                if C:
                    s = min(C, key=lambda s: (_wide(f.box) and off(f, r, s), far(f, s)))
                    if _wide(f.box) and off(f, r, s): beside(f, r); continue
                    s.used += 1; f.box = s.box; continue
                b = f.box
                if b is not None and b.y1 - b.y0 < TALL and any(_on(q, b) > .5 and any(close(str(v), a) for a, _ in amounts(t)) for q, t in near):
                    continue                                  # the place is known, and the looks at it differ a little from what the sums call for
                line = _wide(b); _unseen(f, r, L)
                if line: beside(f, r)
    for r in (r for p in papers for r in p.rows):
        _sums_need_ink(r)


def headings(papers: list[Paper], reads: dict[str, list[dict]]) -> None:
    """The place of an item number. In a book that is written out line by line, the rows of the page as Patram writes them down do not say where a heading stands, and a place worked out from their order can be empty paper.
    So its place is the look that shows the number: alone, or before the words of the heading. Without such a look it is the stretch between the rows above and below, when there are both. Otherwise the number has no place of its own, and the page is shown as a whole."""
    for p in papers:
        for i, r in enumerate(p.rows):
            f = r.figures.get("item_no")
            if p.kind != PaperKind.MEASUREMENT_BOOK or f is None or f.box is None or f.read_by == "person" or r.page_id not in reads or not f.text or f.box.x1 - f.box.x0 < .04: continue      # so tight a place was found, not worked out
            b, n, own = f.box, _item(f.text), set(_long(r.description)); C = []
            for x in reads[r.page_id]:
                q = x.get("box")
                if not q or x["kind"] not in (*SMALL, "strip", "typed") or x.get("finish") == "error" or q["y1"] - q["y0"] > .2 or not (m := NUMBER.match(re.sub(r"<[^>]*>", " ", x["text"]).translate(DEVANAGARI).strip())) or _item(m[1]) != n: continue
                rest = _long(m[2])[:8]; words = len(own & set(rest))
                if words >= 2 and words >= .5 * len(rest): C.append((0, q["y1"] - q["y0"], q))
                elif not rest and len(m[2]) < 6 and q["x1"] - q["x0"] < .2 and q["y0"] - .01 < (b.y0 + b.y1) / 2 < q["y1"] + .01 and q["x1"] < .5: C.append((1, q["y1"] - q["y0"], q))
            if C: f.box = Box(**{k: min(C, key=lambda c: c[:2])[2][k] for k in ("page_id", "x0", "y0", "x1", "y1")}); continue
            F = lambda q: [g.box for g in q.figures.values() if g.field != "item_no" and g.box is not None and g.box.page_id == r.page_id and g.box.y1 - g.box.y0 < TALL] if q.page_id == r.page_id else []
            up, down = next((max(x.y1 for x in B) for q in reversed(p.rows[:i]) if (B := F(q))), None), next((min(x.y0 for x in B) for q in p.rows[i + 1:] if (B := F(q))), None)
            f.box = Box(page_id=r.page_id, x0=.03, y0=round(up, 5), x1=.97, y1=round(down, 5)) if up is not None and down is not None and .015 < down - up < .25 else None


NUMBER = re.compile(r"\D{0,12}?0*(\d{1,3}[a-z]?)(?![\d.,]*\d)\W*(.*)", re.I | re.S)


def _long(t: str) -> list[str]:
    """The words of a heading that tell it from others, by their first letters: the ends are often read differently."""
    return [w[:5] for w in re.findall(r"[^\W\d_]{4,}", (t or "").lower())]


def _sums_need_ink(r) -> None:
    """Quantity x rate = amount proves nothing when one of the three was never seen at its own place: "1600=00" read as 16.00 and "263520=00" as 2,635.20 slip by the same hundred, and the product still holds."""
    U = [re.sub(r"[^\d.]", "", f.text or "") for n, f in r.figures.items() if n in MEANS and f.blocker == UNSEEN]
    for f in r.figures.values():
        if U and f.state == State.ACCEPT and f.read_by == "patram":
            L = [p for p in f.proofs if p.kind != ProofKind.AMOUNT or not any(u in re.findall(r"[\d.]+", p.text.replace(",", "")) for u in U)]
            if len(L) < len(f.proofs):
                f.proofs = L
                if not L: f.state = State.REVIEW; f.blocker = UNSURE


def twice(f: Figure, r) -> bool:
    """The same ink was filed under two columns that mean different things: a price that is really the amount beside it."""
    return f.field in MEANS and f.box is not None and any(g is not f and g.value == f.value and MEANS.get(g.field, MEANS[f.field]) != MEANS[f.field] and g.box is not None and g.box.page_id == f.box.page_id and _on(g.box, f.box) > .8 for g in r.figures.values())


def _unseen(f: Figure, r, L: list) -> None:
    """No place shows it. What is left to show a person is the row it belongs to."""
    if f.state == State.ACCEPT:
        f.state = State.REVIEW; f.proofs = []; f.blocker = UNSEEN
    if r is not None:
        B = [g.box for g in r.figures.values() if g is not f and g.box is not None and g.box.page_id == r.page_id and g.box.y1 - g.box.y0 < TALL]
        if B:
            f.box = Box(page_id=r.page_id, x0=min(b.x0 for b in B), y0=min(b.y0 for b in B), x1=max(b.x1 for b in B), y1=max(b.y1 for b in B)); return
        N = sorted((q.order, g.box.y0, g.box.y1) for g, q in L if q is not None and q is not r and q.page_id == r.page_id and g.box is not None and g.box.page_id == r.page_id and g.box.y1 - g.box.y0 < TALL)
        up, down = max((n[2] for n in N if n[0] < r.order), default=None), min((n[1] for n in N if n[0] > r.order), default=None)      # it has no other figure: the stretch between the rows above and below it
        if up is not None or down is not None:
            y0 = up - .005 if up is not None else down - .06; y1 = down + .005 if down is not None else up + .06
            if .02 < y1 - y0 < .2:
                f.box = Box(page_id=r.page_id, x0=.03, y0=round(max(0., y0), 5), x1=.97, y1=round(min(1., y1), 5))
