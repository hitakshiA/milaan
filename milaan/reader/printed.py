"""Printed lists on pages our own cutting can't rule: an open book photographed over the fold, a list that runs on without its headings, lines that lean.

Patram reads the whole page and writes such a list out as a table, mostly without a fault. What that table does not say is WHERE each figure stands, and one look is not a proof. So:
  1. the columns get their meaning from the headings, or, where a page has none, from the sums: the two columns that multiply to a third are quantity, rate and amount
  2. every figure is looked for among the pieces of ink that were read by themselves, which gives its place and a second look that never saw the rest of the page
  3. figures still without a second look are cut out at the place the row and the column call for, and read alone (page.py asks for those)
A page whose boxes our own cutting did find stays with the boxes.
"""
from __future__ import annotations
import re
from collections import Counter, defaultdict
from dataclasses import dataclass, field
import numpy as np
from ..solve.figures import clean, value
from .led import _counting, spread
from .roles import plain, role_of, row_kind

FIG = re.compile(r"^\W*(?:rs\.?|₹)?\s*\(?\d[\d,]*(?:\.\d+)?\)?\s*(?:/-|=\s*\d\d)?\s*(?:cum|sqm|sq\.?\s?m|rmt|r\.?m|mtrs?|m|kgs?|mt|tonn?es?|nos?)?\W*$", re.I)
TOKEN = re.compile(r"\d[\d,]*(?:\.\d+)?")
MONEY = ("rate", "amount", "upto_amount", "previous_amount")


@dataclass
class Token:
    """One figure that was read by itself, with its place."""
    text: str
    v: object
    x: float
    y: float
    at: dict
    looks: list[dict]
    small: bool                                               # it stood alone in its look


@dataclass
class List_:
    heads: list[str]
    roles: list[str | None]
    rows: list[list[str]]
    first: int = 0                                            # which table of the page reading it came from
    at: dict[tuple[int, int], dict] = field(default_factory=dict)
    looks: dict[tuple[int, int], list[dict]] = field(default_factory=dict)
    x: list[float] = field(default_factory=list)
    y: list[float] = field(default_factory=list)
    moved: int = 0                                            # columns of words put in front of it from the page beside it
    known: tuple = ({}, 0.)                                   # row -> places known to lie on its line; width of one digit


def figure(t: str) -> str:
    """The figure of a cell that holds nothing else."""
    t = re.sub(r"<[^>]*>", " ", t).strip(); return clean(t) if FIG.match(t) and value(clean(t)) is not None else ""


def meaning(h: str) -> str | None:
    """What a heading of a bill means, with the band above it: "Present measurement Qty", "Total upto date Cost"."""
    p = plain(h)
    if not p:
        return None
    if re.search(r"remark|शेरा|टिप्पणी", p):
        return "remark"
    if re.search(r"in words|अक्षरी|शब्दों", p):
        return "rate_words" if "rate" in p or "rupee" in p else None
    when = "upto" if re.search(r"up ?to ?date|cumulative|आजपर्यंत|अब तक", p) else "last" if re.search(r"previous|last bill|मागील|पिछल", p) else "this" if re.search(r"present|this bill|since|या देयक|इस बिल", p) else None
    what = "amount" if re.search(r"amount|\bcost\b|\bvalue\b|रक्कम|राशि", p) else "rate" if re.search(r"\brate\b|दर\b", p) else "qty" if re.search(r"\bqty|quantity|परिमाण|मात्रा", p) else None
    if what == "rate":
        return "rate"
    if when and what:
        return {"upto": {"amount": "upto_amount", "qty": "qty_upto_date"}, "last": {"amount": "previous_amount", "qty": "qty_last_bill"}, "this": {"amount": "amount", "qty": "qty_this_bill"}}[when][what]
    return role_of(h)


