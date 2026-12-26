"""Measurement books in which the work of one item is written out like a letter.

Heading with the item's number and its words from the agreement; rows of sizes, over as many pages as they need; "Total qty"; "Deductions:" with rows of their own; "Net qty"; "Qty Ltd to"; then "@ Rs 993.22/sqm" and "Rs 248792=00".
Many cities keep their books like this. The rows come from led.py. Here they become what the other steps work with: which item, which rows are added and which are taken off, and which figure is the one that goes into the bill.
Only the paper's own words, its order and the agreement's words decide that. A figure is never changed; where words are missing, the sums say which total a figure is, and that stands in the row.
"""
from __future__ import annotations
import re
from bisect import bisect_left, bisect_right
from dataclasses import dataclass, field
from decimal import Decimal
from difflib import SequenceMatcher
from functools import lru_cache
from ..links import alike, norm_item
from ..reader.led import SIZES
from ..reader.roles import plain
from ..solve.figures import DEVANAGARI, clean, value
from ..types import Box
from .rows import LESS, Draft, Seg
from .view import Spot, View, tidy, unit_of

FIRST = re.compile(r"^\W*(\d{1,3}(?:\s*\.\s*\d)?)\s*[.):/\]]*\W*$")
OPENS = re.compile(r"^\W*(\d{1,2})\s*[.)]+\s*(?=[^\W\d_]{3})")
ITEM = re.compile(r"^\W*it[ea]m\W{0,3}(?:n[o0]\b|num\w*)?\W{0,4}(\d{1,3})(?:\s*[./]\s*(\d{1,2})(?=\W))?\s*[^\w\s]{0,3}\s*[^\w\s]{0,2}\s*", re.I)
VERB = re.compile(r"^\W*(providing|provinding|supplying|supply (?:and|of|&)|dismantling|demolish\w*|earth ?work|filling|loading|water ?proof\w*|cement concrete|painting|removing|construct\w*|fixing|laying|excavat\w*)", re.I)
WORK = re.compile(r"^.{0,24}?\b(?:providing|supply(?:ing)?|dismantling|demolishing|excavat(?:ion|ing)|filling|painting|removing|constructing|construction|laying)\b.{0,12}\b(?:and|of|with|for|in)\b(?:\W+\w+){3}", re.I)
NAMED = re.compile(r"^\W*n[o0]\W{0,3}(\d{1,2})\W{0,3}(?=(?:providing|provinding|supply|supplying|dismantling|demolish|earth ?work|filling|loading|painting|removing|construct|fixing|laying|excavat|cement concrete))", re.I)      # "No. 3 Supplying and fixing of steel boards"
LEAD = re.compile(r"^\W*(?:(?:sl|sr|s|item|itm|it)\b\W*)?n[o0]\b\W*(?=\d)", re.I)      # "Sl. No. 1)"
TIMES = re.compile(r"^\W*\d{1,3}\s*[xX×]\s*\d{1,3}\b")                                    # "1x1" beside a street name: one board there, not an item that starts
SIGNED = re.compile(r"certif|satisf|has not been claimed|contractor has|departmental issue|purchased|no dues|dues from", re.I)      # what stands above the signatures
MEAN = re.compile(r"^\W*(\d+\.\d+)\s*\+\s*(\d+\.\d+)\W*$")
NOT_DONE = re.compile(r"not operated|not executed|not done|item nil", re.I)
LIMIT = re.compile(r"\b(?:ltd|limited)\b|\bq\W?ty\.?\s*l[a-z]{0,3}\.?\s*t[o0]?\b", re.I)
VIDE = re.compile(r"pre\W?m[a-z]*r?ement|vide\s+page|t\.?\s?m\.?\s?b\b", re.I)
RATE = r"(?:@|\brs\.?|₹)\s*(?:rs\.?)?\s*(\d[\d,]*\.\d{1,2})(?!\s*(?:mm|cm|kg))"
PER = r"(\d[\d,]*\.\d{1,2})\s*/\s*(?:cum|sqm|sq\.?\s?m|mtr|rmt|kg|tonn?e|mt|no|nos|each)\b"
MONEY = re.compile(r"\d[\d,]*\d\s*(?:[.=]\s*\d\d|/-)")
OTHER = re.compile(r"\b(\d{4,7})\b")
MOST = 10 ** 5                                                # no line of a book measures more than this; what is larger is an amount
FIGURE = re.compile(r"(?<![\d.])\d[\d,]*(?:\s*[.=]\s*\d{1,3}(?!\d))?")


@dataclass
class Block:
    """Everything written for one item."""
    item: str
    head: Draft | None = None
    rows: list[Draft] = field(default_factory=list)
    less: list[Draft] = field(default_factory=list)
    sums: list[tuple[str, Draft]] = field(default_factory=list)      # ("gross" | "deductions" | "net" | "limited" | "other_book" | "", figure)
    above: list[int] = field(default_factory=list)            # for every one of the sums: how many deductions stand above it
    rate: Draft | None = None
    amount: Draft | None = None
    words: list[str] = field(default_factory=list)
    idle: bool = False                                        # "Item not operated"
    line: dict[str, int] = field(default_factory=dict)        # id of a row -> its line in the book
    vide: str = ""                                            # pages of another book the figures were taken from
    seen: list = field(default_factory=list)                  # (line in the book, view, table, row, the row itself) of everything that stands under this item
    paid: Draft | None = None                                 # the quantity that was multiplied by the rate


def is_form(views: list[View]) -> bool:
    led = [v for v in views if any(s.led is not None for s in v.sheets)]; return len(led) > .5 * len([v for v in views if v.sheets] or [0])


# ---------------------------------------------------------------- which item is it

@lru_cache(20000)
def _like(w: str, x: str) -> float:
    return alike(w, x) or 0.


def _numbers(looks: list[str]) -> dict[str, float]:
    """What a hand-written "7)" may stand for: it is often read as 7., 71, 77 or 87."""
    out: dict[str, float] = {}
    for t in looks:
        m = FIRST.match(LEAD.sub("", tidy(t).translate(DEVANAGARI)))
        if not m:
            continue
        d = re.sub(r"\D", "", m[1]); d = d.lstrip("0")
        for n, w in ((d if len(d) < 3 else d[:2], 1.), *(((d[0], .6 if d[1] in "17" else .3), (d[1:2], .5)) if len(d) == 2 else ()), *(((d[0] + d[2], .4),) if len(d) == 3 else ())):
            if n and n != "0":
                out[n] = max(out.get(n, 0.), w)
    return out


