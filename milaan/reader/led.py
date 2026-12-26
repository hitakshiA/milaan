"""Forms on which people write across the columns.

On the measurement books of many cities the page has long columns and no lines between the rows. A sentence starts under "Description" and runs on through Number, Length, Breadth and Depth; the next row holds sizes in those same columns. Cut at the column lines, the sentence falls into pieces that mean nothing.
Here the reading of the WHOLE page leads: it says which rows there are and what belongs together. Our own cutting says where each figure stands. The two are joined column by column: figures under each other in one column have the same order in both, so the slant of the writing does not matter.
What only one of the two saw is kept apart: a row of figures the whole-page reading left out is added from the boxes; a row that no ink stands behind is dropped.
"""
from __future__ import annotations
import copy, re
from dataclasses import dataclass, field
from decimal import Decimal
from difflib import SequenceMatcher
from functools import lru_cache
from itertools import product
import numpy as np
from ..solve.figures import clean, value
from .point import amounts, pointed
from .roles import NUMBERS, plain, role_of

SIZES = ("number", "length", "breadth", "depth")
FIGS = SIZES + ("quantity", "reference")
WORD = re.compile(r"[^\W\d_]{3,}")
LABEL = re.compile(r"\b(total|tot|net|deduct\w*|less)\b\.?\s*(qty|quantity|qt)?|\bq\W?ty\.?\s*l[a-z]{0,3}\.?\s*t[o0]?\b|\blimited\b|एकूण|कुल|ಒಟ್ಟು", re.I)
RATE = re.compile(r"(?:@|\bat\b)\s*(?:rs\.?|₹)?|(?:rs\.?|₹)\s*[\d.,]+\s*/|/\s*(?:cum|sqm|sq\.?m|mtr|rmt|kg|tonn?e|mt|no|nos|each)\b", re.I)

RATE_LINE = re.compile(r"(?:@|\b[rR]s\b\.?|₹)[^\d\n]{0,8}\d[\d,]*\.\d{1,2}(?:\s*/\s*[A-Za-z.]{1,8})?|\d[\d,]*\.\d{1,2}\s*/\s*(?:cum|sqm|sq\.?\s?m|mtr|rmt|r\.?m|kg|tonn?e|mt|no|nos|each)\b", re.I)


@dataclass
class Cell:
    looks: list[dict] = field(default_factory=list)           # {"view", "text", "candidates", "sure"}
    at: dict | None = None                                    # where it stands on the page
    from_: tuple[int, int] | None = None                      # row and column of our own cutting


@dataclass
class LedRow:
    cells: dict[str, Cell] = field(default_factory=dict)      # role -> what stands there
    y: tuple[float, float] = (0., 0.)
    only: str = ""                                            # "box": the whole-page reading left this row out

    def text(self, role: str) -> str:
        c = self.cells.get(role); return next((l["text"] for l in c.looks if l["text"]), "") if c else ""


def spread(tb: str, full: bool = False, ends: bool = True) -> list[tuple[bool, list[str]]]:
    """A table as Patram writes it -> rows of cells with every span laid out. True: a row of headings. full: a value that reaches over several cells stands in each of them, not only in the first. ends: headings end with the head of the table."""
    out: list[tuple[bool, list[str]]] = []; hold: dict[int, tuple[int, str, bool]] = {}; wide = 0
    for tr in re.findall(r"<tr[^>]*>(.*?)(?:</tr>|(?=<tr)|$)", tb, re.S):
        row: list[str] = []; C = re.findall(r"<t([dh])([^>]*)>(.*?)(?:</t[dh]>|(?=<t[dh])|$)", tr, re.S); head = bool(C) and all(k == "h" for k, *_ in C); span = sum(min(20, int(m[1])) if (m := re.search(r'colspan="?(\d+)', a)) else 1 for _, a, _ in C)
        if ends and C and not head and span >= wide > 1:               # headings end with the head of the table: a row that fills the whole width has no room for one that was written a line too tall
            hold = {c: h for c, h in hold.items() if not h[2]}

        def wait() -> None:
            while len(row) in hold:
                n, t, top = hold[len(row)]; c = len(row); row.append(t)
                if n > 1:
                    hold[c] = (n - 1, t, top)
                else:
                    del hold[c]
        for _, a, t in C:
            wait(); t = re.sub(r"<[^>]*>", " ", t).strip(); m = re.search(r'colspan="?(\d+)', a); q = re.search(r'rowspan="?(\d+)', a); n = min(20, int(m[1])) if m else 1
            for k in range(n):
                if q and int(q[1]) > 1:
                    hold[len(row)] = (int(q[1]) - 1, t if head or full else "", head)
                row.append(t if head or full or not k else "")
        wait(); wide = max(wide, len(row)) if head else wide; out.append((head, row))
    return out


def _counting(r: list[str]) -> bool:
    """1 | 2 | 3 | ... | 8: the row of column numbers under the headings."""
    n = [int(c) for c in r if re.fullmatch(r"\d{1,2}", c)]; return len(n) >= 4 and len(n) >= len([c for c in r if c]) - 1 and all(0 < b - a < 3 for a, b in zip(n, n[1:]))


LISTED = re.compile(r">\s*\d{1,3}\s*[xX×]\s*\d{1,3}\s*<")      # a cell with "1x1" in it
PRINTED = ("date", "description", *FIGS)                       # columns 1 to 8 of the printed measurement form


def _by_number(r: list[str], roles: list[str | None]) -> list[str | None] | None:
    """The form prints 1 to 8 under its headings. Where at least four headings already agree with those numbers, the numbers say what the other columns are, also when "Dimensions" was written over one column too few."""
    N = [(i, int(c)) for i, c in enumerate(r) if re.fullmatch(r"[1-8]", c)]
    if len(N) < 4 or len({i - n for i, n in N}) > 1:
        return None
    d = N[0][0] - N[0][1] + 1; R = [PRINTED[i - d] if 0 <= i - d < 8 else None for i in range(len(r))]; own = [role_of(c) if c else None for c in r]
    return R if sum(a is not None and a in (b, o) for a, b, o in zip(R, [*roles, *[None] * len(r)], own)) >= 4 else None


def _own_page(roles: list[str | None]) -> list[str | None]:
    """A photo of an open book shows the page and a strip, or all, of the one beside it: Number ... Reference | Date, Description, Number ... Reference. Only the page that is there from its first column on is read; the other one has a picture of its own."""
    O = ("date", "description", *FIGS); at = [O.index(r) if r in O else None for r in roles]; parts: list[list[int]] = [[]]; last = -1
    for c, i in enumerate(at):
        if i is not None and i <= last:
            parts.append([]); last = -1
        if i is not None:
            last = i; parts[-1].append(c)
    if len(parts) < 2 or max(map(len, parts)) < 5:
        return roles
    best = max(parts, key=lambda P: (any(roles[c] == "description" for c in P) and len(P) > 4, len(P))); return [r if c in best else None for c, r in enumerate(roles)]