def _by_sums(rows: list[list[str]], n: int) -> list[str | None]:
    """Columns without headings: a x b = c on most rows, to the paisa or to the rupee."""
    V = [[value(figure(c)) if c else None for c in r] + [None] * (n - len(r)) for r in rows]; best = (0, None); R: list[str | None] = [None] * n
    for a in range(n):
        for b in range(a + 1, n):
            for c in range(b + 1, n):
                full = [r for r in V if r[a] is not None and r[b] is not None and r[c]]; good = sum(abs(float(r[a]) * float(r[b]) - float(r[c])) <= .501 for r in full)
                if good >= 2 and good >= .7 * len(full) and good > best[0]:
                    best = (good, (a, b, c))
    if best[1]:
        a, b, c = best[1]; R[a], R[b], R[c] = "quantity", "rate", "amount"
        for k in range(c + 1, n):                             # the same again "up to date"
            for s, name in ((a, "qty_upto_date"), (c, "upto_amount")):
                P = [(r[s], r[k]) for r in V if r[s] is not None and r[k] is not None]
                if len(P) > 1 and name not in R and sum(x == y for x, y in P) > .8 * len(P) and any(y for _, y in P) and R[k] is None:
                    R[k] = name
    from ..links import _UNIT, norm_unit
    U = set(_UNIT.values())
    for k in range(n):
        T = [r[k].strip() for r in rows if k < len(r) and r[k].strip()]
        if R[k] or not T:
            continue
        if sum(norm_unit(t) in U for t in T) > .6 * len(T):
            R[k] = "unit" if "unit" not in R else None
        elif np.mean([len(t) for t in T]) > 24 and "description" not in R:
            R[k] = "description"
        elif k < 2 and "item_no" not in R and (N := [int(re.match(r"\d+", t)[0]) for t in T if re.fullmatch(r"\d{1,3}\W?", t)]) and len(N) > .5 * len(T) and all(p < q for p, q in zip(N, N[1:])):
            R[k] = "item_no"
    return R


def _heading(r: list[str]) -> bool:
    """A row of headings: names of columns, and no figures except the printed numbers of the columns, 7 and 8 beside "Length"."""
    F = [t.strip() for t in r if figure(t)]; return sum(bool(meaning(t)) for t in r) >= 2 and len(F) < 5 and all(re.fullmatch(r"\d{1,2}", t) for t in F) and all(0 < int(b) - int(a) < 6 for a, b in zip(F, F[1:]))


def _top(S: list[tuple[bool, list[str]]]) -> int:
    """Where the headings begin. Above them a form often has lines of its own ("Name of work", "Date of commencement"), which Patram writes into the same table."""
    if S[0][0] or _heading(S[0][1]):
        return 0
    return next((k for k in range(1, min(8, len(S) - 1)) if _heading(S[k][1]) and len({meaning(t) for t in S[k][1]} - {None}) > 2 and not any(sum(bool(figure(t)) for t in r) > 2 for _, r in S[:k])), 0)


AGREED = re.compile(r"schedule\W{0,3}b\b|\btender|\bestimate|\bsanction|\bagree(d|ment)|\bb\.?o\.?q\b", re.I); NOW = re.compile(r"limit|paid|actual|execut|measure|excess|above|below|differ|saving|variation|%|percent", re.I)


def _agreed(heads: list[str], R: list[str | None]) -> list[str | None]:
    """A bill often repeats the agreement beside its own columns: "As per Schedule-B: Qty, Rate, Amount". Those are not what this bill claims."""
    if not {"qty_this_bill", "qty_upto_date", "qty_last_bill", "upto_amount", "previous_amount"} & set(R):
        return R
    return [{"quantity": "qty_agreement", "amount": "agreed_amount"}.get(r or "", r) if AGREED.search(h) and not NOW.search(h) else r for h, r in zip(heads, R)]


def serial(rows: list[list[str]], R: list[str | None]) -> list[str | None]:
    """1, 2, 3, 4 down the page are the numbers of the rows, whatever heading they ended up under. No work comes in such quantities."""
    if "item_no" in R:
        return R
    for c, name in enumerate(R[:2]):
        N = [t.strip(" .)") for r in rows if re.search(r"\d", t := r[c])]      # "In figures" under the heading is no number
        if name in ("quantity", "qty_agreement", "qty_this_bill", "rate") and len(N) >= 4 and all(re.fullmatch(r"\d{1,3}", t) for t in N) and sum(int(b) - int(a) == 1 for a, b in zip(N, N[1:])) >= .8 * (len(N) - 1):
            return ["item_no" if k == c else r for k, r in enumerate(R)]
    return R