def _ends(r) -> bool:
    """The last lines of an item: its rate, or its amount in rupees."""
    return "rate" in r.cells or any(MONEY.search(l["text"]) and (value(clean(l["text"])) or 0) >= 1000 for n in ("reference", "quantity") if n in r.cells for l in r.cells[n].looks) or any(re.fullmatch(r"\W*rs\W*", l["text"], re.I) for n in ("quantity", "depth") if n in r.cells for l in r.cells[n].looks)


def _said(r) -> dict[Decimal, str]:
    """Every figure of one line, in any column and in any look -> the column it stands in."""
    if not hasattr(r, "said"):
        r.said = {}
        for n, c in r.cells.items():
            for l in c.looks if n not in ("item_no", "date") else []:
                for t, x in _tokens(l["text"]):
                    if n != "description" or re.search(r"[.=]\s*\d", t):
                        r.said.setdefault(x, n)
    return r.said


def _by_rate(rows: list[tuple[View, int, int, object]], rates: dict[str, Decimal]) -> list[tuple[int, int, str]]:
    """Places where a book says quantity x agreed rate = amount: (first line, last line, item). The agreed rate names the item more surely than its words, which are written small and in haste."""
    out = []; one = {x: i for i, x in rates.items() if len(re.sub(r"\D", "", str(x)).strip("0")) >= 3 and sum(y == x for y in rates.values()) == 1}
    for k, (_, _, _, r) in enumerate(rows):
        for x in _said(r).keys() & one.keys():
            near = [(j, y) for j in range(max(0, k - 3), min(len(rows), k + 3)) for y in _said(rows[j][3])]; hit = None
            for j, a in near:
                if a <= x or a < 10 or _said(rows[j][3])[a] in ("number", "length"):
                    continue
                tol = Decimal("0.99") if a == a.to_integral_value() and a > 100 else Decimal("0.011"); q = [m for m, y in near if y != 1 and y != a and m <= j and abs(y * x - a) <= tol]
                if q:
                    hit = (min(*q, k, j), max(*q, k, j), one[x]); break
            if hit and not (out and out[-1][2] == hit[2] and hit[0] <= out[-1][1] + 1):
                out.append(hit)
    return out


def _heads(rows: list[tuple[View, int, int, object]], rates: dict[str, Decimal] | None = None) -> list[tuple[int, dict[str, float], str, list[str], bool]]:
    """The headings, each with what the agreed rates written under it say about its item. Where a price stands under no heading of its own, the first words after the price before it are the heading."""
    H = _titles(rows); A = _by_rate(rows, rates) if rates else []; end = -1
    for a, b, i in A:
        mine = [h for h in H if end < h[0] <= b]
        if not mine:
            k = next((k for k in range(end + 1, a + 1) if len(re.findall(r"[^\W\d_]{3,}", tidy(rows[k][3].text("description")))) > 1 and not SIGNED.search(rows[k][3].text("description")) and not VIDE.search(rows[k][3].text("description"))), a); mine = [(k, {}, tidy(rows[k][3].text("description")), [], end >= 0)]; H = sorted([*H, *mine], key=lambda h: h[0])
        own = [h for h in mine if i in h[1]] or [h for h in mine if not h[1]] or mine
        for h in own:                                         # a heading that carries this number, else the last one without any
            h[1][i] = h[1].get(i, 0.) + (1.5 if h is own[-1] else 1.2)
        end = b
    return H


def _titles(rows: list[tuple[View, int, int, object]]) -> list[tuple[int, dict[str, float], str, list[str], bool]]:
    """Rows that may open an item: (index, likely numbers, words, looks at the number, does an item end just above)."""
    out = []
    for k, (_, _, _, r) in enumerate(rows):
        if m := ITEM.match(tidy(r.text("description")).translate(DEVANAGARI)):      # "Item No. 13 :- Supply and delivery at site"
            n = norm_item(m[1]); N = {n: 1.2} | ({norm_item(f"{m[1]}.{m[2]}"): 1.3} if m[2] else {}); w = tidy(r.text("description"))[m.end():]
            for _, _, _, q in rows[k + 1:k + 5]:
                if ITEM.match(t := tidy(q.text("description"))) or VIDE.search(t) or re.search(r"\bq\W?ty\b|\brate\b", t, re.I) or any(n in q.cells for n in ("item_no", "label", "rate", "quantity")):
                    break
                w += " " + t
            out.append((k, N, w.strip(), [m[0]], True)); continue
        if any(n in r.cells and clean(r.text(n)) and value(clean(r.text(n))) is not None for n in SIZES) and "quantity" in r.cells and not VERB.match(r.text("description")) and not (any(re.match(r"^\W*\d{1,2}\s*[.)]", l["text"]) for n in ("item_no", "date") if n in r.cells for l in r.cells[n].looks) and len(re.findall(r"[^\W\d_]{4,}", r.text("description"))) > 2 and not _class(r, "")):
            continue
        if any(TIMES.match(l["text"]) for n in ("number", "length") if n in r.cells for l in r.cells[n].looks) and not VERB.match(r.text("description")):
            continue
        looks = [l["text"] for n in ("item_no", "date") if n in r.cells for l in r.cells[n].looks if l["text"]]; N = _numbers(looks); w = tidy(r.text("description"))
        if not N and (m := OPENS.match(w.translate(DEVANAGARI)) or NAMED.match(w.translate(DEVANAGARI))):
            N = {norm_item(m[1]): 1.}; looks = [m[1]]; w = NAMED.sub("", w)
        ended = any(_ends(q) for _, _, _, q in rows[max(0, k - 3):k]); new = VERB.match(w) or ended and WORK.match(w) and not any(n in r.cells for n in (*SIZES, "quantity"))      # "24th main supply and fixing of ..." below a rate: the number in front of it was misread
        if len(re.findall(r"[^\W\d_]{3,}", w)) < 2 or not N and not new or SIGNED.search(w):
            continue
        for _, _, _, q in rows[k + 1:k + 5]:                  # the sentence goes on over the next lines
            t = tidy(q.text("description")); stray = "quantity" in q.cells and not (len(t) > 30 and not any(n in q.cells and _vals(_spot(q.cells[n])) for n in SIZES))      # a loose stroke beside a line of words is no figure
            if any(n in q.cells for n in ("item_no", "date", "label", "rate")) or stray or NOT_DONE.search(w):
                break
            w += " " + t
        out.append((k, N, OPENS.sub("", w), looks, ended))
    return out