def body(text: str, ours: list[str | None]) -> tuple[list[dict[str, str]], list[str | None]]:
    """The rows of the largest table in a reading, each as role -> text."""
    counts = len(LISTED.findall(text)) > 3                    # a list of counted things. The repairs below were made for such pages; on pages with sizes they took away more than they gave
    T = [spread(t, ends=counts) for t in re.findall(r"<table[^>]*>(.*?)(?:</table>|$)", text, re.S)]; T = [t for t in T if t]
    if not T:
        return [], []
    t = max(T, key=lambda t: sum(len(r) for _, r in t)); roles: list[str | None] = []; first = 0; form = "quantity" in ours and sum(k in ours for k in SIZES) > 2
    if form and counts and (top := next((i for i, (_, r) in enumerate(t) if len({k for c in r if c and (k := role_of(c))}) > 4), 0)) > 4:
        t = t[top:]                                           # what is printed above the form, "Name of work" and "Date of commencement", was written into the table
    for i, (head, r) in enumerate(t[:5]):
        if form and counts and first and (N := _by_number(r, roles)):
            first = i + 1; roles = N; continue
        R = [role_of(re.sub(r"^dimensions\s*", "", c, flags=re.I)) for c in r]
        if _counting(r):
            first = i + 1; continue
        if head or sum(x in NUMBERS for x in R) >= 3 and not any(re.search(r"\d\.\d", c) for c in r) or first == i and sum(map(bool, R)) > 1 and not any(re.search(r"\d", c) for c in r):      # the last: the upper one of two rows of headings, "Full description | Dimensions | Contents"
            first = i + 1; roles = [R[c] if c < len(R) and R[c] else roles[c] if c < len(roles) else None for c in range(max(len(R), len(roles)))]
    if form and counts and roles[-4:] == ["breadth", "quantity", "reference", "depth"]:      # "Dimensions" was written over three columns, with four headings under it: the fourth one fell behind the last column
        roles[-4:] = FIGS[2:]
    roles = _own_page(roles); own = [r for i, r in enumerate(ours) if r and r not in ours[:i]]
    if form:
        from .sheet import form_roles
        roles = form_roles(roles)
    if sum(r in FIGS for r in roles) < 4 or len({r for r in roles if r}) < len([r for r in roles if r]):
        roles = own
    out = []
    for _, r in t[first:]:
        if _counting(r) or not any(r):
            continue
        L = roles
        if len(r) != len(roles):                              # a row with a box too few or too many: the figure with a unit stands under Contents
            k = next((i for i, c in enumerate(r) if re.search(r"\d\s*(cum|sqm|sq\.?m|mtr|kg|tonne|nos?)\b", c, re.I)), None); q = roles.index("quantity") if "quantity" in roles else None
            if k is not None and q is not None and k != q:
                r = r[:k] + [""] * (q - k) + r[k:] if k < q else r[:2] + [c for c in r[2:k] if c][-(q - 2):] + r[k:]
        d: dict[str, str] = {}
        for k, c in zip(L, r):
            if c and k:
                d[k] = f"{d[k]} {c}" if k in d else c
        if d:
            out.append(_tidy(d))
    return out, roles


def _shift(d: dict[str, str]) -> dict[str, str]:
    """An empty column was written out as "Nil" or "Sqm", and the figures behind it stand one box too far to the right: 8 | 1.50 | Nil | 3.00 | 36.00. The row itself shows it, because only then it multiplies out."""
    v = {k: value(clean(d.get(k, ""))) for k in FIGS}; q, r = v["quantity"], v["reference"]; S = [v[k] for k in SIZES if v[k] is not None]
    if q is None or r is None or not S:
        return d
    p = 1
    for x in S:
        p *= x
    if abs(p - q) > Decimal("0.011") and abs(p * q - r) <= Decimal("0.011"):
        out = dict(d); out["quantity"] = d["reference"]; free = [k for k in ("depth", "breadth") if v[k] is None]
        if free:
            out[free[0]] = d["quantity"]; out.pop("reference"); return out
    return d


def _tidy(d: dict[str, str]) -> dict[str, str]:
    """Words that stand under a size belong to the sentence; a label ("Total qty") and a rate ("@ Rs 182.32/cum") are kept as what they are."""
    out = dict(_shift(d)); words = []; sign = next((k for k in SIZES if re.fullmatch(r"\W*(?:@|₹|\bat\b|\brs\b)(?:\W|rs)*", out.get(k, ""), re.I)), None)
    if sign and "rate" not in out and (k := next((k for k in FIGS[FIGS.index(sign) + 1:] if k in out), None)) and k != "reference" and clean(out[k]):      # "@ Rs." in one box and the rate in the next
        out["rate"] = f"{out.pop(sign)} {out.pop(k)}"
    for k in (*SIZES, "quantity", "reference"):
        c = out.get(k, "")
        if not c:
            continue
        if RATE.search(c) and clean(c):
            out.setdefault("rate", c); out.pop(k)
        elif k != "reference" and LABEL.search(c) and not clean(LABEL.sub(" ", c)):
            out["label"] = (out.get("label", "") + " " + c).strip(); out.pop(k)
        elif k == "reference" and re.search(r"engineer|division|palike|\baee\b|\bsee\b|\bae\b|signature", c, re.I) and not re.search(r"\d{3,}", c):
            out.pop(k)
        elif k != "reference" and WORD.search(re.sub(r"\b(cum|sqm|mtr|rmt|tonn?e|nos?|cumulated|nil|kgs?)\b\.?", "", c, flags=re.I)) and not re.match(r"\W*(rs\.?\s*)?\d[\d.,]*\s*[a-z.]{0,6}\W*$", c, re.I):
            words.append(c); out.pop(k)
    # "Total qty" may also stand at the end of the words
    w = out.get("description", "")
    if w and RATE.search(w) and (m := re.search(r"@\s*(?:rs\.?)?\s*[\d.,]+\s*/?\s*[a-z.]*", w, re.I)) and "rate" not in out:
        out["rate"] = m[0]; out["description"] = (w[:m.start()] + w[m.end():]).strip()
    if words:
        out["description"] = " ".join([out.get("description", ""), *words]).strip()
    return {k: v for k, v in out.items() if v}


@lru_cache(1 << 16)
def alike(a: str, b: str) -> float:
    """How well two readings of one figure agree, -.6 to 1.2."""
    x, y = clean(a), clean(b)
    if not x or not y:
        return -.25 if x or y else 0.
    if value(x) is not None and value(x) == value(y):
        return 1.2 if len(re.sub(r"\D", "", x)) > 1 else .9
    p, q = re.sub(r"\D", "", x), re.sub(r"\D", "", y); return 1.4 * SequenceMatcher(None, p, q, False).ratio() - .6


def _order(A: list, B: list, score, skip_a: float, skip_b: float) -> list[tuple[int, int, float]]:
    n, m = len(A), len(B); S = np.zeros((n + 1, m + 1)); S[:, 0] = np.arange(n + 1) * skip_a; S[0] = np.arange(m + 1) * skip_b; W = np.zeros((n + 1, m + 1), int); W[1:, 0] = 1; W[0, 1:] = 2; M = [[score(a, b) for b in B] for a in A]
    for i in range(1, n + 1):
        for j in range(1, m + 1):
            o = (S[i - 1, j - 1] + M[i - 1][j - 1], S[i - 1, j] + skip_a, S[i, j - 1] + skip_b); W[i, j] = int(np.argmax(o)); S[i, j] = o[W[i, j]]
    i, j, P = n, m, []
    while i or j:
        if W[i, j] == 0:
            P.append((i - 1, j - 1, M[i - 1][j - 1])); i -= 1; j -= 1
        elif W[i, j] == 1:
            i -= 1
        else:
            j -= 1
    return P[::-1]


