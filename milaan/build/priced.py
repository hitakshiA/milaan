"""Priced lists that run over many pages: rate lists, work bills, their continuation sheets.

One page alone often does not say what its columns mean: only the first sheet has headings, a sheet of words is followed by a sheet of figures, a sentence starts on one page and its figures stand on the next. The paper as a whole does say it. So here:
  1. every table of the paper is taken twice, as our own cutting has it and as Patram wrote the whole page out
  2. all tables of the same width are given their columns TOGETHER: every order of columns a bill can have is tried, and the one wins that agrees best with the headings, with quantity x rate = amount on all rows, with up to date = before + now, and with the rates written in words
  3. of the two versions of a page the one stays in which more the measurements multiply out
  4. a sheet of words is joined to the sheet of figures behind it, row by row, in order
  5. an item that starts at the foot of one page and ends on the next becomes one row
No figure is changed or made up here. This only says which figure is which."""
from __future__ import annotations
import itertools, re
from collections import defaultdict
from dataclasses import dataclass, field
from functools import lru_cache
from ..links import _UNIT, norm_unit
from ..reader.printed import List_, figure, serial, sheet
from ..reader.roles import plain, row_kind
from ..reader.sheet import Box, TableSheet, _order, like
from ..solve.figures import DEVANAGARI, clean, value
from ..types import PaperKind as K
from .sort import kind_of
from .spoken import in_words
from .view import View, tidy

FULL = ("qty_agreement", "agreed_rate", "agreed_amount", "qty_last_bill", "previous_rate", "previous_amount", "qty_this_bill", "rate", "amount", "qty_upto_date", "upto_rate", "upto_amount")
TEMPLATES = (("quantity", "rate", "amount", "qty_upto_date", "upto_amount"), FULL, FULL[:3] + FULL[9:] + FULL[3:9], FULL[:3] + FULL[6:9] + FULL[3:6] + FULL[9:])
MEANS = {"quantity": (None, "qty"), "rate": (None, "rate"), "amount": ("this", "amount"), "qty_agreement": ("agreed", "qty"), "agreed_rate": ("agreed", "rate"), "agreed_amount": ("agreed", "amount"), "qty_last_bill": ("last", "qty"), "previous_rate": ("last", "rate"), "previous_amount": ("last", "amount"), "qty_this_bill": ("this", "qty"), "qty_upto_date": ("upto", "qty"), "upto_rate": ("upto", "rate"), "upto_amount": ("upto", "amount")}
GROUPS = (("qty_this_bill", ("rate", "agreed_rate"), "amount"), ("quantity", ("rate",), "amount"), ("qty_agreement", ("agreed_rate", "rate"), "agreed_amount"), ("qty_last_bill", ("previous_rate", "rate"), "previous_amount"), ("qty_upto_date", ("upto_rate", "rate"), "upto_amount"))
UNITS = set(_UNIT.values())
NOT_THIS = {"length", "breadth", "depth", "invoice_no", "lr_no", "vehicle_no", "strength", "load", "pipe_no", "weight"}
NUMBERED = re.compile(r"^\W*(?:item\s*(?:no\.?)?\s*)?((?:e[xi]?t?r?a?\W{0,2})?\d{1,3}(?:\.\d{1,2})?\s?[a-z]?)\W*$", re.I)


@dataclass
class Tab:
    """One table of one page, in one of its two versions."""
    v: View
    heads: list[str]
    rows: list[list[str]]
    page: List_ | None = None                                 # as Patram wrote it out
    own: TableSheet | None = None                             # as our own cutting has it
    roles: list[str | None] = field(default_factory=list)
    good: int = 0                                             # rows that multiply out
    bad: int = 0

    @property
    def n(self) -> int:
        return len(self.heads)

    def col(self, role: str) -> int | None:
        return self.roles.index(role) if role in self.roles else None

    def get(self, r: int, role: str) -> str:
        c = self.col(role); return tidy(self.rows[r][c]) if c is not None else ""