def _place(H: list, known: dict[str, list[str]], order: list[str], cuts: tuple[int, ...] = ()) -> tuple[float, dict[int, str]]:
    """Items stand in the order of the agreement. Every heading gets an item, or none, so that numbers and words fit best over the whole book.
    cuts: lines with which another file starts. It may be a second book, or a second picture of the first one, and then the items start over; that has to be worth it."""
    if cuts:
        whole = _place(H, known, order); parts = [[h for h in H if a <= h[0] < b] for a, b in zip((0, *cuts), (*cuts, 10 ** 9))]; P = [_place(p, known, order) for p in parts if p]; apart = sum(x for x, _ in P) - .6 * (len(P) - 1)
        return (apart, {k: i for _, d in P for k, i in d.items()}) if apart > whole[0] else whole
    n = len(order); best = [0.] + [-1e9] * n; back: list[list[tuple[int, bool]]] = []                                                     # best[j]: the last item used is order[j - 1]
    for _, N, w, seen, ended in H:
        s = []
        for i in order:
            a = max((_like(w, x) for x in known.get(i, [])), default=0.) if not NOT_DONE.search(w) else .25; b = N.get(i, -.25 if N and seen else 0.); s.append(1.6 * a + b - (.6 if ended else .75))
        new = [x - .0 for x in best]; bk = [(j, False) for j in range(n + 1)]; run = (-1e9, 0)
        for j in range(1, n + 1):
            run = max((run[0] - .015, run[1]), (best[j - 1], j - 1)); v = run[0] + s[j - 1]
            if v > new[j]:
                new[j] = v; bk[j] = (run[1], True)
        best = new; back.append(bk)
    j = max(range(n + 1), key=lambda j: best[j]); top = best[j]; out = {}
    for (k, *_), bk in zip(H[::-1], back[::-1]):
        p, used = bk[j]
        if used:
            out[k] = order[j - 1]
        j = p
    return top, out


def _cuts(R: list[tuple[View, int, int, object]]) -> tuple[int, ...]:
    f = lambda k: R[k][0].sheaf; return tuple(k for k in range(1, len(R)) if f(k) != f(k - 1))


def _rows(views: list[View]) -> list[tuple[View, int, int, object]]:
    return [(v, ti, k, r) for v in views for ti, t in enumerate(v.sheets) if t.led is not None for k, r in enumerate(t.led)]


_ORDER: dict[tuple, list[int]] = {}


def in_order(views: list[View], known: dict[str, list[str]], rates: dict[str, Decimal] | None = None) -> list[View]:
    """Books are often scanned from the back. The item numbers say which way round it is."""
    if len(views) < 2 or not is_form(views):
        return views
    k = (tuple(v.key for v in views), tuple((i, *x) for i, x in sorted(known.items())), tuple(sorted((rates or {}).items())))
    if k not in _ORDER or not k[0][0]:
        V = _in_order(views, known, rates or {}); at = {id(v): n for n, v in enumerate(views)}
        if len(_ORDER) > 200:
            _ORDER.clear()
        _ORDER[k] = [at[id(v)] for v in V]
    return [views[n] for n in _ORDER[k]]


def fit(views: list[View], known: dict[str, list[str]], rates: dict[str, Decimal]) -> float:
    """How well the headings of the book, numbers and words together, follow this list of items."""
    order = _order(known, views); return max(_place(_heads(R := _rows(V), rates), known, order, _cuts(R))[0] for V in (views, views[::-1]))


def _in_order(views: list[View], known: dict[str, list[str]], rates: dict[str, Decimal]) -> list[View]:
    order = _order(known, views); a, b = (_place(_heads(R := _rows(V), rates), known, order, _cuts(R))[0] for V in (views, views[::-1])); V = views[::-1] if b > a + .5 else list(views); best = _closed(V, known)
    from .sort import in_place
    for _ in range(4):                                        # front and back of one leaf are sometimes scanned the wrong way round: then the totals fit the other order
        stay = in_place(V); W = [V[:k] + [V[k + 1], V[k]] + V[k + 2:] for k in range(1, len(V) - 2) if not {k, k + 1} & stay and _touches(V[k], V[k + 1])]; n = [_closed(w, known) for w in W]
        if not n or max(n) <= best:
            break
        best = max(n); V = W[n.index(best)]
    return V


def _touches(a: View, b: View) -> bool:
    return all(any(t.led and any("quantity" in r.cells for r in t.led) for t in v.sheets) for v in (a, b))


def _closed(views: list[View], known: dict[str, list[str]]) -> float:
    """How many totals of the book fit the rows written above them. A total that fits once a single row takes another of its readings, or what its own sizes come to, counts half: a misread row must not hide where a page belongs."""
    n = 0.; add = lambda D: sum((value(clean(d.figs["quantity"].text)) or Decimal(0) for d in D), Decimal(0)); near = lambda a, b: abs(a - b) <= Decimal("0.02")
    for b in blocks(views, known, {})[0]:
        plus, less = add(b.rows), add(b.less); want = {"gross": plus, "deductions": less, "net": plus - less}; move = {"gross": _moves(b.rows), "deductions": _moves(b.less)}; move["net"] = move["gross"] | {-x for x in move["deductions"]}
        for c, d in b.sums:
            if want.get(c, 0) > 0:
                V = _vals(d.figs["total"]); n += 1. if any(near(v, want[c]) for v in V) else .5 if any(near(v, want[c] + m) for v in V for m in move[c]) else 0.
    return n


def _moves(D: list[Draft]) -> set[Decimal]:
    """What the sum of these rows changes by when one row takes another of its readings, or the product of its sizes."""
    out = set()
    for d in D:
        q = d.figs["quantity"]; now = value(clean(q.text)) or Decimal(0); P = {Decimal(1)}
        for n in SIZES:
            if n in d.figs:
                P = {a * b for a in P for b in _vals(d.figs[n])}
        L = _vals(q) | {value(clean(c["text"])) for l in q.looks for c in l["candidates"]} | {p.quantize(Decimal("0.01")) for p in P if p != 1}; out |= {x - now for x in L if x is not None}
    return out - {Decimal(0)}


def _order(known: dict[str, list[str]], views: list[View]) -> list[str]:
    if known:
        top = max((int(m[0]) for i in known if (m := re.match(r"\d+", i))), default=0); more = {n for _, N, *_ in _heads(_rows(views)) for n, w in N.items() if w >= 1. and n.isdecimal() and int(n) <= top and n not in known}      # a page of the rate list is missing or could not be read: the book still says "4)"
        return sorted([*known, *more], key=lambda i: [int(x) if x.isdecimal() else 0 for x in re.split(r"\D+", i)])
    top = max((int(n) for _, N, *_ in _heads(_rows(views)) for n, w in N.items() if w == 1. and n.isdecimal()), default=0); return [str(i) for i in range(1, top + 1)]