@lru_cache(1 << 14)
def _words(p: str, q: str) -> float:
    return SequenceMatcher(None, p, q, False).ratio()


def _rows_alike(a: dict[str, str], b: dict[str, str]) -> float:
    s = 0.
    for k in dict.fromkeys((*a, *b)):                          # always in the same order: the last decimal of this sum can decide between two rows
        x, y = a.get(k, ""), b.get(k, "")
        if k in FIGS or k == "rate":
            s += alike(x, y) if x and y else -.15
        elif x and y:
            p, q = plain(x)[:80], plain(y)[:80]; n = min(len(p), len(q)); s += 1.6 * max(_words(p, q), _words(p[:n], q[:n]) - .1 if n > 9 else 0.) - .7      # one of the two broke off early: "Providing and"
        elif k != "label":
            s -= .1
    for k, x in a.items():                                    # "1621.00" one column further to the right is still the same line
        if len(re.sub(r"\D", "", x)) > 4 and k != "description" and (v := value(clean(x))) is not None and any(j != k and j != "description" and value(clean(y)) == v for j, y in b.items()):
            s += 1.4
    return s


@dataclass
class Bit:
    """One piece of writing in a column, from our own cutting."""
    row: int
    col: int
    at: dict
    looks: list[dict]
    h: float
    taken: bool = False

    @property
    def cx(self) -> float:
        return (self.at["x0"] + self.at["x1"]) / 2

    @property
    def cy(self) -> float:
        return (self.at["y0"] + self.at["y1"]) / 2

    @property
    def text(self) -> str:
        o = {"box": 0, "wide": 1, "near": 2, "sharp": 3, "words": 4}; L = sorted((l for l in self.looks if l["text"] and l["text"] != "EMPTY"), key=lambda l: o.get(l["view"], 9)); return L[0]["text"] if L else ""

    @property
    def sure(self) -> float:
        return max((l.get("sure") or 0. for l in self.looks), default=0.)


