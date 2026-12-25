"""Measurements in a table of the office's own, typed or ruled by hand, instead of the printed form of the book: Sl No | Chainage | No | L | B1 | B2 | Avg B | D | Qty.
The headings are often missing (they stand on an earlier sheet) or say little ("B1", "Avg B"), so the arithmetic settles what the columns are: number x length x breadth x depth = quantity, row after row."""
from __future__ import annotations
import re
from itertools import combinations
from statistics import median
from ..solve.figures import clean, value
from .printed import List_, meaning

SIZES = ("number", "length", "breadth", "depth"); PRICED = {"rate", "amount", "qty_this_bill", "qty_upto_date", "qty_last_bill", "upto_amount", "previous_amount", "rate_words"}
UNITS = re.compile(r"\b(cu\.?m|cum|sq\.?m|sqm|rmt|r\.?mt?r?|mtrs?|mt|m2|m3|nos?|kgs?|tonn?es?|m)\b\.?", re.I); AVERAGE = re.compile(r"\b(avg|average|mean)\b", re.I); SIDE = re.compile(r"^\W*b\s*([12])\b", re.I)


def size(t: str) -> float | None:
    """The figure of a cell: "= 1.02 Cum" is 1.02."""
    t = UNITS.sub(" ", re.sub(r"<[^>]*>", " ", t)).replace("=", " ").strip(" .:"); v = value(clean(t)) if re.fullmatch(r"[\d,. ]*\d[\d,. ]*", t) else None; return None if v is None else float(v)


def _tight(P: float, q: float) -> bool:
    return abs(P - q) <= .0062 + .0012 * q


def _multiply(V: list[list[float | None]], S: tuple[int, ...], q: int) -> tuple[int, int]:
    """Rows in which the columns S give the column q, and rows in which they could."""
    good = full = 0
    for r in V:
        F = [r[c] for c in S if r[c] is not None]
        if r[q] and len(F) >= 2:
            p = 1.
            for f in F:
                p *= f
            full += 1; good += _tight(p, r[q])
    return good, full


def _used(V: list[list[float | None]], S: tuple[int, ...], q: int, good: int) -> bool:
    """Do all these columns take part in the products? The number of an item stands in the row of its heading. In the rows below, its column is empty and changes no product, so the arithmetic alone would take it for a size."""
    G = [r for r in V if _multiply([r], S, q)[0]]; return sum(r[S[0]] is not None for r in G) >= .5 * good and all(any(r[c] is not None for r in G) for c in S)


def _by_place(l: List_, V: list[list[float | None]], S: tuple[int, ...], q: int, whole) -> tuple[str, ...]:
    """The names the columns S have by their place. The sizes always stand in the same order, and one that is not needed keeps its empty column: 1 | 15.70 | 0.90 | (empty) | 14.13 is a breadth of 0.90 without a depth. Only the rows that multiply are asked: a line across the table ("Detail Qty 12.29") may put its figure into the empty column. () when the count of columns does not fit."""
    rows = [r for r, v in zip(l.rows, V) if _multiply([v], S, q)[0]]; says = lambda c: {t.strip(" .:-") for r in rows if c < len(r) and (t := re.sub(r"<[^>]*>", "", r[c]).strip())}; C = [c for c in range(S[0], q) if c in S or not says(c)]; T = SIZES if whole(S[0]) else SIZES[1:]
    return tuple(T[C.index(c)] for c in S) if len(C) == len(T) and len(C) > len(S) else ()