# ---------------------------------------------------------------- the rows of one item

def _spot(c, size: bool = False) -> Spot:
    """`size`: (4.75+4.90) under a width is the mean of the two ends; the 2 stands on the line below."""
    return Spot([{k: l[k] for k in ("view", "text", "candidates")} | ({"text": f"({m[1]}+{m[2]})/2", "candidates": []} if size and (m := MEAN.match(tidy(l["text"]))) else {}) for l in c.looks], Box(**c.at) if c.at else None)


def _figure(s: Spot, pattern: str) -> Spot:
    return s.part(pattern)


def _vals(s: Spot) -> set[Decimal]:
    return {x for l in s.looks if (x := value(clean(l["text"]))) is not None}


def _money(r) -> Spot | None:
    """The amount of an item: "Rs 248792=00" in the last column."""
    for n in ("reference", "quantity", "depth", "breadth"):
        c = r.cells.get(n)
        if c is None:
            continue
        L = [l for l in c.looks if (t := clean(l["text"])) and (x := value(t)) is not None and (x >= 1000 and (n in ("reference", "quantity") or MONEY.search(l["text"])) or MONEY.search(l["text"]) and x >= 100)]
        for l in list(L):                                     # "73776=00" loses its sign now and then and is read as 7377600
            if m := re.fullmatch(r"\D*(\d[\d,]{3,})00(?:[.=]\s*00)?\D*", l["text"]):
                L.append(l | {"view": f"{l['view']} =", "text": re.sub(r"\D", "", m[1]) + ".00", "candidates": []})
        if L and (n in ("reference", "quantity") and any(re.search(r"\brs\b", l["text"], re.I) for q in ("quantity", "depth", "reference") if q in r.cells for l in r.cells[q].looks) or any((value(clean(l["text"])) or 0) >= 1000 for l in L)):
            return Spot([{k: l[k] for k in ("view", "text", "candidates")} for l in L], Box(**c.at) if c.at else None)
    return None


def _rate(r, agreed: Decimal | None) -> Spot | None:
    """"@ Rs 993.22/sqm", which runs across the size columns; or a figure in any of them that is the agreed rate of this item."""
    if "rate" in r.cells:
        s = _spot(r.cells["rate"]); L = []
        for l in s.looks:
            t = tidy(l["text"]); m = re.search(RATE, t, re.I) or re.search(PER, t, re.I)
            if m:
                L.append({"view": l["view"], "text": m[1], "candidates": [{"text": n[1], "p": c["p"]} for c in l["candidates"] if (n := re.search(RATE, tidy(c["text"]), re.I))]})
        if L:
            return Spot(L, s.box)
    if agreed is not None and "line" in r.cells:              # nothing on the line says "rate", but it is the figure of the agreement
        c = r.cells["line"]; L = [{"view": l["view"], "text": x, "candidates": []} for l in c.looks for x in re.findall(r"\d[\d,]*\.\d\d(?!\d)", tidy(l["text"]))]
        if any(value(clean(l["text"])) == agreed for l in L):
            return Spot(L, Box(**c.at) if c.at else None)
    if agreed is not None:
        for n in ("length", "breadth", "number", "depth", "quantity", "reference", "description"):
            c = r.cells.get(n)
            if c is None:
                continue
            s = _spot(c); s = s.part(r"(\d[\d,]*\.\d\d)\b") if n == "description" else s
            if agreed in _vals(s):
                return Spot([l for l in s.looks if value(clean(l["text"])) is not None], s.box)
    return None


def _class(r, w: str) -> str | None:
    """What a figure is called: total, deductions, net, limited to."""
    T = [l["text"] for n in ("label", "description") if n in r.cells for l in r.cells[n].looks] + [w]
    if any(LIMIT.search(t) for t in T):
        return "limited"
    if any(re.search(r"deduct\w*\W*(qty|quantity|total)|total\W*deduct", t, re.I) for t in T):
        return "deductions"
    if any(re.search(r"\bnet\b", t, re.I) for t in T):
        return "net"
    if any(re.search(r"\btotal\b|एकूण|कुल", t, re.I) for t in T):
        return "total"
    return None


def _behind_a_gap(R: list[tuple[View, int, int, object]], at: dict[int, str], order: list[str], rates: dict[str, Decimal]) -> dict[int, str]:
    """A sheet is missing, and with it the heading of what stands at the top of the next one: 34) PVC pipes ... | 3 rows, total 16.88, "@ 5490.72". The rate is that of item 37 and of no other, so these rows are not item 34."""
    one = {x: i for i, x in rates.items() if i in order and len(re.sub(r"\D", "", str(x)).strip("0")) >= 3 and sum(y == x for y in rates.values()) == 1}; out: dict[int, str] = {}; H = sorted(at)
    for a, b in zip(H, [*H[1:], len(R)]):
        now = at[a]; last = order.index(at[b]) if b in at and at[b] in order else len(order); starts = [k for k in range(a + 1, b) if R[k][0] is not R[k - 1][0]]
        for s, e in zip(starts, [*starts[1:], b]):
            V = {x for k in range(s, e) for x in _said(R[k][3]) if len(re.sub(r"\D", "", str(x)).strip("0")) >= 5}      # "@ 5490.72" is read as "Ch 5490.72": five digits that stand for one rate only are no chance
            for k in range(s, e):
                V |= _vals(q) if (q := _rate(R[k][3], None)) is not None else set()
            if now not in order or now not in rates or not V or rates[now] in V:
                continue
            J = {one[x] for x in V if x in one}
            if len(J) == 1 and order.index(now) < order.index(j := J.pop()) < last:
                out[s] = now = j
    return out