def lead(reads: list[dict], t: int, roles: list[str | None], page_id: str = "") -> list[LedRow]:
    """The rows of form `t` of a page, led by the reading of the whole page."""
    lay = next(r for r in reads if r["kind"] == "layout"); g = lay["grids"][t]; W, H = lay["size"]; page = next((r for r in reads if r["kind"] == "page"), None)
    P, _ = body(page["text"], roles) if page else ([], []); halves = [r for r in reads if r["kind"] == "half" and r["table"] == t]; Q = [d for r in sorted(halves, key=lambda r: r["part"]) for d in body(r["text"], roles)[0]]
    looks: dict[tuple[int, int], list[dict]] = {}
    for r in reads:
        if r["kind"] == "cell" and r["table"] == t and r["finish"] != "error":
            looks.setdefault((r["row"], r["col"]), []).append({k: r[k] for k in ("view", "text", "candidates", "sure", "first") if k in r})
    bits: dict[str, list[Bit]] = {}; seen: set[str] = set()
    for c, k in enumerate(roles):
        if k is None or k in seen:
            continue
        seen.add(k); bits[k] = sorted((Bit(r, c, {"page_id": page_id, **dict(zip(("x0", "y0", "x1", "y1"), l[c]))}, looks.get((r, c), []), l[c][3] - l[c][1]) for r, l in enumerate(g["at"]) if r >= g["head"] and l[c]), key=lambda b: b.cy)
    # 1. the two readings of the whole page, put side by side
    rows: list[LedRow] = []; say = lambda v, x: {"view": v, "text": x, "candidates": [], "sure": 0.}
    pair = {i: j for i, j, s in _order(P, Q, _rows_alike, -.2, -.2) if s > .15}; back = {j: i for i, j in pair.items()}; j = 0

    def add(p: dict[str, str] | None, q: dict[str, str] | None) -> None:
        r = LedRow(only="" if p is not None and q is not None or not Q else "page" if p is not None else "half")
        for v, d in (("page", p), ("half", q)):
            for k, x in (d or {}).items():
                r.cells.setdefault(k, Cell()).looks.append(say(v, x))
        rows.append(r)
    for i, p in enumerate(P):
        if i in pair:
            while j < pair[i]:
                add(None, Q[j]); j += 1
            add(p, Q[j]); j += 1
        else:
            add(p, None)
    for q in Q[j:]:
        add(None, q)
    if not rows:
        return []
    # 2. figures against ink; a line the reading of the page wrote down twice is found out here
    rows, found, mid, slope, pitch = _settled(rows, bits)
    for a, b in [*zip(range(len(rows)), range(1, len(rows))), *zip(range(1, len(rows)), range(len(rows)))]:      # a quantity one line too high or too low: beside "Deductions:", while the sizes that multiply to it stand under it
        q, r = rows[a].cells, rows[b].cells
        if "quantity" in q and "quantity" not in r and not {"number", "length", "breadth", "depth", "label"} & set(q) and _fits({k: _values(c.looks) for k, c in r.items() if k in SIZES} | {"quantity": _values(q["quantity"].looks)}):
            r["quantity"] = q.pop("quantity"); r.setdefault("reference", q.pop("reference")) if "reference" in q else None
            for k in ("quantity", "reference"):
                if (a, k) in found and k in r and k not in q:
                    found[b, k] = found.pop((a, k))
    # 3. a row that is really two: its figures stand at two heights
    k = 0
    while k < len(rows):
        F = {n: found[k, n][0] for n in FIGS if (k, n) in found}; y = {n: b.cy - slope * (b.cx - .5) for n, b in F.items()}
        if len(y) > 2:
            m = sorted(y.values()); gap = max(range(1, len(m)), key=lambda i: m[i] - m[i - 1])
            if m[gap] - m[gap - 1] > .62 * pitch and m[gap] - m[gap - 1] > 2 * max([b - a for i, (a, b) in enumerate(zip(m, m[1:])) if i != gap - 1] or [0]):
                cut = (m[gap] + m[gap - 1]) / 2; low = [n for n in y if y[n] > cut]; new = LedRow({n: rows[k].cells.pop(n) for n in low}, only=rows[k].only); rows.insert(k + 1, new); found = {(i + (i > k), n): v for (i, n), v in found.items() if not (i == k and n in low)} | {(k + 1, n): (F[n], found[k, n][1]) for n in low}; mid = _heights(rows, found, slope, pitch, bits); k += 1
        k += 1
    for (i, n), (b, s) in found.items():
        c = rows[i].cells[n]; c.at = b.at; c.from_ = (b.row, b.col); c.looks += b.looks if s > -.1 else []; b.taken = True
    # 4. figures only our own boxes saw: rows the reading of the page left out, and single sizes that belong into a row
    latin = len(re.findall(r"[०-९]", page["text"] if page else "")) < .1 * len(re.findall(r"\d", page["text"] if page else ""))      # strokes that are no writing are often "read" as Devanagari digits
    free = [(k, b, b.cy - slope * (b.cx - .5)) for k in FIGS for b in bits.get(k, []) if not b.taken and not (latin and any(re.search(r"[०-९]", l["text"] + l.get("first", "")) for l in b.looks if l["view"] == "box")) and value(clean(b.text)) is not None and not WORD.search(b.text) and b.sure > .6]
    for i, r in enumerate(rows):
        have = [n for n in FIGS if (i, n) in found]
        if len(have) < 2 or "quantity" not in have:
            continue
        for k, b, y in free:
            if k in SIZES and k not in r.cells and not b.taken and mid[i] is not None and abs(y - mid[i]) < .35 * pitch:
                r.cells[k] = Cell(list(b.looks), b.at, (b.row, b.col)); b.taken = True; found[i, k] = (b, 0.)
    free = [f for f in free if not f[1].taken]; groups: list[list] = []
    for f in sorted(free, key=lambda f: f[2]):
        if groups and f[2] - np.mean([g[2] for g in groups[-1]]) < .4 * pitch and f[0] not in {g[0] for g in groups[-1]}:
            groups[-1].append(f)
        else:
            groups.append([f])
    for G in groups:
        ks = {g[0] for g in G}; y = float(np.mean([g[2] for g in G])); v = {k: value(clean(b.text)) for k, b, _ in G}; z = float(np.prod([float(v[k]) for k in SIZES if k in v])); fits = "quantity" in v and len(ks & set(SIZES)) > 1 and abs(z - float(v["quantity"])) <= .011
        said = any(m is not None and len(r.text("description")) > 45 and abs(m - y) < pitch * (.5 * max(1, round(len(r.text("description")) / 62)) + .4) for m, r in zip(mid, rows))      # letters of a sentence can look like figures
        fits = fits and bool(re.search(r"\.\d\d$", clean(next(b.text for k, b, _ in G if k == "quantity"))))
        if fits or not said and len(ks & {*SIZES, "quantity"}) >= 3 and "quantity" in ks and re.search(r"\.\d\d$", clean(next(b.text for k, b, _ in G if k == "quantity"))) and sum(bool(re.fullmatch(r"\d{1,3}\.\d\d|\d{1,2}", clean(b.text))) for _, b, _ in G) == len(G):
            if any(m is not None and abs(m - y) < .4 * pitch and ("quantity" in r.cells and "quantity" in ks) for m, r in zip(mid, rows)):
                continue
            n = next((i for i, m in enumerate(mid) if m is not None and m > y), len(rows)); rows.insert(n, LedRow({k: Cell(list(b.looks), b.at, (b.row, b.col)) for k, b, _ in G}, only="box")); mid.insert(n, y)
            found = {(i + (i >= n), k): v for (i, k), v in found.items()} | {(n, k): (b, 0.) for k, b, _ in G}
    # 5. rows of figures that no ink stands behind were made up
    keep = []; bare = [tuple(sorted((k, c.looks[0]["text"]) for k, c in r.cells.items() if c.looks)) if not any((i, k) in found for k in FIGS) else None for i, r in enumerate(rows)]      # the same row over and over, with nothing on the paper: the model went round in a circle
    twice = _read_twice(rows, found, mid, bits, slope)
    for i, r in enumerate(rows):
        if i in twice:
            continue
        F = [k for k in FIGS if k in r.cells and any(clean(l["text"]) for l in r.cells[k].looks)]; ink = [k for k in F if (i, k) in found]
        if r.only in ("page", "half") and F and not ink and not r.text("description") and "rate" not in r.cells:
            continue
        if bare[i] and F and not r.text("description") and bare.count(bare[i]) > 3:
            continue
        keep.append(i)
    rows, mid = [rows[i] for i in keep], [mid[i] for i in keep]
    for i, r in enumerate(rows):                              # "Page No. 184990 to 184991 of this MB." runs across the columns: its pieces, 990 | 0 | 184 | 991, are no sizes
        w = max((l["text"] for l in r.cells["description"].looks), key=len, default="") if "description" in r.cells else ""
        if re.search(r"\b(?:page|pg)\.?\s*no", w, re.I) and not _fits({k: _values(c.looks) for k, c in r.cells.items() if k in (*SIZES, "quantity")}):
            D = re.sub(r"\D", "", w); T = lambda k: [l["text"] for l in r.cells[k].looks if l["view"] in ("page", "half")]
            for k in [k for k in SIZES if k in r.cells and any((n := re.sub(r"\D", "", t)) and n in D for t in T(k))] + [k for k in ("reference",) if k in r.cells and any(re.search(r"\bM\W?B\b", t) for t in T(k))] + [k for k in ("quantity",) if k in r.cells and T(k) and all(re.search(r"\bM\W?B\b|\bthis\b", t) or not re.search(r"\d[.]\d", t) for t in T(k))]:
                r.cells.pop(k); found.pop((i, k), None)
    # 6. figures Patram pointed at (point.py), each beside the reading of the page that told of it
    for said, L in pointed(reads):
        v = value(clean(said)); at = L[0]["box"]; y = (at["y0"] + at["y1"]) / 2 - slope * ((at["x0"] + at["x1"]) / 2 - .5)
        C = [(i, k) for i, r in enumerate(rows) for k, c in r.cells.items() if c.at is None and k not in ("description", "label", "line") and any(v == x for l in c.looks if l["view"] in ("page", "half") for _, x in amounts(l["text"]))]
        if C:
            i, k = min(C, key=lambda q: abs(mid[q[0]] - y) if mid[q[0]] is not None else .5); c = rows[i].cells[k]; c.at = at
            c.looks += [{**{n: l[n] for n in ("view", "text", "candidates", "sure")}, **({"text": f"@ Rs {clean(l['text'])}", "candidates": [{"text": f"@ Rs {clean(a['text'])}", "p": a["p"]} for a in l["candidates"] if clean(a["text"])]} if k == "rate" and clean(l["text"]) else {})} for l in L]
    # 7. places
    for i, r in enumerate(rows):
        y = mid[i] if mid[i] is not None else 0.; B = [c.at for c in r.cells.values() if c.at]; n = max(1, round(len(r.text("description")) / 62)); r.y = (min([b["y0"] for b in B] + ([y - .5 * pitch * n] if n > 1 or not B else [])), max([b["y1"] for b in B] + ([y + .5 * pitch * n] if n > 1 or not B else []))); r.y = (max(0., r.y[0]), min(1., r.y[1]))
        for k, c in r.cells.items():
            if c.at is None:
                c.at = _where(k, r, bits, roles, g, slope, y, pitch, page_id)
    # 8. lines that run over several columns, read one by one: a rate the look at the page left out gets a row of its own
    for q in (r for r in reads if r["kind"] == "across" and r["table"] == t and r["finish"] != "error"):
        free = re.sub(r"<[^>]*>", " ", q["text"]); m = RATE_LINE.search(free); asked = [r for r in reads if r["kind"] == "rate" and r["table"] == t and r["row"] == q["row"] and r["finish"] != "error"]; V = {value(clean(r["text"].split("/")[0])) for r in asked}; seen = [Decimal(x) for x in re.findall(r"\d+\.\d{1,2}(?!\d)", free)]
        clear = bool(m) or len(V) == 1 and None not in V and min(r["sure"] for r in asked) >= .86 and not (len(seen) > 1 and V & set(seen)); y = (q["box"]["y0"] + q["box"]["y1"]) / 2
        L = ([{"view": "line", "text": m[0].strip() if m else free.strip(), "candidates": [], "sure": q["sure"]}] if m or seen else []) + [{"view": f"rate, {r['view']}", "text": r["text"], "candidates": r["candidates"], "sure": r["sure"]} for r in asked if m or r["sure"] > .7]
        if not L:
            continue
        near = min((r for r in rows if "rate" in r.cells), key=lambda r: abs((r.cells["rate"].at["y0"] + r.cells["rate"].at["y1"]) / 2 - y), default=None)
        if near is not None and abs((near.cells["rate"].at["y0"] + near.cells["rate"].at["y1"]) / 2 - y) < .7 * pitch:
            if clear:
                near.cells["rate"].looks += L; near.cells["rate"].at = q["box"]
            continue
        if not m and any({*seen, *V} & set(_values(r.cells[k].looks)) for r in rows if r.y[0] - .3 * pitch < y < r.y[1] + .3 * pitch for k in ("length", "breadth", "number", "depth") if k in r.cells and "quantity" in r.cells):
            continue                                          # sizes of a row, read as one line
        n = next((i for i, r in enumerate(rows) if (r.y[0] + r.y[1]) / 2 > y), len(rows)); rows.insert(n, LedRow({"rate" if clear else "line": Cell(L, q["box"])}, (q["box"]["y0"], q["box"]["y1"]), only="box"))      # "line": counts as a rate only where it is the agreed one
    # 9. closer looks at the lines that are no single figure (a rate runs across four columns)
    for q in reads:
        if q["kind"] == "led" and q["table"] == t and clean(q["text"]):
            m = (q["box"]["y0"] + q["box"]["y1"]) / 2; near = min((r for r in rows if q["role"] in r.cells), key=lambda r: abs((r.cells[q["role"]].at["y0"] + r.cells[q["role"]].at["y1"]) / 2 - m), default=None)
            if near is not None and abs((near.cells[q["role"]].at["y0"] + near.cells[q["role"]].at["y1"]) / 2 - m) < .6 * pitch:
                near.cells[q["role"]].looks.append({k: q[k] for k in ("view", "text", "candidates", "sure")})
    for r in rows:
        _over_the_line(r)
    _one_column_on(rows)
    return rows