def _tables(text: str) -> list[List_]:
    out = []
    for i, tb in enumerate(re.findall(r"<table[^>]*>(.*?)(?:</table>|$)", text, re.S)):
        S = [(h, r) for h, r in spread(tb) if any(c.strip() for c in r)]
        if not S:
            continue
        n = Counter(len(r) for _, r in S).most_common(1)[0][0]; heads = [""] * n; k = _top(S)
        while k < len(S) and k < 9 and (S[k][0] or _heading(S[k][1])):
            for c, t in enumerate(S[k][1][:n]):
                if t and t not in heads[c] and not re.fullmatch(r"\d{1,2}", t):
                    heads[c] = (heads[c] + " " + t).strip()
            k += 1
        rows = [(r + [""] * (n - len(r)))[:n] for _, r in S[k:]]
        if len(rows) > 1 and _counting(rows[0]):
            rows = rows[1:]
        R = _agreed(heads, [meaning(h) for h in heads]); R = [r if r and r not in R[:j] else None for j, r in enumerate(R)]; sums = _by_sums(rows, n)
        if not {"rate", "amount"} & set(R):
            R = [r or (s if s not in R else None) for r, s in zip(R, sums)] if any(R) else sums
        elif "description" not in R or "unit" not in R:
            R = [r or (s if s in ("description", "unit", "item_no") and s not in R else None) for r, s in zip(R, sums)]
        out.append(List_(heads, serial(rows, _units(rows, R)), rows, i))
    return out


def _units(rows: list[list[str]], R: list[str | None]) -> list[str | None]:
    """A heading over two bands can end up one column beside its figures. Where the units stand is where the units are written."""
    from ..links import _UNIT, norm_unit
    U = set(_UNIT.values()); full = [[t for r in rows if (t := re.sub(r"<[^>]*>", "", r[c]).strip())] for c in range(len(R))]; C = [c for c, T in enumerate(full) if len(T) > 1 and len(T) >= .3 * len(rows) and sum(norm_unit(t) in U for t in T) > .8 * len(T)]
    if len(C) != 1 or R[C[0]] in ("unit", "description") or "unit" in R and full[R.index("unit")]:
        return R
    return ["unit" if c == C[0] else None if k == "unit" else k for c, k in enumerate(R)]


def _numbered(l: List_) -> list[int]:
    """Rows that begin an item."""
    k = l.roles.index("item_no") if "item_no" in l.roles else 0; return [i for i, r in enumerate(l.rows) if re.fullmatch(r"\W*\d{1,3}\W*", r[k])]


def _halves(L: list[List_]) -> list[List_]:
    """An open book: the words stand on the left page, their figures on the right one, and Patram writes two tables. Item by item they belong together when there are as many."""
    out: list[List_] = []; i = 0
    while i < len(L):
        a = L[i]; b = L[i + 1] if i + 1 < len(L) else None
        if b is not None and not {"rate", "amount", "quantity", "qty_this_bill"} & set(a.roles) and {"rate", "amount"} <= set(b.roles) and "description" not in b.roles:
            A = _numbered(a); B = [j for j, r in enumerate(b.rows) if figure(r[b.roles.index("rate")])]; word = lambda r: max(r, key=len)
            if len(A) == len(B) and A:
                w = len(b.roles); no = a.roles.index("item_no") if "item_no" in a.roles else 0; rows = []
                for j, r in enumerate(b.rows):
                    if j in B:
                        s = A[B.index(j)]; e = next((x for x in A if x > s), len(a.rows)); W = " ".join(word(q) for q in a.rows[s:e] if not re.search(r"\btotal\b", word(q), re.I) or len(word(q)) > 24); rows.append([a.rows[s][no], re.sub(r"<[^>]*>", "", W)] + r)
                    else:
                        rows.append(["", "Total" if row_kind(" ".join(x for q in a.rows for x in q if len(x) < 24)) == "total" else ""] + r)
                out.append(List_(["", ""] + b.heads, ["item_no", "description"] + b.roles, rows, b.first, moved=2)); i += 2; assert len(out[-1].roles) == w + 2; continue
        out.append(a); i += 1
    return out