@lru_cache(4000)
def says(h: str) -> tuple[str | None, str | None]:
    """A heading with the band above it -> which bill it speaks of, and whether it is a quantity, a rate or an amount."""
    p = plain(h)
    if not p or re.search(r"in words|अक्षरी|शब्दों", p):
        return None, None
    when = "upto" if re.search(r"up ?to ?date|cumulative|\btotal (?:qty|quantity|measure|up)|आजपर्यंत|अब तक", p) else "last" if re.search(r"previous|last bill|मागील|पिछल", p) else "this" if re.search(r"present|this bill|since|या देयक|इस बिल", p) else "agreed" if re.search(r"sch\w*\W{0,3}b\b|as per|agreement|tender(?!.{0,8}rate)|estimat|work ?order", p) else None
    what = "amount" if re.search(r"amount|\bamt\b|\bcost\b|\bvalue\b|रक्कम|राशि", p) else "rate" if re.search(r"\brates?\b|दर\b|भाव", p) else "qty" if re.search(r"\bqty|\bqnty|quantity|परिमाण|मात्रा", p) else None
    return when, what


def number(t: str):
    f = figure(t); return value(f) if f else None


def fits(q, r, a) -> bool:
    """quantity x rate = amount, to the rupee. Typed bills often keep more places of the quantity than they print: 353.1356 shows as 353.14, so half a last place of the quantity is allowed for as well."""
    q, r, a = float(q), float(r), float(a); return abs(q * r - a) <= 1.01 + .0051 * r


def _kinds(T: list[Tab]) -> tuple[list[int], dict[int, str]]:
    """Columns with figures, and what the columns with words are."""
    n = T[0].n; C = [[tidy(r[c]) for t in T for r in t.rows if tidy(r[c]) not in ("", "-", "--")] for c in range(n)]; H = [next((t.heads[c] for t in T if t.heads[c].strip()), "") for c in range(n)]; words: dict[int, str] = {}; figs = []
    for c in range(n):
        L = C[c]; h = plain(H[c])
        if not L:
            continue
        F = [figure(x) for x in L]; N = [int(m[1]) for x in L if (m := re.fullmatch(r"\W*(\d{1,3})\W*", x))]; up = sum(a < b for a, b in zip(N, N[1:]))
        if "item_no" not in words.values() and c < 3 and (re.search(r"^(s[lr]|item|sch\w* item)\b\W*(no|number)?|^no\b|^अ", h) and not says(H[c])[1] or len(N) > .5 * len(L) and len(N) > 1 and up >= .8 * (len(N) - 1) and not any("." in x.strip(" .") for x in L) and not says(H[c])[1]):
            words[c] = "item_no"; continue
        G = [f for x, f in zip(L, F) if f or not row_kind(x)]     # "Total" under the rates does not make it a column of words
        if G and sum(bool(f) for f in G) >= .5 * len(G):
            figs.append(c); continue
        said = sum(in_words(x) is not None or bool(re.search(r"\b(rupees?|paisa?s?e?|only)\b", x, re.I)) for x in L)
        if re.search(r"in words", h) or said > .5 * len(L):
            words.setdefault(c, "rate_words")
        elif sum(norm_unit(x) in UNITS for x in L) > .5 * len(L) or re.search(r"^units?\b|^per\b|एकक|इकाई", h) and sum(map(len, L)) < 12 * len(L):
            words[c] = "unit"
        elif re.search(r"remark|शेरा|टिप्पणी", h):
            words[c] = "remark"
    free = [c for c in range(n) if C[c] and c not in figs and c not in words]
    if free:
        words[max(free, key=lambda c: (bool(re.search(r"description|particular|item|name of|तपशील|विवरण", plain(H[c]))) * 20 + sum(map(len, C[c])) / len(C[c])))] = "description"
    out: dict[int, str] = {}
    for c, k in words.items():
        if k not in out.values() or k == "rate_words":
            out[c] = k
    return figs, out