COUNTED = re.compile(r"\d{1,3}\s*[xX×]\s*\d{1,3}")


def _read_twice(rows: list[LedRow], found: dict, mid: list[float | None], bits: dict[str, list[Bit]], slope: float) -> set[int]:
    """The two halves of a page overlap a little. In a list where every line says "1x1 = 1", a line of the overlap that both halves have can't be told from the next one, and it stands there twice.
    The second one has no ink of its own for its number, while the lines around it do, and there is no number left on the paper between its neighbours that it could be."""
    one = lambda r: "number" in r.cells and any(COUNTED.fullmatch(l["text"].strip()) for l in r.cells["number"].looks); L = [i for i, r in enumerate(rows) if one(r)]; own = [i for i in L if (i, "number") in found]
    if len(own) < 5 or len(own) < .5 * len(L):
        return set()
    out = set(); left = [b.cy - slope * (b.cx - .5) for b in bits.get("number", []) if not b.taken and value(clean(b.text)) is not None]
    for i in L:
        a, b = max((j for j in own if j < i), default=None), min((j for j in own if j > i), default=None)
        if rows[i].only == "half" and (i, "number") not in found and (i, "quantity") not in found and a is not None and b is not None and mid[a] is not None and mid[b] is not None and not any(mid[a] < y < mid[b] for y in left):
            out.add(i)
    return out


def _one_column_on(rows: list[LedRow]) -> None:
    """The printed line between depth and contents was not found. Then the pictures of the contents hang under "depth" and those of the last column, "nos" and ditto marks, under "quantity".
    Seen on pages that count: every line says "1x1" and a quantity, the reading of the whole page knows no depth at all, and what was seen under "depth" is that quantity."""
    said = lambda c: [l for l in c.looks if l["view"] in ("page", "half")]; seen = lambda c: [l for l in c.looks if l["view"] not in ("page", "half")]; D = [r for r in rows if "depth" in r.cells]
    L = [r for r in D if "number" in r.cells and "quantity" in r.cells and any(COUNTED.fullmatch(l["text"].strip()) for l in r.cells["number"].looks) and _values(said(r.cells["quantity"]))]
    if len(L) < 3 or any(said(r.cells["depth"]) for r in D) or sum(bool(set(_values(said(r.cells["quantity"]))) & set(_values(r.cells["depth"].looks))) for r in L) < .8 * len(L) or sum("reference" in r.cells for r in L) < .5 * len(L):
        return
    a, b = min(r.cells["depth"].at["x0"] for r in L), max(r.cells["depth"].at["x1"] for r in L)
    for r in rows:
        d, q = r.cells.pop("depth", None), r.cells.get("quantity")
        if d is not None:
            r.cells["quantity"] = Cell((said(q) if q else []) + seen(d), d.at, d.from_)
        elif q is not None and seen(q):
            q.looks = said(q); q.at = q.at and {**q.at, "x0": a, "x1": b}
            if not q.looks: r.cells.pop("quantity")


def _over_the_line(r: LedRow) -> None:
    """49|.50: the clerk wrote across the ruled line, and our cutting gave "49" to the contents and "50" to the column behind it. The two looks at the wider picture have the figure whole."""
    q, b = r.cells.get("quantity"), r.cells.get("reference")
    if q is None or b is None:
        return
    wide = [l | {"text": m[1]} for c in (q, b) for l in c.looks if l["view"] in ("page", "half") and (m := re.fullmatch(r"\W*(\d{1,6}[.]\d{1,3})\W*", l["text"]))]; T = {l["text"] for l in wide}
    if len(wide) < 2 or len(T) != 1:
        return
    t = T.pop(); front, tail = t.split("."); digits = lambda x: re.sub(r"\D", "", x); near = lambda c: [l["text"] for l in c.looks if l["view"] not in ("page", "half") and digits(l["text"])]
    if all(digits(x) in (front, digits(t)) for x in near(q)) and near(b) and any(digits(t).endswith(digits(x)) for x in near(b)):
        whole = [l for c in (q, b) for l in c.looks if l["view"] not in ("page", "half") and l["text"].strip() == t]
        if near(q) and not whole and any(digits(x) == front for x in near(q)):
            whole = [{"view": "box", "text": t, "candidates": [], "sure": 0.}]      # its two halves, read apart, say the same
        at = [c.at for c in (q, b) if c.at]; q.looks = wide + whole; q.at = {**at[0], "x0": min(a["x0"] for a in at), "x1": max(a["x1"] for a in at)} if at else None; del r.cells["reference"]


def _settled(rows: list[LedRow], bits: dict[str, list[Bit]]) -> tuple[list[LedRow], dict, list[float | None], float, float]:
    """Joins rows and ink. Where the writing climbs, the reading of the whole page now and then writes one line twice. The second one takes a figure from the row below, and everything under it slips by one.
    Such a row stands next to one with the same number and length and has no ink of its own for them. It goes, but only if more rows then multiply out from what was read at the ink itself."""
    best = _join(copy.deepcopy(rows), bits); text = lambda r, k: value(clean(r.text(k))) if k in r.cells else None
    for _ in range(3):
        n = len(rows); score = _by_themselves(best[0], best[1]); more = None
        twins = [(i, j) for i in range(n) for j in (i - 1, i + 1) if 0 <= j < n and text(rows[i], "length") is not None and all(text(rows[i], k) == text(rows[j], k) for k in ("number", "length")) and len(rows[i].text("description")) <= len(rows[j].text("description"))]
        same = {}                                             # out of ten rows alike it does not matter which one goes
        for i, j in twins:
            same.setdefault(tuple(tuple((k, c.looks[0]["text"] if c.looks else "") for k, c in r.cells.items()) for r in rows[:i] + rows[i + 1:]), (i, j))
        twins = list(same.values())
        if not twins or score >= sum(text(r, "length") is not None and text(r, "quantity") is not None for r in rows):
            break                                             # every row multiplies out already
        for i, _ in twins:
            R = rows[:i] + rows[i + 1:]; now = _join(copy.deepcopy(R), bits); z = _by_themselves(now[0], now[1])
            if z > score:
                score, more = z, (R, now)
        if more is None:
            break
        rows, best = more
    return _join(rows, bits)                                  # once more, because the marks on the pieces of ink must be those of the arrangement that stays