def pool(reads: list[dict]) -> list[Token]:
    """Every figure read by itself. A look that caught two or three figures of one row is shared out over its width."""
    G: dict[tuple, list[dict]] = defaultdict(list)
    for r in reads:
        if r["kind"] in ("line", "cell") and r.get("box") and r["finish"] != "error" and "<img" not in r["text"]:
            G[(r["kind"], r.get("line"), r.get("table"), r.get("row"), r.get("col"))].append(r)
        elif r["kind"] == "found" and "tab" not in r and r["finish"] != "error":      # pointed at (point.py); those with a row and a column of their own go straight there
            G[("found", r["box"]["x0"], r["box"]["y0"], None, None)].append(r)
    out = []
    for R in G.values():
        t = re.sub(r"<[^>]*>", " ", R[0]["text"]); t = re.sub(r"\s+", " ", t).strip(); b = R[0]["box"]; F = [m for m in TOKEN.finditer(t)]
        if not F or len(F) > 6 or len(re.findall(r"[^\W\d_]", t)) > 8:
            continue
        for m in F:
            s = clean(m[0]); v = value(s)
            if v is None:
                continue
            w = b["x1"] - b["x0"]; x0, x1 = b["x0"] + w * m.start() / max(1, len(t)), b["x0"] + w * m.end() / max(1, len(t)); alone = len(F) == 1; L = [{"view": r.get("view") or "words", "text": re.sub(r"<[^>]*>", " ", r["text"]).strip(), "candidates": r["candidates"], "sure": r["sure"]} for r in R] if alone else [{"view": "words", "text": m[0], "candidates": [], "sure": R[0]["sure"]}]
            out.append(Token(s, v, (x0 + x1) / 2, (b["y0"] + b["y1"]) / 2, {**b, "x0": round(x0, 5), "x1": round(x1, 5)}, L, alone))
    return out


def figured(l: List_) -> list[int]:
    """Columns that hold figures, whether or not this page says which ones."""
    out = []
    for c, r in enumerate(l.roles):
        F = [bool(figure(x[c])) for x in l.rows if re.sub(r"<[^>]*>|[\s\-]", "", x[c])]
        if r and r not in ("description", "unit", "item_no", "rate_words", "remark") or r is None and F and sum(F) >= .5 * len(F) and not (c < 2 and all(re.fullmatch(r"\W*\d{1,3}\W*", x[c]) or not x[c].strip() for x in l.rows)):
            out.append(c)
    return out