def columns(T: list[Tab], hint: dict[int, str] | None = None) -> tuple[float, list[str | None]]:
    """The meaning of the columns, the same for all these tables. Every order a bill can have is tried."""
    n = T[0].n; figs, words = _kinds(T); base: list[str | None] = [words.get(c) for c in range(n)]
    if not figs or len(figs) > 12:
        return 0., base
    R = [r for t in T for r in t.rows]; V = [[number(c) for c in r] for r in R]; S = [next((x for c, k in words.items() if k == "rate_words" and (x := in_words(r[c])) is not None), None) for r in R]; H = {c: [s for t in T if (s := says(t.heads[c]))[1]] for c in figs}

    @lru_cache(None)
    def product(a: int, b: int, c: int) -> float:
        s = 0.
        for v in V:
            if v[a] and v[b] and v[c]:
                s += 2. if fits(v[a], v[b], v[c]) else -2.
        return s

    @lru_cache(None)
    def equal(parts: tuple[int, ...], c: int) -> float:
        s = 0.
        for v in V:
            if v[c] and any(v[p] is not None for p in parts):
                s += 2. if abs(float(sum(v[p] or 0 for p in parts)) - float(v[c])) <= .011 else -1.
        return s

    @lru_cache(None)
    def alone(c: int, role: str) -> float:
        when, what = MEANS[role]; s = 0.
        if H[c]:
            for w, k in H[c]:
                s += (2. if k == what else -3.) + (1.5 if w and w == when else -1.5 if w and when and w != when else -.6 if w and not when and what != "rate" else 0.)
            s /= len(H[c]) ** .5
        if role == "rate":
            s += sum((2. if v[c] == x else -.5) for v, x in zip(V, S) if x is not None and v[c] is not None)
        if hint and hint.get(c) == role:
            s += 2.
        return s
    best = (-1e9, base); m = len(figs)
    for ti, order in enumerate(TEMPLATES):
        for gone in range(0, min(3, m)):
            for keep in itertools.combinations(figs, m - gone):
                if len(keep) > len(order):
                    continue
                for pick in itertools.combinations(order, len(keep)):
                    at = dict(zip(pick, keep)); s = -2.5 * gone - .1 * ti
                    if "rate" not in at or not {"quantity", "qty_this_bill", "amount", "qty_upto_date"} & at.keys():
                        continue
                    for q, rates, a in GROUPS:
                        if q in at and a in at and (r := next((x for x in rates if x in at), None)):
                            s += product(at[q], at[r], at[a])
                        elif (q in at) != (a in at) and q not in ("quantity", "qty_agreement"):
                            s -= .7
                        elif q == "qty_agreement" and a in at and q not in at:
                            s -= .7
                    this = at.get("qty_this_bill", at.get("quantity"))
                    for up, last, now in (("qty_upto_date", "qty_last_bill", this), ("upto_amount", "previous_amount", at.get("amount"))):
                        if up in at and now is not None:
                            s += equal(tuple(x for x in (at.get(last), now) if x is not None), at[up])
                    for x in ("agreed_rate", "previous_rate", "upto_rate"):
                        if x in at:
                            s += .5 * equal((at["rate"],), at[x]) - .3
                    s += sum(alone(c, k) for k, c in at.items())
                    if s > best[0]:
                        out = list(base)
                        for k, c in at.items():
                            out[c] = k
                        best = (s, out)
    return best[0], _only(best[1])


def _only(R: list[str | None]) -> list[str | None]:
    """A list with a single quantity is about that quantity, whatever the band above it says; "of this bill" only has a meaning beside another one."""
    for one, L in (("quantity", ("qty_agreement", "qty_this_bill")), ("amount", ("agreed_amount",))):
        have = [k for k in R if k and MEANS.get(k, (0, 0))[1] == MEANS[one][1]]
        if len(have) == 1 and have[0] in L:
            R = [one if k == have[0] else k for k in R]
    return R


def _score(t: Tab) -> None:
    """How many rows of this table multiply out with the columns it was given."""
    at = {k: c for c, k in enumerate(t.roles) if k}; t.good = t.bad = 0
    for r in t.rows:
        for q, rates, a in GROUPS:
            rc = next((at[x] for x in rates if x in at), None)
            if q in at and a in at and rc is not None:
                x, y, z = number(r[at[q]]), number(r[rc]), number(r[at[a]])
                if x and y and z:
                    ok = fits(x, y, z); t.good += ok; t.bad += not ok
        if "rate" in at and "rate_words" in at and (w := in_words(r[at["rate_words"]])) is not None and (y := number(r[at["rate"]])) is not None:
            t.good += w == y; t.bad += w != y