def blocks(views: list[View], known: dict[str, list[str]], rates: dict[str, Decimal]) -> tuple[list[Block], list[Draft]]:
    R = _rows(views); H = _heads(R, rates); order = _order(known, views); _, at = _place(H, known, order, _cuts(R)); looks = {k: (w, L) for k, _, w, L, _ in H}; at |= (more := _behind_a_gap(R, at, order, rates)); looks |= {k: ("", []) for k in more}; B: list[Block] = []; notes: list[Draft] = []; cur: Block | None = None; minus = False; gone = False
    for k, (v, ti, n, r) in enumerate(R):
        i = f"{v.page.id}.t{ti}r{n}"; box = Box(page_id=v.page.id, x0=v.sheets[ti].x[0], y0=r.y[0], x1=v.sheets[ti].x[-1], y1=max(r.y[1], r.y[0] + .01)); w = tidy(r.text("description")); d = Draft(i, v.page.id, "note", w, box=box)
        if k in at:                                           # a new item
            words, L = looks[k]; cur = Block(at[k]); B.append(cur); minus = False; gone = False; d.item = cur.item; d.words = words; cur.head = d; like = {j: max((_like(words, x) for x in X), default=0.) for j, X in known.items()}
            # the ring lies on the whole line of the heading: its number often stands a line higher or lower than the cell it was read in, and a ring on an empty cell shows nothing
            s = Spot([{"view": f"look {a}", "text": cur.item if cur.item in _numbers([x]) or norm_item(x) == cur.item else x, "candidates": []} for a, x in enumerate(L)], None); s.box = box; d.figs["item_no"] = s if s.looks else Spot([{"view": "words", "text": cur.item, "candidates": []}], s.box)
            if like.get(cur.item, 0.) >= max(.3, max(like.values(), default=0.) - .12):
                d.why["item_no"] = f"the agreement gives the same words to item {cur.item}, and the items before and after it stand in order"
            cur.idle = bool(NOT_DONE.search(words)); notes.append(d)
            if cur.idle:
                d.words = "Item not operated"; continue
            if not any(n in r.cells for n in (*SIZES, "quantity", "reference", "rate")):
                cur.seen.append((k, v, ti, n, r))
        elif cur is None or gone:
            if cur is None and (x := _nameless(r, d)) is not None:
                notes.append(x)
            continue
        elif SIGNED.search(w) and "quantity" not in r.cells:
            gone = True; continue                             # what follows is signed text, not work
        cur.seen.append((k, v, ti, n, r)); cur.line[i] = k; F = {n: s for n in (*SIZES, "quantity") if n in r.cells and _vals(s := _spot(r.cells[n], n in SIZES[1:]))}
        if sum(k + 3 in _vals(F[n]) for k, n in enumerate((*SIZES, "quantity")) if n in F) >= 4:
            continue                                          # 3 | 4 | 5 | 6 | 7: the printed numbers of the columns
        q = F.get("quantity"); sizes = [n for n in SIZES if n in F]; times = any(TIMES.match(l["text"]) for n in ("number", "length") if n in F for l in r.cells[n].looks) and _fits(F); kind = None if times else _class(r, w); rate = _rate(r, rates.get(cur.item)); money = _money(r)      # "Net ... road | 1x1 | 1" is a road, not a net quantity
        if VIDE.search(w) or VIDE.search(r.text("label")):
            m = [x for x in OTHER.findall(w) if len(x) >= 5]; cur.vide = m[0] if m and not cur.vide else cur.vide or "?"
        if cur.vide and (m := re.match(r"^\W*no\.?\s*(\d{5,7})", w, re.I)) and cur.vide == "?":
            cur.vide = m[1]
        old = next((b for b in B[-3:-1] if not b.idle and rates.get(b.item) is not None and rate is not None and rates[b.item] in _vals(rate) and rates.get(cur.item) not in _vals(rate)), None)
        if old is not None:                                   # the rate of the item before stands level with the first lines of the next one
            old.rate = old.rate or Draft(f"{i}.rate", v.page.id, "book_rate", "Rate", old.item, {"rate": rate}, box=box); continue
        if rate is not None and cur.rate is None and not (len(sizes) > 1 and q is not None and _vals(rate) & _vals(q)):
            cur.rate = Draft(f"{i}.rate", v.page.id, "book_rate", "Rate", cur.item, {"rate": rate}, {"rate": u} if (u := unit_of(r.text("rate").split("/")[-1])) else {}, box=box); F = {n: s for n, s in F.items() if not _vals(s) & _vals(rate)}; q = F.get("quantity"); sizes = [n for n in SIZES if n in F]
        if money is not None and cur.amount is None and (cur.sums or cur.vide):
            cur.amount = Draft(f"{i}.amount", v.page.id, "book_amount", "Amount", cur.item, {"amount": money}, box=box)
            if q is not None and _vals(q) & _vals(money):
                q = None; F.pop("quantity")
        if re.search(r"deduct|वजा", w + " " + r.text("label"), re.I) and not sizes and (q is None or kind != "deductions"):
            minus = True
            if q is None:
                continue
        if q is not None and any(re.search(r"\brs\b", l["text"], re.I) and not re.search(r"\d", l["text"]) for l in q.looks) and len(_vals(q)) == 0:
            continue
        unit = next((u for n in ("quantity", "reference", "depth") if n in r.cells for l in r.cells[n].looks if (u := unit_of(l["text"]) if re.search(r"[A-Za-z]{2}", l["text"]) else None)), None)
        if q is not None and not kind and (cur.rows or cur.less or len(sizes) < 3) and not _pointed(q) and _paise(cur) and not _fits(F):      # every quantity of this item is written with two places; a lone 1 or 11 is a stroke, or the sign for "the same"
            q = None; F.pop("quantity")
            if len(sizes) < 3:
                continue
        count = q is not None and sizes in (["number"], ["length"]) and not kind and not cur.vide and (not cur.rows and not cur.less or times) and _fits(F)      # "01 - - - = 01 no": things that are counted have one size; "1x1 = 1" on every line is a list of them
        if q is not None and (len(sizes) > 1 or count) and not (kind and not _fits(F)):
            d = Draft(i, v.page.id, "measurement", ("Deduct: " if minus and not LESS.search(w) else "") + (w or "Same place"), cur.item, F, {"quantity": unit} if unit else {}, -1 if minus or LESS.search(w) else 1, box); (cur.less if d.sign < 0 else cur.rows).append(d)
        elif q is None and len(sizes) > 2 and {"number", "length"} <= set(sizes) and not kind and rate is None and all(re.fullmatch(r"\d{1,3}(?:\s*[xX×*]\s*\d{1,3})*" if n == "number" else r"\d{1,3}[.]\d{2,5}", clean(F[n].text) or "") and any(l["view"] in ("page", "half") for l in F[n].looks) for n in sizes):      # the sizes stand there, but nobody could read what they come to: a person is asked
            less = minus or bool(LESS.search(w)); d = Draft(i, v.page.id, "measurement", ("Deduct: " if minus and not LESS.search(w) else "") + (w or "Same place"), cur.item, F | {"quantity": Spot([], box)}, {}, -1 if less else 1, box); (cur.less if less else cur.rows).append(d)
        elif q is None and not kind and rate is None and money is None and "number" in F and any(TIMES.match(l["text"]) for l in r.cells["number"].looks) and any(TIMES.match(l["text"]) for d in cur.rows[-3:] for l in (d.figs["number"].looks if "number" in d.figs else [])):      # one more line of a list of counted things, and its quantity was not found: a person is asked, because a line that drops out would make the book look short
            d = Draft(i, v.page.id, "measurement", w or "Same place", cur.item, F | {"quantity": Spot([], box)}, {}, 1, box); cur.rows.append(d)
        elif q is not None and (kind or cur.rows or cur.less or cur.vide):
            c = kind or ("other_book" if cur.vide and not cur.rows else "gross?" if cur.rows and not cur.less and not minus and not cur.sums else "")
            if c == "limited" and re.search(r"total", w + " " + r.text("label"), re.I) and not any(k not in ("", "gross?") for k, _ in cur.sums) and cur.rows:
                c = "limited?"                                # "Total qty" and "Qty Ltd to" stand under each other and were read as one label
            cur.sums.append((c, Draft(i, v.page.id, "part_total", w or r.text("label"), cur.item, {"total": q}, {"total": unit} if unit else {}, box=box)))
            cur.above.append(len(cur.less)); minus = minus and not c                               # a figure without a name between two rows ends nothing
        elif w and k not in at:
            cur.words.append(w)
            if cur.head is not None and not cur.rows and not cur.sums and not VIDE.search(w) and w not in cur.head.words and len(cur.head.words) < 400:
                cur.head.words += " " + w
    for b in B:
        _priced(b, rates.get(b.item))
    B = _once(B)
    for b in B:
        _loose_rows(b); _name(b)
    return B, notes