def _place(l: List_, P: list[Token], own: dict[tuple[int, int], list[dict]] | None = None, ink: dict[int, float] | None = None, tilt: float | None = None) -> None:
    """Rows and columns of a written-out table -> places on the page. own: figures Patram pointed at. ink, tilt: columns and slope of the lines, found by the writing itself (columns.py)."""
    cols = figured(l); cells = [(i, c, value(figure(r[c]))) for i, r in enumerate(l.rows) for c in cols if figure(r[c])]; T: dict[object, list[tuple[int, int]]] = defaultdict(list); Q: dict[object, list[Token]] = defaultdict(list)
    for i, c, v in cells:
        T[v].append((i, c))
    for p in P:
        Q[p.v].append(p)
    pin: dict[tuple[int, int], Token] = {}
    for (i, c), R in (own or {}).items():
        if i < len(l.rows) and c < len(l.roles) and c in cols and value(figure(l.rows[i][c])) is not None:
            b = R[0]["box"]; s = clean(R[0]["text"]); pin[i, c] = Token(s, value(s), (b["x0"] + b["x1"]) / 2, (b["y0"] + b["y1"]) / 2, b, [{k: r[k] for k in ("view", "text", "candidates", "sure")} for r in R], True)
    for v, W in T.items():                                    # a figure that stands as often on the page as in the table, in one row or alone
        S = Q.get(v, [])
        if v and len(S) == len(W) and (len(W) == 1 or len({i for i, _ in W}) == 1 and max(p.y for p in S) - min(p.y for p in S) < .02) and len(str(v)) > 3:
            for k, p in zip(sorted(W, key=lambda w: w[1]), sorted(S, key=lambda p: p.x)):
                pin.setdefault(k, p)
    alone: dict[int, list[Token]] = defaultdict(list)         # a figure that belongs to one row only and was seen less often than it stands there: which column it is remains open, but the height of the row is known
    for v, W in T.items():
        S = Q.get(v, []); r = {i for i, _ in W}
        if v and len(r) == 1 and 0 < len(S) < len(W) and max(p.y for p in S) - min(p.y for p in S) < .02 and len(str(v)) > 3:
            alone[next(iter(r))] += S
    if ink:                                                   # the ink knows the columns: a figure that stands three times in a row was perhaps given to the wrong one
        pin = {(i, c): p for (i, c), p in pin.items() if c in ink and abs(p.x - ink[c]) < .03}
    few = len({i for i, _ in pin} | set(alone)) < 3
    if few or len(pin) < 3 and not ink:
        for k, p in pin.items():                              # too few to say where the columns stand, but these have their place
            l.at[k] = p.at; l.looks[k] = list(p.looks)
        if few:
            return
    fit = lambda pairs: (lambda a: (float(a[0]), float(a[1])))(np.polyfit([p[0] for p in pairs], [p[1] for p in pairs], 1)) if len({p[0] for p in pairs}) > 1 else (0., pairs[0][1])
    for turn in range(2):
        X = {c: x for c, x in (ink or {}).items() if c in cols} | {c: float(np.median([p.x for (i, k), p in pin.items() if k == c])) for c in {c for _, c in pin}}; slope = []
        for i in {i for i, _ in pin}:
            S = sorted((p for (j, _), p in pin.items() if j == i), key=lambda p: p.x); slope += [(b.y - a.y) / (b.x - a.x) for a, b in zip(S, S[1:]) if b.x - a.x > .04]
        k = tilt if tilt is not None else float(np.clip(np.median(slope), -.08, .08)) if len(slope) > 2 else 0.; Y = {i: float(np.median([p.y - k * p.x for (j, _), p in pin.items() if j == i] or [p.y - k * p.x for p in alone[i]])) for i in {i for i, _ in pin} | set(alone)}
        I = sorted(Y); keep = []                              # heights grow down the page
        for i in I:
            while keep and Y[keep[-1]] >= Y[i] and len([1 for (j, _) in pin if j == keep[-1]]) <= len([1 for (j, _) in pin if j == i]):
                keep.pop()
            if not keep or Y[keep[-1]] < Y[i]:
                keep.append(i)
        Y = {i: Y[i] for i in keep}; gap = float(np.median([(Y[b] - Y[a]) / (b - a) for a, b in zip(keep, keep[1:])])) if len(keep) > 1 else 0.
        if gap:                                               # the page reading slipped a line in one column: "0.79" stands there once, but beside the next row
            pin = {(i, c): p for (i, c), p in pin.items() if i not in Y or abs(p.y - k * p.x - Y[i]) < .45 * gap or (i, c) in (own or {}) or sum(j == i for j, _ in pin) < 3}
        if turn or not Y:
            break
        for i, c, v in cells:                                 # the rest: nearest piece with the same figure
            if (i, c) in pin or i not in Y or c not in X:
                continue
            C = [p for p in P if p.v == v and abs(p.x - X[c]) < .035 and abs(p.y - k * p.x - Y[i]) < .015]
            if C:
                pin[i, c] = min(C, key=lambda p: abs(p.x - X[c]) + abs(p.y - k * p.x - Y[i]))
    base = [*pin.values()] or [p for S in alone.values() for p in S]
    if not Y or not base:
        return
    l.known = ({i: [(p.x, p.y) for (j, _), p in pin.items() if j == i] or [(p.x, p.y) for p in alone[i]] for i in Y}, float(np.median([(p.at["x1"] - p.at["x0"]) / max(1, len(p.text)) for p in base])))
    if not X or len(pin) < 3 and not ink:
        return
    I = sorted(Y); A, B = fit([(i, Y[i]) for i in I]); C = sorted(X); D, E = fit([(c, X[c]) for c in C]); ii = np.array(I, float); yy = np.array([Y[i] for i in I]); xx = np.array([X[c] for c in C]); high = float(np.median([p.at["y1"] - p.at["y0"] for p in base])); wide = l.known[1]
    ry = lambda i: float(np.interp(i, ii, yy)) if I[0] <= i <= I[-1] else yy[0] + A * (i - I[0]) if i < I[0] else yy[-1] + A * (i - I[-1]); cx = lambda c: X[c] if c in X else float(np.interp(c, C, xx)) if C[0] <= c <= C[-1] else xx[-1] + D * (c - C[-1]) if c > C[-1] else xx[0] + D * (c - C[0]); page = base[0].at["page_id"]; taken = {id(p) for p in pin.values()}
    for i, c, v in cells:
        p = pin.get((i, c)); x, y = cx(c), ry(i)
        if p is None:                                         # something else was read at this very place: a look that differs, and it has to count
            near = [q for q in P if id(q) not in taken and abs(q.x - x) < .02 and abs(q.y - k * q.x - y) < .6 * high and q.small and len(q.text) >= .6 * len(figure(l.rows[i][c]))]; p = min(near, key=lambda q: abs(q.x - x) + abs(q.y - k * q.x - y)) if near and i in Y and c in X else None
        if p is not None:
            taken.add(id(p)); l.at[i, c] = p.at; l.looks[i, c] = list(p.looks)
        elif (i in Y or I[0] < i < I[-1]) and (c in X or len(X) > 1):      # with one column known nobody can say where the others are
            w = .55 * wide * max(3, len(figure(l.rows[i][c]))); yc = y + k * x; l.at[i, c] = {"page_id": page, "x0": round(max(0., x - w), 5), "y0": round(max(0., yc - .6 * high), 5), "x1": round(min(1., x + w), 5), "y1": round(min(1., yc + .6 * high), 5)}
    l.x = [cx(c) if c in cols and (c in X or len(X) > 1) else -1. for c in range(len(l.roles))]; l.y = [ry(i) + k * (np.mean(C and xx)) for i in range(len(l.rows))]