def _give(T: list[Tab]) -> None:
    """Columns for all tables of one paper and one version. Those of the same width share them; a table that does not go along gets its own."""
    by: dict[int, list[Tab]] = defaultdict(list)
    for t in T:
        by[t.n].append(t)
    for W in by.values():
        _, R = columns(W)
        for t in W:
            t.roles = list(R); _score(t)
        for t in W:
            if len(W) > 1 and (t.bad > t.good or any(says(h)[1] for h in t.heads) and not t.good):
                was = (t.roles, t.good, t.bad); t.roles = columns([t], {c: k for c, k in enumerate(R) if k})[1]; _score(t)
                if t.good - t.bad <= was[1] - was[2]:
                    t.roles, t.good, t.bad = was
    for i, t in enumerate(T):                                 # the last sheet often has a column less: cut off at the edge, or left out because it is empty
        near = [o for o in T[max(0, i - 3):i][::-1] + T[i + 1:i + 2] if 0 < abs(o.n - t.n) < 3 and o.good > max(1, 2 * o.bad)]
        for o in near if t.bad >= t.good else []:
            for R in _shifted(o.roles, t.n):
                was = (t.roles, t.good, t.bad); t.roles = R; _score(t)
                if t.good - t.bad <= was[1] - was[2] or not _words_fit(t):
                    t.roles, t.good, t.bad = was


def _shifted(R: list[str | None], n: int) -> list[list[str | None]]:
    """The columns of a neighbour sheet, one or two cut off or added at either side."""
    k = abs(len(R) - n)
    return [R[a:len(R) - k + a] for a in range(k + 1)] if len(R) > n else [[None] * a + R + [None] * (k - a) for a in range(k + 1)]


def _words_fit(t: Tab) -> bool:
    """The columns that should hold words do, and those that should hold figures do."""
    for c, k in enumerate(t.roles):
        L = [x for r in t.rows if (x := tidy(r[c])) not in ("", "-")]
        if L and k in MEANS and sum(bool(figure(x)) for x in L) < .5 * len(L) or L and k in ("description", "rate_words") and sum(bool(figure(x)) for x in L) > .5 * len(L):
            return False
    return True


def _priced(t: Tab) -> bool:
    """A list with prices, and not a form that happens to have figures in it."""
    k = set(t.roles); h = sum(bool(says(x)[1]) for x in t.heads)
    if h < 2 and COVER.search(t.v.whole):
        return False
    return "rate" in k and bool({"amount", "upto_amount", "rate_words"} & k or {"quantity", "qty_this_bill"} & k and h >= 2) and (t.good > 0 and t.good >= t.bad or h >= 2)


def _wordy(t: Tab) -> bool:
    """The sheet of words of a list whose figures stand on the next sheet: item, description, unit, and no figures."""
    k = t.roles; figs = [c for c in range(t.n) if c not in (t.col("item_no"),) and sum(bool(figure(r[c])) for r in t.rows) > .4 * len(t.rows)]
    if figs or "description" not in k or t.n > 5:
        return False
    d = t.col("description"); numbered = sum(bool(NUMBERED.match(tidy(r[t.col("item_no")]))) for r in t.rows) if "item_no" in k else 0; return ("unit" in k or numbered >= .5 * len(t.rows) and sum(len(tidy(r[d])) for r in t.rows) > 24 * len(t.rows)) and numbered > 0