def _nameless(r, d: Draft) -> Draft | None:
    """A row that stands before the first heading: the leaf with the item was not sent, or its number could not be read. It counts for no item, but it is shown."""
    F = {n: s for n in (*SIZES, "quantity") if n in r.cells and _vals(s := _spot(r.cells[n], n in SIZES[1:]))}; q = F.get("quantity"); sizes = [n for n in SIZES if n in F]
    if q is None or sum(k + 3 in _vals(F[n]) for k, n in enumerate((*SIZES, "quantity")) if n in F) >= 4 or SIGNED.search(d.words):
        return None
    if len(sizes) > 1:
        d.kind = "measurement"; d.figs = F; d.words = d.words or "Same place"; return d
    if not sizes and (_pointed(q) or _class(r, d.words)):
        d.kind = "part_total"; d.figs = {"total": q}; return d
    return None


def _once(B: list[Block]) -> list[Block]:
    """The same item in two pictures of the same leaves, or once as measured and once in the abstract: the fuller one stays when the other says nothing new."""
    out: list[Block] = []; figs = lambda b: {x for *_, r in b.seen for x in _said(r) if x >= 10 or x != x.to_integral_value()}; file = lambda b: b.seen[0][1].page.id.rsplit("-", 1)[0] if b.seen else ""; F = {id(b): figs(b) for b in B}; full = lambda b: (b.paid is not None, len(b.rows), len(F[id(b)]))
    for b in B:
        twin = next((a for a in out if a.item == b.item and file(a) != file(b) and (not F[id(a)] or not F[id(b)] or len(F[id(a)] & F[id(b)]) >= .4 * min(len(F[id(a)]), len(F[id(b)])))), None)
        if twin is None:
            out.append(b)
        elif full(b) > full(twin):
            out[out.index(twin)] = b
    return out


# ---------------------------------------------------------------- an item with its price, on two or three lines

def _tokens(text: str) -> list[tuple[str, Decimal]]:
    """Every figure in a piece of writing: "93.56 x 309.52 = 28957.00" holds three."""
    t = tidy(text).translate(DEVANAGARI); return [(m[0], x) for m in FIGURE.finditer(t) if (x := value(clean(m[0]))) is not None and x > 0]


@dataclass
class _Fig:
    """One figure of a line: where it stands, and what each look says there."""
    at: tuple[int, str]                                       # (line, column)
    x: Decimal
    text: str
    n: int                                                    # looks that say so
    line: int
    role: str
    cue: str                                                  # "rate" | "rs" | "qty" | ""


def _figures(b: Block) -> list[_Fig]:
    out: dict[tuple, _Fig] = {}
    for j, (k, _, _, _, r) in enumerate(b.seen):
        for role, c in r.cells.items():
            if role in ("item_no", "date"):
                continue
            for l in c.looks:
                t = ITEM.sub("", tidy(l["text"])) if role == "description" else tidy(l["text"])
                for m in FIGURE.finditer(t.translate(DEVANAGARI)):
                    x = value(clean(m[0]))
                    if x is None or x <= 0:
                        continue
                    if role == "description" and not re.search(r"[.=]", m[0]) and not re.search(r"\brate|\brs\b|@|/-", t[max(0, m.start() - 14):m.end() + 3], re.I):
                        continue
                    pre, post = t[max(0, m.start() - 26):m.start()], t[m.end():m.end() + 8]; cue = "rate" if re.search(r"(@|\brate\b)[^\d]*$", pre, re.I) or re.match(r"\s*/\s*[A-Za-z]", post) else "rs" if re.search(r"(\brs\b|₹|=)\W*$", pre, re.I) or re.match(r"\s*/\s*-", post) else "qty" if re.search(r"\bq\W?ty\W*$", pre, re.I) or re.match(r"\s*(cum|sqm|sq\.?\s?m|mtr|rmt|m\b|kg|nos?\b|job|each|m²)", post, re.I) else ""
                    f = out.setdefault((j, role, x), _Fig((j, role), x, m[0], 0, j, role, "")); f.n += 1; f.cue = f.cue or cue
    return list(out.values())