def _own(reads: list[dict], l: List_) -> dict[tuple[int, int], list[dict]]:
    out: dict[tuple[int, int], list[dict]] = defaultdict(list)
    for r in reads:
        if r["kind"] == "found" and r.get("tab") == l.first and r["finish"] != "error":
            out[r["row"], r["col"] + l.moved].append(r)
    return out


def _ink(reads: list[dict], l: List_) -> tuple[dict[int, float], float | None]:
    r = next((r for r in reads if r["kind"] == "columns" and r["tab"] == l.first), None)
    return ({int(c) + l.moved: x for c, x in r["x"].items()}, r.get("tilt")) if r else ({}, None)


def _named(l: List_) -> bool:
    return {"rate", "amount"} <= set(l.roles) and sum(bool(figure(r[l.roles.index("amount")])) for r in l.rows) >= 2


def all_lists(reads: list[dict]) -> list[List_]:
    """Every table of figures on one page as the whole-page reading gives it, each figure with its place and its looks. What the columns mean may only come out when all pages of the paper are seen together (build/priced.py)."""
    page = next((r for r in reads if r["kind"] == "page"), None)
    if page is None or "<table" not in page["text"]:
        return []
    L = _tables(page["text"]); P = pool(reads); own = [r for r in reads if r["kind"] == "print" and r["finish"] != "error"]
    for l in L:
        if (P or _own(reads, l)) and len(figured(l)) > 1:
            _place(l, P, _own(reads, l), *_ink(reads, l))
        for r in own:
            if r.get("tab") == l.first:
                l.looks.setdefault((r["row"], r["col"]), []).append({k: r[k] for k in ("view", "text", "candidates", "sure")}); l.at.setdefault((r["row"], r["col"]), r["box"])
    return L