def _by_themselves(rows: list[LedRow], found: dict) -> int:
    """How many the measurements multiply out from the looks at the ink alone."""
    return sum(_fits({k: _values(found[i, k][0].looks) for k in (*SIZES, "quantity") if (i, k) in found}) for i in range(len(rows)))


def _join(rows: list[LedRow], bits: dict[str, list[Bit]]) -> tuple[list[LedRow], dict, list[float | None], float, float]:
    """Figures of a column against the ink of that column, in order; then once more with what is known about the height of every row."""
    for L in bits.values():
        for b in L:
            b.taken = False
    hs = [b.h for k in FIGS for b in bits.get(k, [])]; pitch = _pitch(bits, float(np.median(hs)) if hs else .03); slope = 0.; mid: list[float | None] = [None] * len(rows); found: dict[tuple[int, str], tuple[Bit, float]] = {}
    for turn in range(3):
        found = {}
        for k in FIGS:
            A = [i for i, r in enumerate(rows) if k in r.cells and any(clean(l["text"]) for l in r.cells[k].looks)]; B = bits.get(k, [])

            def score(i: int, b: Bit) -> float:
                s = max(alike(l["text"], b.text) for l in rows[i].cells[k].looks) if b.text else .05
                if mid[i] is not None:
                    off = abs(b.cy - slope * (b.cx - .5) - mid[i]) / pitch; s = s - 1.3 * max(0., off - .45) if turn else s
                return s
            for a, n, s in _order(A, B, score, -.3, -.04):
                if s > -.1:
                    found[A[a], k] = (B[n], s)
        slope = _slope(found, len(rows)) if turn < 2 else slope; mid = _heights(rows, found, slope, pitch, bits)
    # writing that climbs across the page: the reading of the whole page then mixes up neighbouring rows, and the sums show how far each column is off
    if _by_ink(rows, bits, found, pitch):
        mid = _heights(rows, found, slope, pitch, bits)
    return rows, found, mid, slope, pitch


def _values(looks: list[dict]) -> tuple[Decimal, ...]:
    """Every figure that one of the looks at a box saw there."""
    return tuple(dict.fromkeys(v for l in looks if l["text"] and l["text"] != "EMPTY" and (v := value(clean(l["text"]))) is not None and v > 0))


def _fits(F: dict[str, tuple[Decimal, ...]]) -> bool:
    """Is there a reading of the row that multiplies out?"""
    S = tuple(F[k] for k in SIZES if F.get(k)); return len(S) > 1 and bool(F.get("quantity")) and _multiplies(S, F["quantity"])


@lru_cache(1 << 16)
def _multiplies(S: tuple[tuple[Decimal, ...], ...], Q: tuple[Decimal, ...]) -> bool:
    out = {Decimal(1)}
    for v in S:
        out = {a * b for a in out for b in v}
    return any(abs(a - q) <= Decimal("0.011") for a in out for q in Q)


def ink_rows(bits: dict[str, list[Bit]], pitch: float, said: dict[int, tuple[Decimal, ...]] | None = None) -> list[dict[str, Bit]]:
    """Rows of figures from our own cutting alone. A clerk's line may climb by a whole row on its way to the right, and not evenly.
    First every quantity looks for sizes nearby that multiply to it; the ones that do tell how far each column is off, all down the page. Then all rows are placed together: figures keep their order in every column, stand near where they should, and as many rows as possible multiply out."""
    V = {id(b): tuple(dict.fromkeys((*_values(b.looks), *(said or {}).get(id(b), ())))) for k in (*SIZES, "quantity") for b in bits.get(k, [])}; Q = [b for b in bits.get("quantity", []) if V[id(b)]]; C = {k: L for k in SIZES if (L := [b for b in bits.get(k, []) if V[id(b)]])}
    if len(Q) < 3 or len(C) < 2:
        return []
    good = lambda q, F: _fits({"quantity": V[id(q)], **{k: V[id(b)] for k, b in F.items()}}); fits: list[tuple[Bit, dict[str, Bit]]] = []
    for q in Q:
        near = [[(k, b) for b in L if abs(b.cy - q.cy) < 1.5 * pitch] + [(k, None)] for k, L in C.items()]
        for combo in product(*near):
            F = {k: b for k, b in combo if b is not None}
            if len(F) > 1 and good(q, F):
                fits.append((q, F))
    if len({id(q) for q, _ in fits}) < 3:
        return []
    line: dict[str, tuple[float, float]] = {k: (0., float(np.median(o))) for k in C if (o := [F[k].cy - q.cy for q, F in fits if k in F])}
    for turn in range(5):
        best: dict[int, tuple[float, Bit, dict[str, Bit]]] = {}
        for q, F in fits:
            e = sum(min(1., abs(b.cy - q.cy - line[k][0] * q.cy - line[k][1]) / pitch) for k, b in F.items()) / len(F) - .05 * len(F)
            if id(q) not in best or e < best[id(q)][0]:
                best[id(q)] = (e, q, F)
        for k in line:
            P = [(q.cy, F[k].cy - q.cy) for e, q, F in best.values() if k in F and e < .5]
            if len(P) >= 4 and max(p[0] for p in P) - min(p[0] for p in P) > 4 * pitch:
                a, b = np.polyfit([p[0] for p in P], [p[1] for p in P], 1); line[k] = (float(np.clip(a, -.08, .08)), float(np.median([o - np.clip(a, -.08, .08) * y for y, o in P])))
            elif P:
                line[k] = (0., float(np.median([p[1] for p in P])))
    ks = list(line); S = np.full((1, len(ks)), -1); X = np.zeros(1); way: list[tuple] = [()]      # S: the last figure used in every column, X: how good, way: how it came to that
    for q in Q:
        near = []
        for k in ks:
            want = q.cy * (1 + line[k][0]) + line[k][1]; near.append([(i, .6 - 1.1 * abs(b.cy - want) / pitch) for i, b in enumerate(C[k]) if abs(b.cy - want) < .95 * pitch] + [(None, 0.)])
        O, Y = [], []
        for combo in product(*near):
            F = {k: C[k][i] for k, (i, _) in zip(ks, combo) if i is not None}; O.append(tuple(i for i, _ in combo)); Y.append(sum(x for _, x in combo) + (1.6 if len(F) > 1 and good(q, F) else 0.))
        N = np.array([[-9 if i is None else i for i in o] for o in O]); A = S[:, None, :]; T = np.where(N[None] == -9, A, N[None]); ok = ((N[None] == -9) | (N[None] > A)).all(-1)
        Z = X[:, None] + np.array(Y)[None] - .4 * np.where((T > A) & (A >= 0), T - A - 1, 0).sum(-1); si, oi = np.nonzero(ok); z = Z[si, oi]; T = T[si, oi]      # .4 for every figure passed over
        _, first, kind = np.unique(T, axis=0, return_index=True, return_inverse=True); kind = kind.reshape(-1); by = np.lexsort((np.arange(len(z)), -z, kind)); top = by[np.unique(kind[by], return_index=True)[1]]
        keep = np.lexsort((first, -z[top]))[:160]; top = top[keep]; S = T[top]; X = z[top]; way = [(*way[si[n]], O[oi[n]]) for n in top]
    return [{"quantity": q, **{k: C[k][i] for k, i in zip(ks, ix) if i is not None}} for q, ix in zip(Q, way[int(np.argmax(X))])]