def _triple(b: Block, agreed: Decimal | None) -> tuple[_Fig, _Fig, _Fig] | None:
    """quantity x rate = amount among all the figures that stand under one item, wherever the clerk put them.
    The sum has to come out to the paisa, or to the rupee where the amount was written in whole rupees. A sum that could be chance does not count: the rate must be the agreed one, or be written as a rate, or the amount must have so many figures that nothing else fits it."""
    F = _figures(b); best = None; top = 0.; by = sorted(range(len(F)), key=lambda i: F[i].x); X = [F[i].x for i in by]; hair = Decimal("1e-12")
    for r in F:
        if r.x < Decimal("0.05") or r.x > 10 ** 6 or r.x != agreed and len(re.sub(r"\D", "", str(r.x)).strip("0")) < 3:
            continue
        same = agreed is not None and r.x == agreed
        for a in F:
            if a.at == r.at and a.cue != "rs" or a.x < 1 or a.line < r.line - 3 or a.role in ("number", "length") and a.cue != "rs":
                continue
            want = a.x / r.x; whole = a.x == a.x.to_integral_value(); tol = (Decimal("0.99") if whole and a.x > 100 else Decimal("0.011")) / r.x
            for i in sorted(by[bisect_left(X, want - tol - hair):bisect_right(X, want + tol + hair)]):      # only the figures near the quantity that is called for
                q = F[i]
                if abs(q.x - want) > tol or q is a or q is r or q.at == r.at and q.x == r.x or q.x == a.x and q.at == a.at or q.cue == "rate" and q.x == r.x:
                    continue
                if q.x == 1 and not (same and r.at != a.at and a.role in ("reference", "quantity") and a.cue != "rate"):
                    continue                                  # 1 x 306.94 = 306.94 is true of every figure that was read twice
                digits = len(str(a.x.normalize()).replace(".", "").strip("0")) if not whole else len(str(int(a.x)))
                sure = same or r.cue == "rate" and digits >= 4 and q.x != 1 or digits >= 6 and not whole
                if not sure:
                    continue
                w = 4. * same + 1.5 * (r.cue == "rate") + (a.cue == "rs") + (a.role in ("reference", "quantity")) + (q.cue == "qty") + .5 * (q.role in ("quantity", "breadth", "depth")) - 2. * (q.cue == "rate" or q.cue == "rs" and q.x != 1) + .1 * min(4, q.n) + .1 * min(4, r.n) + .1 * min(4, a.n) - .1 * abs(a.line - r.line) + .3 * (abs(q.x * r.x - a.x) <= Decimal("0.011"))
                if w > top:
                    best, top = (q, r, a), w
    return best


def _of(b: Block, f: _Fig) -> tuple[Spot, Box, str, View]:
    """The place of one figure: what every look says there, also those that say something else."""
    k, v, ti, n, r = b.seen[f.line]; c = r.cells[f.role]; L = []; digits = lambda t: re.sub(r"\D", "", t)
    for l in c.looks:
        T = _tokens(ITEM.sub("", tidy(l["text"])) if f.role == "description" else l["text"]); m = next((t for t, x in T if x == f.x), None) or max((t for t, _ in T), key=lambda t: SequenceMatcher(None, digits(t), digits(f.text), False).ratio(), default=None)
        if m and SequenceMatcher(None, digits(m), digits(f.text), False).ratio() >= .6:
            L.append({"view": l["view"], "text": m, "candidates": []})
    box = Box(page_id=v.page.id, x0=v.sheets[ti].x[0], y0=r.y[0], x1=v.sheets[ti].x[-1], y1=max(r.y[1], r.y[0] + .01)); return Spot(L, Box(**c.at) if c.at else box), box, f"{v.page.id}.t{ti}r{n}", v


def _priced(b: Block, agreed: Decimal | None) -> None:
    """Many books hold no measurements of their own: "Qty vide page 501473, 59.00 m, at the rate of Rs 2457.32, 144981.88". The three figures say themselves which is which."""
    if b.idle or not (t := _triple(b, agreed)):
        return
    q, r, a = t; (qs, qb, qi, v), (rs, rb, ri, w), (as_, ab, ai, u) = (_of(b, f) for f in t); drop = {(b.seen[f.line][1].page.id, b.seen[f.line][2], b.seen[f.line][3], f.role) for f in (r, a)}
    wrong = lambda d: any(d.id == f"{p}.t{ti}r{n}" and role in d.figs or d.id == f"{p}.t{ti}r{n}" and role == "quantity" and "total" in d.figs for p, ti, n, role in drop)      # a rate or an amount that was taken for a size
    b.rows = [d for d in b.rows if not wrong(d)]; b.less = [d for d in b.less if not wrong(d)]; keep = [k for k, (_, d) in enumerate(b.sums) if not wrong(d)]; b.sums, b.above = [b.sums[k] for k in keep], [b.above[k] for k in keep]
    b.rate = Draft(f"{ri}.rate", w.page.id, "book_rate", "Rate", b.item, {"rate": rs}, b.rate.units if b.rate else {}, box=rb); b.amount = Draft(f"{ai}.amount", u.page.id, "book_amount", "Amount", b.item, {"amount": as_}, box=ab)
    old = next((d for c, d in reversed(b.sums) if q.x in _vals(d.figs["total"])), None) or next((d for d in (b.rows if len(b.rows) == 1 and not b.less else []) if q.x in _vals(d.figs.get("quantity", Spot([])))), None)
    if old is None:
        old = Draft(f"{qi}.qty", v.page.id, "part_total", "Quantity", b.item, {"total": qs}, box=qb); b.sums.append(("other_book" if b.vide and not b.rows else "limited" if b.sums and any(LIMIT.search(l["text"]) for c in b.seen[q.line][4].cells.values() for l in c.looks) else "net" if b.rows else "gross", old)); b.above.append(len(b.less)); b.line[old.id] = b.seen[q.line][0]
    b.paid = old


def _loose_rows(b: Block) -> None:
    """A quantity without a name, with more rows under it, that is no sum of the rows above: a row whose sizes nobody could read. It counts as a row, and a person is asked for the rest."""
    S, A = [], []
    for k, ((c, d), a) in enumerate(zip(b.sums, b.above)):
        here = b.line.get(d.id, 0); up = [r for r in b.rows if b.line.get(r.id, 0) < here]; q = d.figs["total"]; later = len(up) < len(b.rows)
        if c in ("", "gross?") and not a and later and len(up) > 1 and not d.words and _pointed(q) and not _hits(_reach(up), _vals(q)) and not any(n in ("gross", "total", "net", "limited") for n, _ in b.sums[:k]):
            r = Draft(d.id, d.page_id, "measurement", "Same place", d.item, {"quantity": q}, {"quantity": d.units["total"]} if "total" in d.units else {}, 1, d.box); b.rows.insert(len(up), r)
        else:
            S.append((c, d)); A.append(a)
    b.sums, b.above = S, A


def _fits(F: dict[str, Spot]) -> bool:
    p = [_vals(F[n]) for n in SIZES if n in F]; q = _vals(F["quantity"]) if "quantity" in F else set(); out = {Decimal(1)}
    for s in p:
        out = {a * b for a in out for b in s}
    return any(abs(a - b) <= Decimal("0.011") for a in out for b in q)


def _best(d: Draft) -> Decimal | None:
    return value(clean(next(iter(d.figs.values())).text)) if d.figs else None