def _join(a: Tab, b: Tab, agreed: dict[str, set]) -> None:
    """Rows of the words sheet -> rows of the figures sheet, in order. The agreed rates help to see which line is which when one of the sheets has a row more; they never change a figure."""
    d, u, k = a.col("description"), a.col("unit"), a.col("item_no"); A = []; rc = b.col("rate"); owner = defaultdict(set)
    for i, S in agreed.items():
        for x in S:
            owner[x].add(i)
    for r in a.rows:
        w, no, un = tidy(r[d]), tidy(r[k]) if k is not None else "", tidy(r[u]) if u is not None else ""
        if w or no or un:
            A.append((label(no), w, un, row_kind(w) == "total" and len(w) < 40))
    B = [i for i, r in enumerate(b.rows) if any(tidy(c) not in ("", "-") for c in r)]

    def near(x, j: int) -> float:
        no, w, un, total = x; r = b.rows[j]; rate = number(r[rc]); told = " ".join(tidy(c) for c in r if c and not figure(c)); s = 0.
        if rate is None:
            s = 2. if total else -.5 if un else .4
        elif total:
            s = -3.
        else:
            s = 2. if un else -.6
            if no in agreed:
                s += 3. if rate in agreed[no] else -2. if owner.get(rate) else -.4
        return s + (max(0., like(told, w)) if told and w else 0.)
    _, P = _order(A, B, near, -.4, -.7); at = {j: A[i] for i, j in P}; X = [at.get(j, ("", "", "", False)) for j in range(len(B))]; pos = dict(zip(B, X)); l = b.page
    bu = b.col("unit"); new = [[pos[i][0], pos[i][1], pos[i][2]] if i in pos else ["", "", ""] for i in range(len(b.rows))]
    if bu is not None:                                        # the unit mostly stands with the words, but some print it with the figures
        for i, x in enumerate(new):
            x[2] = x[2] or tidy(b.rows[i][bu])
    b.heads = ["", "", ""] + b.heads; b.roles = ["item_no", "description", "unit"] + [None if x in ("item_no", "description", "unit") else x for x in b.roles]; b.rows = [x + r for x, r in zip(new, b.rows)]
    if l is not None:
        b.page = List_(b.heads, b.roles, b.rows, l.first, {(i, c + 3): x for (i, c), x in l.at.items()}, {(i, c + 3): x for (i, c), x in l.looks.items()}, [-1.] * 3 + list(l.x) if l.x else [], l.y)
    else:
        s = b.own; x0 = s.x[0]; H = s.head; s.x = [x0, x0, x0] + s.x; s.heads = ["", "", ""] + s.heads
        s.boxes = [[Box(r, c, None, True, [{"view": "page", "text": new[r - H][c], "candidates": [], "sure": 0.}] if r >= H and new[r - H][c] else []) for c in range(3)] + L for r, L in enumerate(s.boxes)]


def label(t: str) -> str:
    """Item number as it stands in the list, without points and brackets: "E-4" stays apart from "4"."""
    m = NUMBERED.match(tidy(t).translate(DEVANAGARI)); return re.sub(r"\W+", "", m[1].replace(".", "·")).replace("·", ".").upper() if m else ""


def _flow(T: list[Tab]) -> None:
    """An item that begins on one line, or on one page, and has its figures further down becomes one row."""
    held: list[tuple[Tab, int]] = []
    for t in T:
        d, k = t.col("description"), t.col("item_no")
        if d is None:
            held = []; continue
        nums = [c for c, r in enumerate(t.roles) if r in MEANS]
        for i, r in enumerate(t.rows):
            has = any(figure(r[c]) for c in nums); w = tidy(r[d]); no = label(r[k]) if k is not None else ""; foot = row_kind(w) or FOOT.search(w) and len(w) < 60
            if foot:
                held = []; continue
            if no and held and not has:
                held = []
            if not has:
                if no or w and held:
                    held.append((t, i))
                continue
            if held and not no:                               # the figures of what began above
                first = next((label(q.rows[j][q.col("item_no")]) for q, j in held if q.col("item_no") is not None and label(q.rows[j][q.col("item_no")])), ""); before = " ".join(tidy(q.rows[j][q.col("description")]) for q, j in held)
                if first and k is not None:
                    _write(t, i, k, first); _write(t, i, d, (before + " " + w).strip())
                    for q, j in held:
                        _write(q, j, q.col("description"), ""); _write(q, j, q.col("item_no"), "")
                        u = q.col("unit")
                        if u is not None and tidy(q.rows[j][u]):
                            if t.col("unit") is not None and not tidy(r[t.col("unit")]):
                                _write(t, i, t.col("unit"), tidy(q.rows[j][u]))
                            _write(q, j, u, "")
            held = []