def _by_ink(rows: list[LedRow], bits: dict[str, list[Bit]], found: dict, pitch: float) -> bool:
    now = sum(_fits({k: _values(c.looks + (found[i, k][0].looks if (i, k) in found else [])) for k, c in r.cells.items() if k in (*SIZES, "quantity")}) for i, r in enumerate(rows)); said: dict[int, tuple[Decimal, ...]] = {}
    for k in (*SIZES, "quantity"):                            # what the reading of the page says for the same place: both have the figures of a column in the same order
        A = [L for r in rows if k in r.cells and (L := [l for l in r.cells[k].looks if l["view"] in ("page", "half") and value(clean(l["text"])) is not None])]; B = [b for b in bits.get(k, []) if b.text]
        for a, b, _ in _order(A, B, lambda L, b: max(alike(l["text"], x["text"]) for l in L for x in b.looks if x["text"]), -.3, -.12):
            said[id(B[b])] = _values(A[a])
    I = ink_rows(bits, pitch, said); good = [F for F in I if _fits({k: (*_values(b.looks), *said.get(id(b), ())) for k, b in F.items()})]
    if len(good) <= now:
        return False
    y = [F["quantity"].cy for F in good]; I = [F for F in I if len(F) > 1 or all(abs(F["quantity"].cy - v) > .55 * pitch for v in y)]      # what is left of a tick beside a figure
    R = [i for i, r in enumerate(rows) if sum(k in r.cells and value(clean(r.text(k))) is not None for k in ("number", "length", "quantity")) and "rate" not in r.cells]; I = [F for F in I if len(F) > 1 or F["quantity"].sure > .5]

    def score(i: int, F: dict[str, Bit]) -> float:            # words, number and length stand close together, so the page's own reading has those right
        r = rows[i]; s = 0.
        for k, w in (("number", .8), ("length", 1.4)):
            if k in r.cells or k in F:
                s += w * max((alike(l["text"], F[k].text) for l in r.cells[k].looks), default=0.) if k in r.cells and k in F else -.5 * w
        return s + .35 * max((alike(l["text"], F["quantity"].text) for l in r.cells["quantity"].looks), default=0.) if "quantity" in r.cells else s
    page = {k: [[value(clean(l["text"])) for l in r.cells[k].looks if l["view"] in ("page", "half")] if k in r.cells else [] for r in rows] for k in (*SIZES, "quantity")}
    for i in R:
        for k in (*SIZES, "quantity"):
            if (b := found.pop((i, k), None)):
                b[0].taken = False
    pairs = [(R[a], b) for a, b, s in _order(R, I, score, -.35, -.3) if s > .2]; done = {b for _, b in pairs}
    for i, j in pairs:
        r, F = rows[i], I[j]
        for k in (*SIZES, "quantity"):
            r.cells.pop(k, None)
            if k in F:
                b = F[k]; near = [v for n in (i, i - 1, i + 1) if 0 <= n < len(rows) for v in page[k][n] if v in _values(b.looks)] or list(said.get(id(b), ())); L = [{"view": "page", "text": str(near[0]), "candidates": [], "sure": 0.}] if near else []; r.cells[k] = Cell(L, b.at, (b.row, b.col)); b.taken = True; found[i, k] = (b, 1.2)      # its own looks are added at the end, once
    for i in R:                                               # a figure the page put into a row where no ink stands for it: it belongs to a neighbour that has it now
        if i not in {a for a, _ in pairs} and ({"number", "length"} & set(rows[i].cells) or any(re.search(r"\bnil\b", l["text"], re.I) for c in rows[i].cells.values() for l in c.looks)):
            for k in ("depth", "quantity", "breadth"):
                if k in rows[i].cells and rows[i].cells[k].at is None or k in rows[i].cells and (i, k) not in found:
                    rows[i].cells.pop(k)
    left = [F if F in good else {"quantity": F["quantity"]} for j, F in enumerate(I) if j not in done and (len(F) > 1 and F in good or re.fullmatch(r"\d{1,5}\.\d\d", clean(F["quantity"].text) or "") and F["quantity"].sure > .6)]      # rows the page left out, and sums
    for F in left:
        same = next((i for i, r in enumerate(rows) if len(F) == 1 and "quantity" in r.cells and (i, "quantity") not in found and set(_values(r.cells["quantity"].looks)) & set(_values(F["quantity"].looks))), None)
        if same is not None:                                  # the page has this sum too, in a row whose place was not known
            b = F["quantity"]; rows[same].cells["quantity"].at = b.at; found[same, "quantity"] = (b, 1.); b.taken = True; continue
        rate = next((r.cells["rate"] for r in rows if len(F) == 1 and "rate" in r.cells and r.cells["rate"].at is None and set(_values(r.cells["rate"].looks)) & set(_values(F["quantity"].looks))), None)
        if rate is not None:                                  # "@ Rs. 1600=00" stands under Contents as well
            b = F["quantity"]; rate.at = b.at; rate.looks += [{**l, "text": f"@ Rs {l['text']}"} for l in b.looks if clean(l["text"])]; b.taken = True; continue
        y = F["quantity"].cy; n = next((i for i in range(len(rows)) if (i, "quantity") in found and found[i, "quantity"][0].cy > y), len(rows)); rows.insert(n, LedRow({k: Cell([], b.at, (b.row, b.col)) for k, b in F.items()}, only="box")); moved = {(i + (i >= n), k): v for (i, k), v in found.items()}; found.clear(); found.update(moved); found.update({(n, k): (b, 1.) for k, b in F.items()})
        for b in F.values():
            b.taken = True
    return True


def _pitch(bits: dict[str, list[Bit]], z: float) -> float:
    d = []
    for k in ("quantity", "length", "number"):
        y = [b.cy for b in bits.get(k, [])]; d += [b - a for a, b in zip(y, y[1:]) if .8 * z < b - a < 4 * z]
    return float(np.median(d)) if len(d) > 3 else 1.6 * z


def _slope(found: dict, n: int) -> float:
    S = []
    for i in range(n):
        B = sorted((b for (j, _), (b, s) in found.items() if j == i and s > .7), key=lambda b: b.cx); S += [(b.cy - a.cy) / (b.cx - a.cx) for a, b in zip(B, B[1:]) if b.cx - a.cx > .03]
    return float(np.clip(np.median(S), -.12, .12)) if len(S) > 3 else 0.