def _reach(D: list[Draft]) -> int:
    """Every sum these rows can come to with the readings there are: one bit for every paisa, so no sum is left out however many rows there are. One row, not more, may instead take what its own sizes come to or a less likely reading; with more freedom than that every figure would fit."""
    out, one = 1, 0
    for d in D:
        P = {int(round(x * 100)) for x in _vals(d.figs["quantity"]) if x < MOST} or {0}; now = value(clean(d.figs["quantity"].text)) or Decimal(0); X = {int(round((now + m) * 100)) for m in _moves([d]) if 0 < now + m < MOST} - P; b = c = 0
        for v in P:
            b |= out << v; c |= one << v
        for v in X:
            c |= out << v
        out, one = b, c
    return out | one if D else 0


def _hits(P: int, V: set[Decimal], L: int = 1) -> bool:
    """Is one of these figures (within two paise) such a sum, or the difference of two?"""
    return bool(P and L) and any(P & (L << n) for v in V if v < 10 * MOST for n in range(max(0, int(round(v * 100)) - 2), int(round(v * 100)) + 3))


def _pointed(q: Spot) -> bool:
    return any(re.search(r"\d\s*[.:]\s*\d", l["text"]) for l in q.looks)


def _paise(b: Block) -> bool:
    """Are the quantities of this item written with places after the point? With no row yet, books of such items mostly are."""
    D = [d.figs["quantity"] for d in [*b.rows, *b.less] if d.figs["quantity"].looks]; return not D or sum(map(_pointed, D)) > .6 * len(D)


def _name(b: Block) -> None:
    """Every total gets its name. Where the book does not write one, the sums decide."""
    out: list[tuple[str, Draft]] = []; P, L = _reach(b.rows), _reach(b.less); plus, less = "plus", "less"; gross = ded = None; S = list(b.sums)
    for k, (c, d) in enumerate(S):
        V = _vals(d.figs["total"]); close = lambda x: x is not None and any(abs(v - x) <= Decimal("0.02") for v in V); near = lambda x: _hits(P, V) if x == "plus" else _hits(L, V) if x == "less" else _hits(P, V, L) if x == "net" else close(x)
        if c == "limited?":                                   # the next figure without a name, not larger, is the limit
            n = S[k + 1] if k + 1 < len(S) else None; c = "gross" if n is not None and not n[0] and _best(n[1]) is not None and (_best(d) or 0) >= _best(n[1]) > 0 else "limited"
            if c == "gross":
                S[k + 1] = ("limited", n[1])
        if c == "gross?":
            c = "gross" if near(plus) else ""
        if c in ("", "total"):
            if not b.above[k] and gross is None and near(plus):
                c = "gross"                                   # it stands above the first deduction
            elif ded is None and b.less and not near(plus) and (near(less) or gross is not None and c == "total" and not _hits(L, {gross - v for v in V if v <= gross})):
                c = "deductions"
            elif gross is not None and (ded is not None or b.less) and (c == "total" or (close(gross - ded) if ded is not None else _hits(L, {gross - v for v in V if v <= gross}))):
                c = "net"
            elif gross is None and (c == "total" or near(plus)) and not (b.less and (near("net") or ded is not None)):
                c = "gross"
            elif b.less and near("net"):
                c = "net"
            else:
                c = "net" if c and ded is not None else c and "gross" if gross is None else "note"
        if c == "gross":
            gross = _best(d)
        if c == "deductions":
            ded = _best(d)
        out.append((c or "note", d))
    b.sums = out


def book(views: list[View], known: dict[str, list[str]], rates: dict[str, Decimal]) -> tuple[list[Draft], list[Seg], list[Block]]:
    """-> rows for the paper, what adds up to what, and the blocks for the sums that go across."""
    B, notes = blocks(views, known, rates); out: list[Draft] = list(notes); segs: list[Seg] = []; free: dict[str, list[Draft]] = {}
    for d in notes:
        if d.kind == "measurement":
            free.setdefault(d.page_id, []).append(d)
    segs += [Seg(f"{p}.s?", None, D) for p, D in free.items()]
    for b in B:
        last = next((d for _, d in b.sums if d is b.paid), None) or next((d for c in ("limited", "net", "other_book", "gross") for k, d in b.sums if k == c), None); by = {}
        if last is None and b.paid is None and not b.idle and (b.amount or b.rate or b.vide):      # the quantity stands there, but nobody could read it: a person is asked
            w = b.rate or b.amount or b.head; last = Draft(f"{w.id.removesuffix('.rate').removesuffix('.amount')}.qty", w.page_id, "part_total", "Quantity", b.item, {"total": Spot([], w.box)}, box=w.box); b.sums.append(("other_book" if b.vide and not b.rows else "gross", last))
        for c, d in b.sums:
            d.basis = "direct" if c == "gross" and d is last and not b.vide and _alone(b, d) else c; by.setdefault(c, d); d.kind = "total" if d is last else "note" if c == "note" else "part_total"
            if not d.words or c != "note" and len(d.words) < 12:
                d.words = {"gross": "Total", "deductions": "Total of the deductions", "net": "Net quantity", "limited": "Quantity limited to", "other_book": "Quantity from another book"}.get(c, d.words)
        for c, D in (("gross", b.rows), ("deductions", b.less)):
            if D:
                for d in D:
                    d.item = b.item
                segs.append(Seg(f"{D[0].page_id}.s{b.item}.{c}", b.item, [_plain(d) for d in D], None, by.get(c), named=True))
        if last is not None and b.vide and not b.rows:
            last.words = f"Quantity measured on page {b.vide} of another book" if b.vide != "?" else "Quantity measured in another book"
        out += [*b.rows, *b.less, *(d for _, d in b.sums), *(d for d in (b.rate, b.amount) if d)]
    at = {f"{v.page.id}.t{ti}r{k}": n for n, (v, ti, k, _) in enumerate(_rows(views))}; out.sort(key=lambda d: (at.get(re.match(r".*?\.t\d+r\d+", d.id)[0], 0), d.id)); return out, segs, B


def _alone(b: Block, last: Draft) -> bool:
    """"50.0 m @ 474.13": the length itself stands on one line with its rate, and nothing else under this item could be a row of sizes that was not understood."""
    if b.rows or b.less or len(b.sums) != 1:
        return False
    own = {re.sub(r"\.(rate|amount|qty)$", "", d.id) for d in (last, b.rate, b.amount) if d is not None}
    return not any(f"{v.page.id}.t{ti}r{n}" not in own and sum(bool(_vals(_spot(c))) for k, c in r.cells.items() if k in (*SIZES, "quantity")) > 1 for _, v, ti, n, r in b.seen)


def _plain(d: Draft) -> Draft:
    """Within the deductions the rows are added up like any others."""
    return Draft(d.id, d.page_id, d.kind, d.words, d.item, d.figs, d.units, 1, d.box, d.why)


__all__ = ["book", "blocks", "in_order", "is_form", "plain"]