def measured(l: List_) -> bool:
    """Is this a table of measurements? Then its columns get the names of the book."""
    n = len(l.roles); M = [meaning(h) if h.strip() else None for h in l.heads]
    if PRICED & set(M) or n < 3:
        return False
    M = ["breadth" if AVERAGE.search(h) and re.search(r"\bb|width", h, re.I) else None if SIDE.match(h) else m for h, m in zip(l.heads, M)]; M = [m if m not in M[:i] else None for i, m in enumerate(M)]
    if "number" not in M and "length" in M and (c := M.index("length") - 1) >= 0 and M[c] is None and re.search(r"\b(numbers?|nos?)\b", l.heads[c], re.I):
        M[c] = "number"                                       # "Dimensions Number": the band above the headings came with it
    V = [[size(t) for t in (*r, *[""] * n)[:n]] for r in l.rows]; full = [[t for r in l.rows if c < len(r) and (t := re.sub(r"<[^>]*>|[\s\-=]", "", r[c]))] for c in range(n)]
    N = [c for c in range(n) if M[c] not in ("item_no", "date", "description", "reference", "remark", "unit") and (k := sum(r[c] is not None for r in V)) >= 2 and k >= .6 * len(full[c])]; named = {m for m in M if m in (*SIZES, "quantity")}
    Q = [M.index("quantity")] if "quantity" in M else [c for c in N if sum(x < c for x in N) >= 2]; best: tuple = ((0, 0., 0, 0), (), 0, 0)
    for q in Q:
        L = [c for c in N if c != q and (c < q or M[c] in SIZES)][:7]
        for k in range(2, min(4, len(L)) + 1):
            for S in combinations(L, k):
                good, may = _multiply(V, S, q)
                if good and good >= .5 * may and _used(V, S, q, good):
                    best = max(best, ((good, sum(M[c] in SIZES for c in S), k, sum(S)), S, q, may))
    (good, *_), S, q, may = best; three = sum(1 for r in V if r[q] and sum(r[c] is not None and r[c] != 1 for c in S) >= 2 and sum(r[c] is not None for c in S) >= 3) if S else 0
    wrote = "quantity" in M and any(r[M.index("quantity")] is not None for r in V)
    if not (len(named) >= 4 and wrote and {"length", "number"} & named or len(named) >= 3 and wrote and good >= 2 or good >= 3 and good >= .6 * may and len(S) >= 3 and three >= 2):
        return False
    R: list[str | None] = [m if m in ("item_no", "description", "date", "reference", "remark", "unit") else None for m in M]
    if good >= 2 and len(S) >= 2 or not named:
        R[q] = "quantity"; S = tuple(sorted(S)); free = [s for s in SIZES if s not in {M[c] for c in S}]; whole = lambda c: all(r[c] is None or r[c] == int(r[c]) and r[c] < 400 for r in V); mid = lambda c: median([r[c] for r in V if r[c] is not None])
        for c in S:
            R[c] = M[c] if M[c] in SIZES else None
        bare = [c for c in S if R[c] is None]
        if len(bare) == len(S) and (P := _by_place(l, V, S, q, whole)):
            for c, s in zip(S, P):
                R[c] = s
            bare = []; free = []
        if bare and "number" in free and not (len(bare) == len(S) == 4) and not whole(bare[0]):
            free.remove("number")                             # no column of counts here: length, breadth, depth
        for i, c in enumerate(bare):
            if len(free) > len(bare) - i and i == len(bare) - 1 and "depth" in free and mid(c) < 1.:
                R[c] = "depth"; free.remove("depth")          # the last of two or three sizes, and less than a metre: a depth
            elif free:
                R[c] = free.pop(0)
        for c in N:                                           # a column of ones changes no product, so the arithmetic did not ask for it
            if R[c] is None and c < min(S) and "number" not in R and whole(c) and M[c] is None:
                R[c] = "number"
        for c in range(n):
            if R[c] is None and M[c] in SIZES and M[c] not in R:
                R[c] = M[c]
    else:
        R = [m if m in (*SIZES, "quantity") else r for m, r in zip(M, R)]
    if "breadth" in R:                                        # B1, B2 and their mean
        b = R.index("breadth"); O = [c for c in N if R[c] is None and c < b]
        for x, y in combinations(O, 2):
            T = [r for r in V if r[x] is not None and r[y] is not None and r[b] is not None]
            if len(T) >= 2 and sum(abs((r[x] + r[y]) / 2 - r[b]) < .0151 for r in T) >= .6 * len(T):
                R[x], R[y] = "breadth_1", "breadth_2"; break
    if "description" not in R:
        W = [(sum(len(t) for t in full[c] if re.search(r"[^\W\d_]{2}", t)), -c) for c in range(n) if R[c] is None]
        if W and max(W)[0] > 3:
            R[-max(W)[1]] = "description"
    l.roles = R; return True


def filled(rows: list[dict[str, float | None]]) -> int:
    """How much a table says as measurements: its figures under a size or a quantity, those of a row that multiplies out counted twice."""
    n = 0
    for r in rows:
        F = [r[k] for k in SIZES if r.get(k) is not None]; q = r.get("quantity"); p = 1.
        for f in F:
            p *= f
        n += (len(F) + (q is not None)) * (2 if q and len(F) > 1 and _tight(p, q) else 1)
    return n