def _split(T: list[Tab]) -> None:
    """A tall row with its number and figures in the middle of the box is often written out as two: first the words alone, then "4 | Nos | 25.00 | 14792.51". The words go to the figures."""
    for t in T:
        d, k, u = t.col("description"), t.col("item_no"), t.col("unit"); nums = [c for c, r in enumerate(t.roles) if r in MEANS]
        if d is None or k is None:
            continue
        for i, (a, b) in enumerate(zip(t.rows, t.rows[1:])):
            w, x = tidy(a[d]), tidy(b[d]); one = norm_unit(x) in UNITS
            if label(a[k]) or any(figure(a[c]) for c in nums) or len(re.findall(r"[^\W\d_]{3,}", w)) < 4 or row_kind(w) or not label(b[k]) or sum(bool(figure(b[c])) for c in nums) < 2 or x and not one:
                continue
            _write(t, i + 1, d, w); _write(t, i, d, "")
            if one and u is None and (free := next((c for c, r in enumerate(t.roles) if r is None and not any(tidy(r[c]) for r in t.rows)), None)) is not None:
                t.roles[free] = "unit"; u = free
            if one and u is not None and not tidy(b[u]):
                _write(t, i + 1, u, x)


def _count(T: list[Tab]) -> None:
    """3 | (nothing) | 5: a priced row whose number a fold or the edge of the photo hides is item 4. Only where whole numbers stand on both sides and the rows between them are exactly as many as the numbers that are missing."""
    L = [(t, i, label(t.get(i, "item_no"))) for t in T if t.col("item_no") is not None for i in range(len(t.rows)) if number(t.get(i, "rate")) and len(re.findall(r"[^\W\d_]{3,}", t.get(i, "description"))) > 1]
    at = [k for k, x in enumerate(L) if x[2].isdigit()]
    for a, b in zip(at, at[1:]):
        gap = L[a + 1:b]
        if gap and int(L[b][2]) - int(L[a][2]) == len(gap) + 1 and not any(x[2] for x in gap):
            for n, (t, i, _) in enumerate(gap, int(L[a][2]) + 1):
                _write(t, i, t.col("item_no"), str(n))


def _write(t: Tab, i: int, c: int, text: str) -> None:
    """Moves words, never figures."""
    t.rows[i][c] = text; look = [{"view": "page", "text": text, "candidates": [], "sure": 0.}] if text else []
    if t.own is not None:
        t.own.boxes[t.own.head + i][c].looks = look
    else:
        t.page.rows[i][c] = text; t.page.looks.pop((i, c), None)


FOOT = re.compile(r"\b(add|less|deduct|gst|cgst|sgst|igst|vat|cess|insurance|kridl|service charges?|contingenc\w*|royalty|rebate|say|limited|round\w*|tender (?:premium|below|above))\b|\d\s?%", re.I)


def _own(s: TableSheet) -> list[list[str]]:
    return [[b.best() for b in r] for r in s.boxes[s.head:]]


def _agreed(T: list[Tab]) -> dict[str, set]:
    """Item -> rates, from the lists that hold no amounts of a bill."""
    out: dict[str, set] = defaultdict(set)
    for t in T:
        if "rate" in t.roles and not {"qty_this_bill", "qty_upto_date"} & set(t.roles):
            for r in range(len(t.rows)):
                n, x = label(t.get(r, "item_no")), number(t.get(r, "rate"))
                if n and x:
                    out[n].add(x)
    return out


COVER = re.compile(r"contract certificate|memorandum of payment|head of account|received payment", re.I)
SIZES = {"length", "breadth", "depth"}
OTHERS = (K.INVOICE, K.TEST_REPORT, K.LORRY_RECEIPT, K.FREIGHT_BILL)
QUOTES = re.compile(r"quoted by|\bl-?[123]\b|bidder", re.I)