def lists_of(reads: list[dict]) -> list[List_]:
    """The lists of one page whose columns this page names by itself."""
    page = next((r for r in reads if r["kind"] == "page"), None)
    if page is None or "<table" not in page["text"]:
        return []
    L = [l for l in _halves(_tables(page["text"])) if _named(l)]
    if not L:
        return []
    P = pool(reads)
    for n, l in enumerate(L):
        if P or _own(reads, l):
            _place(l, P, _own(reads, l), *_ink(reads, l))
        for r in reads:
            if r["kind"] == "print" and (r["list"] == n if "list" in r else r["tab"] == l.first) and r["finish"] != "error":
                at = (r["row"], r["col"] + (0 if "list" in r else l.moved)); l.looks.setdefault(at, []).append({k: r[k] for k in ("view", "text", "candidates", "sure")}); l.at.setdefault(at, r["box"])
    return L


def covered(l: List_, sheets: list) -> bool:
    """Did our own cutting find this list too? Then its boxes are used."""
    want = {value(figure(c)) for r in l.rows for c in r if figure(c)} - {None}
    for s in sheets:
        full = sum(any(b.looks for b in r) for r in s.boxes[s.head:]) if s.led is None else 0
        if full > 1.4 * len(l.rows) + 1 or "rate" in l.roles and "rate" not in s.roles:
            continue                                          # cut into the lines of its sentences, or the rates are not where it says: the page's own reading is better
        if "rate" in l.roles and s.led is None:
            c = s.roles.index("rate"); T = [b.best() for b in (r[c] for r in s.boxes[s.head:]) if b.best()]
            if sum(bool(figure(t)) for t in T) < .5 * len(T):
                continue
        if s.led is None and {"rate", "amount"} & set(s.roles) and len({r for r in s.roles if r}) > 2:
            have = {value(clean(k["text"])) for b in s.boxes[s.head:] for c in b for k in c.looks}
            if want and len(want & have) >= .7 * len(want):
                return True
    return False


def sheet(l: List_, reads: list[dict]):
    """The list in the shape every later step knows."""
    from .sheet import Box, TableSheet
    n = len(l.roles); page = next(r for r in reads if r["kind"] == "page"); X = [x for x in l.x if x >= 0]; pid = next((r["box"]["page_id"] for r in reads if r.get("box")), "")
    c = list(l.x) if l.x else [(i + .5) / n for i in range(n)]
    first = min((v for v in c if v >= 0), default=.5)
    for i in range(n):                                        # columns of words: spread between their neighbours
        if c[i] < 0:
            a = next((c[j] for j in range(i - 1, -1, -1) if c[j] >= 0), None); b = next((c[j] for j in range(i + 1, n) if c[j] >= 0), None); c[i] = (a + b) / 2 if a is not None and b is not None else b * .5 if b is not None else (a + 1) / 2 if a is not None else .5
    e = [0.] + [round((a + b) / 2, 5) for a, b in zip(c, c[1:])] + [1.]; e = [max(e[:i + 1]) for i in range(len(e))]; m = len(l.rows); y = l.y or [(i + 1) / (m + 1) for i in range(m)]; g = [(a + b) / 2 for a, b in zip(y, y[1:])]; rows = [(max(0., g[i - 1] if i else y[0] - (g[0] - y[0] if g else .02)), min(1., g[i] if i < m - 1 else y[-1] + (y[-1] - g[-1] if g else .02))) for i in range(m)]
    B = [[Box(i, j, l.at.get((i, j)), True, ([{"view": "page", "text": re.sub(r"<[^>]*>", " ", t).strip(), "candidates": [], "sure": 0.}] if t.strip() else []) + l.looks.get((i, j), [])) for j, t in enumerate(r)] for i, r in enumerate(l.rows)]
    return TableSheet(e, rows, 0, list(l.heads), list(l.roles), B)