def _heights(rows: list[LedRow], found: dict, slope: float, pitch: float, bits: dict[str, list[Bit]]) -> list[float | None]:
    """Height of every row on the page: from its own figures where they were found, in between by the length of the text."""
    own: list[float | None] = []
    for i in range(len(rows)):
        Y = sorted((b.cy - slope * (b.cx - .5), s) for (j, _), (b, s) in found.items() if j == i and s > .3); own.append(float(np.median([y for y, _ in Y])) if Y else None)
    I = [i for i, y in enumerate(own) if y is not None]                                                                                       # heights must grow down the page: the longest growing run stays
    if I:
        best = {}
        for a in I:
            p = max((best[b] for b in I if b < a and own[b] < own[a] + .1 * pitch), key=len, default=[]); best[a] = p + [a]
        good = set(max(best.values(), key=len)); own = [y if i in good else None for i, y in enumerate(own)]
    I = [i for i, y in enumerate(own) if y is not None]; size = [max(1., len(r.text("description")) / 62) for r in rows]; out = list(own)
    if not I:
        return out
    pos = np.cumsum(size) - np.array(size) / 2
    for i in range(len(rows)):
        if out[i] is None:
            a = max((j for j in I if j < i), default=None); b = min((j for j in I if j > i), default=None)
            if a is not None and b is not None:
                out[i] = own[a] + (own[b] - own[a]) * float((pos[i] - pos[a]) / (pos[b] - pos[a]))
            elif a is not None:
                out[i] = own[a] + pitch * float(pos[i] - pos[a])
            else:
                out[i] = own[b] - pitch * float(pos[b] - pos[i])
    return out


def _where(k: str, r: LedRow, bits: dict[str, list[Bit]], roles: list[str | None], g: dict, slope: float, y: float, pitch: float, page_id: str) -> dict:
    """The place of something that is no single figure: words, a label, a rate that runs across columns."""
    cols = {n: i for i, n in reversed(list(enumerate(roles))) if n}; x = g["x"]
    if k == "rate":
        a, b = x[cols.get("number", 2)], x[min(len(x) - 1, cols.get("quantity", len(x) - 2))]
    elif k == "label":
        a, b = x[cols.get("breadth", cols.get("length", 2))], x[min(len(x) - 1, cols.get("quantity", len(x) - 2))]
    elif k in cols:
        a, b = x[cols[k]], x[cols[k] + 1]
    else:
        a, b = x[0], x[-1]
    c = y + slope * ((a + b) / 2 - .5); near = [q.at for q in bits.get(k, []) if abs(q.cy - c) < .5 * pitch] if k in cols else []; n = max(1, round(len(r.text(k)) / 62)) if k == "description" else 1
    if near:
        return {"page_id": page_id, "x0": min(q["x0"] for q in near), "y0": min(q["y0"] for q in near), "x1": max(q["x1"] for q in near), "y1": max(q["y1"] for q in near)}
    return {"page_id": page_id, "x0": a, "y0": max(0., c - .5 * n * pitch), "x1": b, "y1": min(1., c + .5 * n * pitch)}


CARRY = re.compile(r"\b(brought|carried)\W*(forward|over)|\bb\W?/\W?f\b|\bc\W?/\W?f\b|\btotal\W+item\W*\d|मागील पान|पुढील पान|पिछले पृष्ठ|अगले पृष्ठ|पुढे नेले", re.I)


def written_across(T: list[list[LedRow]]) -> bool:
    """Is this book written like a letter, with sentences, rates and limits across the columns? Or is it a plain list, of which a photocopy lost the lines between the rows? `T`: the rows of every such page of the book."""
    R = [r for l in T for r in l]; across = sum("rate" in r.cells or len(r.text("description")) > 70 or bool(re.search(r"l[a-z]*td|limited|not operated", r.text("label") + " " + r.text("description"), re.I)) for r in R); plain_ = sum(bool(CARRY.search(r.text("description") + " " + r.text("label"))) for r in R)
    return across >= plain_


def from_list(l, page_id: str) -> "object":
    """A page of such a book on which our own cutting found no form (too faint, too slanted): the table as the reading of the whole page gives it, with the closer looks at its figures. Which column a figure stands in is then less sure, so only sums that come out can say what it is."""
    from .sheet import TableSheet
    n = max(map(len, l.rows), default=0); R = [l.roles[c] if c < len(l.roles) and l.roles[c] in (*FIGS, "description", "item_no", "date") else None for c in range(n)]; out: list[LedRow] = []; N = max(1, len(l.rows)); ys = [b for b in l.at.values()]; y0, y1 = (min(b["y0"] for b in ys), max(b["y1"] for b in ys)) if ys else (.1, .95)
    for i, row in enumerate(l.rows):
        r = LedRow(only="page"); words = []
        for c, t in enumerate(row):
            t = re.sub(r"<[^>]*>", " ", t).strip()
            if not t:
                continue
            k = R[c]; own = l.looks.get((i, c), [])
            if RATE.search(t) and clean(t) and re.search(r"\d", t) and not WORD.search(re.sub(r"\b(rs|per|cum|sqm|rmt|mtr|nos?|each|at|the|rate|of)\b", "", t, flags=re.I)):
                k = "rate" if "rate" not in r.cells else None
            elif k in FIGS and WORD.search(re.sub(r"\b(cum|sqm|mtr|rmt|tonn?e|nos?|kgs?|qty|ltd)\b", "", t, flags=re.I)) or k is None and not re.search(r"\d", t) or k is None and WORD.search(t):
                k = "description"
            if k == "description":
                words.append(t); continue
            if k is None or k in r.cells:
                k = next((x for x in ("quantity", "reference", "depth", "breadth", "length", "number") if x not in r.cells and x not in R[c + 1:]), None)
            if k:
                r.cells[k] = Cell([{"view": "page", "text": t, "candidates": [], "sure": 0.}, *own], l.at.get((i, c)))
        if words:
            r.cells["description"] = Cell([{"view": "page", "text": " ".join(words), "candidates": [], "sure": 0.}], None)
        at = [c.at for c in r.cells.values() if c.at]; r.y = (min(b["y0"] for b in at), max(b["y1"] for b in at)) if at else (y0 + (y1 - y0) * i / N, y0 + (y1 - y0) * (i + 1) / N)
        for c in r.cells.values():
            c.at = c.at or {"page_id": page_id, "x0": .05, "y0": r.y[0], "x1": .95, "y1": max(r.y[1], r.y[0] + .01)}
        if r.cells and sum(bool(re.fullmatch(r"\W*\d\W*", t)) for t in row) < 5:      # 1 | 2 | 3 | ...: the printed numbers of the columns
            out.append(r)
    return TableSheet([.05, .95], [r.y for r in out], 0, [""], [None], [], out)


def as_list(s) -> None:
    """The rows of such a page as boxes of a plain list."""
    from .sheet import Box
    head = min(s.head, len(s.rows)); rows, boxes = list(s.rows[:head]), list(s.boxes[:head])
    for r in s.led:
        words = [l for k in ("label", "rate", "line") if k in r.cells for l in r.cells[k].looks]; line = []
        for c, k in enumerate(s.roles):
            cell = r.cells.get(k) if k else None; looks = list(cell.looks) if cell else []
            if k == "description" and words:
                looks = looks + words if not looks else [l | {"text": f"{l['text']} {words[0]['text']}"} for l in looks]
            line.append(Box(len(rows), c, cell.at if cell else None, bool(looks), looks))
        rows.append(r.y); boxes.append(line)
    s.rows, s.boxes, s.head, s.led, s.roles = rows, boxes, head, None, list(s.roles)