def lead(views: list[View]) -> None:
    """Puts the priced lists of every file in order. Pages of other papers are left alone."""
    files: dict[str, list[View]] = defaultdict(list)
    for v in views:
        v.follows = False; files[v.sheaf].append(v)
    done: list[tuple[list[View], list[Tab]]] = []
    for V in files.values():
        P, O = [], []
        for v in V:
            if any(s.led is not None or len(SIZES & set(s.roles)) > 1 for s in v.sheets) or not v.lists and not v.sheets or (k := kind_of(v)[0]) in OTHERS or k == K.RATE_CONTRACT and v is V[0]:
                continue
            if any(NOT_THIS & {r for r in l.roles if r} or len({h for h, r in zip(l.heads, l.roles) if QUOTES.search(h) and r != "rate_words"}) > 1 for l in v.lists):
                continue
            P += [Tab(v, list(l.heads), [list(r) for r in l.rows], page=l) for l in v.lists if l.rows]; O += [Tab(v, list(s.heads), _own(s), own=s) for s in v.sheets if len(s.rows) > s.head and not NOT_THIS & set(s.roles)]
        _give(P); _give(O); T: list[Tab] = []
        for t in P:                                           # a column of dashes describes nothing: the words stand on the page beside this one
            d = t.col("description")
            if d is not None and not any(re.search(r"[^\W\d_]{3,}", tidy(r[d])) for r in t.rows):
                t.roles[d] = None
        for v in V:
            p = [t for t in P if t.v is v and (_priced(t) or _wordy(t))]; o = [t for t in O if t.v is v]
            for t in o:                                       # what our own cutting said before stays when it explains the rows as well
                new = (t.roles, t.good, t.bad); t.roles = list(t.own.roles); _score(t)
                if t.good - t.bad < new[1] - new[2] or not {"rate", "amount"} <= set(t.roles):
                    t.roles, t.good, t.bad = new
            o = [t for t in o if _priced(t)]
            if not p and not o:
                continue
            a, b = sum(t.good for t in o), sum(t.good for t in p); whole = not b and a > max(3, 2 * sum(t.bad for t in o))      # the page as written out broke off after a line or two, and our own cutting has rows that multiply out
            rows = lambda L: sum(sum(bool(number(t.get(i, "rate"))) for i in range(len(t.rows))) for t in L if "rate" in t.roles)
            T += o if o and a >= b and (a or rows(o) >= rows(p)) and rows(o) >= .8 * rows(p) and (sum(len(t.rows) for t in o) <= 1.6 * max(1, sum(len(t.rows) for t in p)) or whole) or not p else p
        if any(_priced(t) for t in T):
            done.append((V, T))
    agreed = _agreed([t for _, T in done for t in T if _priced(t)])
    for V, T in done:
        keep: list[Tab] = []; i = 0
        while i < len(T):
            a = T[i]; b = T[i + 1] if i + 1 < len(T) else None
            if b is not None and _wordy(a) and not _priced(a) and _priced(b) and b.col("description") is None and V.index(b.v) - V.index(a.v) <= 1:
                _join(a, b, agreed); a.v.gives = True; keep.append(b); i += 2; continue
            if _priced(a):
                keep.append(a)
            i += 1
        _split(keep); _flow(keep); _count(keep); mine: dict[int, list[Tab]] = defaultdict(list)
        for t in keep:                                        # 1, 2, 3, 4 under "Approved quantity" are the numbers of the rows
            t.roles = serial([(r + [""] * t.n)[:t.n] for r in t.rows], list(t.roles))
        for t in keep:
            mine[id(t.v)].append(t)
        for v in V:
            if getattr(v, "gives", False) and id(v) not in mine:
                v.sheets = []; continue
            L = mine.get(id(v))
            if not L:
                continue
            new = []
            for t in L:
                if t.own is not None:
                    s = t.own; s.roles = list(t.roles)
                else:
                    l = t.page; l.roles = list(t.roles); l.rows = t.rows; l.heads = t.heads; s = sheet(l, v.reads)
                s.flow = True; new.append(s)
            a, b = min(r[0] for s in new for r in s.rows), max(r[1] for s in new for r in s.rows); v.sheets = [s for s in v.sheets if s not in new and s.rows and min(b, s.rows[-1][1]) - max(a, s.rows[0][0]) < .5 * (s.rows[-1][1] - s.rows[0][0])] + new
        first = min((V.index(t.v) for t in T), default=0)
        for i, v in enumerate(V):                             # a sheet that begins with its table goes on with what came before
            if i > 0 and (id(v) in mine or getattr(v, "gives", False)) and len(tidy(re.split(r"<table", v.whole)[0])) < 60:
                v.follows = True
