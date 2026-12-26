"""Puts the different looks at one page side by side: which text of a strip or of the whole page belongs to which box.
The boxes come from our own cutting. A strip gives rows of text without places, so its rows and columns are matched to the boxes in order, by what was read in each."""
from __future__ import annotations
import re
from collections import Counter
from dataclasses import dataclass, field
from difflib import SequenceMatcher
from functools import lru_cache
from ..solve.figures import clean, value
from .point import pointed
from .roles import NUMBERS, plain, row_kind


def html_rows(t: str) -> list[list[list[str]]]:
    """Tables in a read-out -> rows -> cells. A cell that spans columns is followed by empty ones, so later columns keep their place."""
    out = []
    for tb in re.findall(r"<table[^>]*>(.*?)(?:</table>|$)", t, re.S):
        R = []
        for tr in re.findall(r"<tr[^>]*>(.*?)(?:</tr>|(?=<tr)|$)", tb, re.S):
            row = []
            for a, c in re.findall(r"<t[dh]([^>]*)>(.*?)(?:</t[dh]>|(?=<t[dh])|$)", tr, re.S):
                m = re.search(r'colspan="?(\d+)', a); row += [re.sub(r"<[^>]*>", " ", c).strip()] + [""] * (min(20, int(m[1])) - 1 if m else 0)
            R.append(row)
        out.append(R)
    return out


@lru_cache(100_000)
def like(a: str, b: str) -> float:
    """How well two readings of one box agree, -0.6 to 1."""
    if not a and not b:
        return .15
    if not a or not b:
        return -.6
    x, y = clean(a), clean(b)
    if x and y and max(len(plain(a)), len(plain(b))) < 1.6 * max(len(x), len(y)) + 3:
        a, b = x, y
    else:
        a, b = plain(a), plain(b)
    return 1. if a == b else 1.5 * SequenceMatcher(None, a, b, False).ratio() - .55


def _order(A: list, B: list, score, skip_a: float, skip_b: float) -> tuple[float, list[tuple[int, int]]]:
    """Best match of two lists that keeps the order of both."""
    n, m = len(A), len(B); S = [j * skip_b for j in range(m + 1)]; W = [[2] * (m + 1)]
    for i, a in enumerate(A, 1):
        N = [i * skip_a]; w = [1]; left = N[0]
        for j, b in enumerate(B, 1):
            x, y, z = S[j - 1] + score(a, b), S[j] + skip_a, left + skip_b; k = 0 if x >= y and x >= z else 1 if y >= z else 2; left = (x, y, z)[k]; N.append(left); w.append(k)
        S = N; W.append(w)
    i, j, P = n, m, []
    while i or j:
        w = W[i][j]
        if w == 0:
            P.append((i - 1, j - 1)); i -= 1; j -= 1
        elif w == 1:
            i -= 1
        else:
            j -= 1
    return float(S[m]), P[::-1]


def match_row(cells: list[str], boxes: list[str]) -> tuple[float, dict[int, str]]:
    """Cells of one written-out row -> columns of our table."""
    if len(cells) == len(boxes):
        s = sum(like(a, b) for a, b in zip(cells, boxes)) + .3
        if s > .35 * sum(bool(b) for b in boxes):
            return s, {j: c for j, c in enumerate(cells) if c}
    s, P = _order(cells, boxes, like, -.3, -.25); return s, {j: cells[i] for i, j in P if cells[i]}


def match_rows(rows: list[list[str]], boxes: list[list[str]]) -> dict[int, dict[int, str]]:
    """Rows of a strip or of a whole-page table -> our rows (index in `boxes`)."""
    if not rows or not boxes:
        return {}
    M = [[match_row(a, b) for b in boxes] for a in rows]; _, P = _order(list(range(len(rows))), list(range(len(boxes))), lambda i, j: M[i][j][0], -.2, -.4); return {j: M[i][j][1] for i, j in P if M[i][j][0] > 0 or len(rows) == len(boxes)}


@dataclass
class Box:
    """Everything seen in one box of a table."""
    row: int
    col: int
    at: dict | None = None                                    # place on the page
    ink: bool = False                                         # our own cutting found writing here
    looks: list[dict] = field(default_factory=list)           # {"view", "text", "candidates", "sure"}

    def best(self) -> str:
        """The text of the most trusted look. For matching and words, not for figures."""
        o = {"words": 0, "box": 1, "wide": 2, "near": 3, "sharp": 4, "strip": 5, "page": 6}; L = sorted((l for l in self.looks if l["text"] and l["text"] != "EMPTY"), key=lambda l: o.get(l["view"], 9)); return L[0]["text"] if L else ""


@dataclass
class TableSheet:
    x: list[float]
    rows: list[tuple[float, float]]
    head: int
    heads: list[str]
    roles: list[str | None]
    boxes: list[list[Box]]
    led: list | None = None                                   # a form people write across: its rows as the whole page gives them (led.py)
    flow: bool = False                                        # its columns were settled over all pages of the paper (build/priced.py)
    grid: int | None = None                                   # which of the ruled tables of the page this is; None: a list without rulings, found in the reading of the page (printed.py)


def headings(reads: list[dict], t: int, n: int) -> tuple[list[str], list[str | None]]:
    """What stands over the columns of table `t`, and what that means.
    Printed headings are the smallest writing on a page. On a faint or small picture one of them alone gives nothing, while the reading of the whole page still has the full row of headings. Where a heading is missing, it comes from there, as long as the headings both have say the same."""
    from .led import spread
    from .roles import role_of, roles_of
    H = [" ".join(r["text"] for r in reads if r["kind"] == "head" and r["table"] == t and r["col"] == c) for c in range(n)]; R = roles_of(H); page = next((r for r in reads if r["kind"] == "page"), None)
    if n < 5 or None not in R or page is None:
        return H, R
    best: tuple[float, list[str], list[str | None]] | None = None
    for tb in re.findall(r"<table[^>]*>(.*?)(?:</table>|$)", page["text"], re.S):
        top = [r for _, r in spread(tb)[:4] if sum(role_of(c) is not None for c in r) >= 3 and not any(re.search(r"\d\.\d", c) for c in r)]
        if not top:
            continue
        w = max(map(len, top)); P = [" ".join(dict.fromkeys(r[c] for r in top if c < len(r) and r[c])) for c in range(w)]; Q = roles_of([re.sub(r"^dimensions\s*", "", x, flags=re.I) for x in P])
        for d in range(min(0, n - w), max(0, n - w) + 1):     # an empty margin that was cut as a column of its own moves everything by one
            both = [(R[c], Q[c - d]) for c in range(n) if 0 <= c - d < w and R[c] and Q[c - d]]; ok = sum(a == b for a, b in both); full = w == n and None not in Q and len(set(Q)) == n; bad = len(both) - ok
            if bad and not (full and ok >= bad) or ok < 2 and not (full and ok >= bad):
                continue
            h = [P[c - d] if 0 <= c - d < w and Q[c - d] and (R[c] is None or bad) else H[c] for c in range(n)]; v = ok - bad + sum(map(bool, h)) / 100
            if best is None or v > best[0]:
                best = (v, h, [Q[c - d] if 0 <= c - d < w and Q[c - d] and (R[c] is None and Q[c - d] not in R or bad) else R[c] for c in range(n)])
    return best[1:] if best else (H, R)


def sheets(reads: list[dict], roles: list[list[str | None]] | None = None) -> list[TableSheet]:
    """The reads of one page -> its tables, with every look put in its box."""
    lay = next((r for r in reads if r["kind"] == "layout"), None)
    if lay is None:
        return []
    out = []
    for t, g in enumerate(lay["grids"]):
        n = len(g["x"]) - 1; H, R = headings(reads, t, n); B = [[Box(r, c, None, bool(g["ink"][r][c])) for c in range(n)] for r in range(len(g["rows"]))]
        for r in reads:
            if r["kind"] == "cell" and r["table"] == t and r["finish"] != "error":
                b = B[r["row"]][r["col"]]; b.at = b.at or r["box"]; b.looks.append({k: r[k] for k in ("view", "text", "candidates", "sure")})
        have = lambda R: [[b.best() for b in B[i]] for i in R]
        for r in reads:
            if r["kind"] == "strip" and r["table"] == t:
                T = [x for tb in html_rows(r["text"]) for x in tb]
                for k, cells in match_rows(T, have(r["rows"])).items():
                    for c, s in cells.items():
                        B[r["rows"][k]][c].looks.append({"view": "strip", "text": s, "candidates": [], "sure": 0.})
        out.append(TableSheet(g["x"], [tuple(x) for x in g["rows"]], g["head"], H, roles[t] if roles else R, B, grid=t))
        if g.get("form"):
            out[-1].roles = two_in_one(form_roles(out[-1].roles), H, reads, t)
        if g.get("form") and "quantity" in out[-1].roles and len({"number", "length", "breadth", "depth"} & set(out[-1].roles)) > 2:
            from .led import lead
            out[-1].led = lead(reads, t, out[-1].roles, lay["marks"][0]["box"]["page_id"] if lay["marks"] else next((r["box"]["page_id"] for r in reads if r.get("box")), ""))
    page = next((r for r in reads if r["kind"] == "page"), None); lists = []
    if page and not any(s.led for s in out):
        from .printed import covered, lists_of, sheet
        lists = [sheet(l, reads) for l in lists_of(reads) if not covered(l, out)]
        if lists:                                             # what our cutting made of the same lines would only repeat them badly
            a, b = min(r[0] for s in lists for r in s.rows), max(r[1] for s in lists for r in s.rows); out = [s for s in out if not s.rows or min(b, s.rows[-1][1]) - max(a, s.rows[0][0]) < .5 * (s.rows[-1][1] - s.rows[0][0])]
    if page and not lists and not any(s.led for s in out):    # the whole-page look, table by table: each goes to the one of ours it fits best
        for tb in html_rows(page["text"]):
            best = None
            for s in out:
                body = [[b.best() for b in l] for l in s.boxes[s.head:]]; m = match_rows(tb, body); v = sum(like(a, body[k][c]) for k, l in m.items() for c, a in l.items() if c < len(body[k]))
                if m and (best is None or v > best[0]):
                    best = (v, s, m)
            if best and best[0] > 1:
                for k, l in best[2].items():
                    for c, a in l.items():
                        best[1].boxes[best[1].head + k][c].looks.append({"view": "page", "text": a, "candidates": [], "sure": 0.})
    for said, L in pointed(reads):                            # figures Patram pointed at, because our own cutting had missed them
        v = value(clean(said)); at = L[0]["box"]; y = (at["y0"] + at["y1"]) / 2; C = [(abs((s.rows[b.row][0] + s.rows[b.row][1]) / 2 - y), b) for s in out if s.led is None for R in s.boxes[s.head:] for b in R if b.at is None and any(value(clean(l["text"])) == v for l in b.looks)]
        if C:
            b = min(C, key=lambda q: q[0])[1]; b.at = at; b.looks += [{k: l[k] for k in ("view", "text", "candidates", "sure")} for l in L]
    return out + lists


FIGURE = re.compile(r"^\W*(?:rs\.?\s*)?[\d०-९][\d०-९,]*(?:\.\s?[\d०-९]{1,3})?\W*[a-z.]{0,4}\W*$", re.I)


def grip(reads: list[dict], roles: list[list[str | None]] | None = None) -> tuple[int, int]:
    """Figures the reading of the whole page tells of, and how many of them stand in a box of their own that was looked at. Without the second kind nothing can be checked against the ink."""
    page = next((r for r in reads if r["kind"] == "page"), None); told = sum(bool(FIGURE.match(c)) for tb in html_rows(page["text"]) for r in tb for c in r) if page else 0; held = 0
    for s in sheets(reads, roles):
        if s.led is not None:
            held += sum(c.at is not None and any(clean(l["text"]) for l in c.looks if l["view"] not in ("page", "half")) for r in s.led for k, c in r.cells.items() if k in NUMBERS)
        else:
            held += sum(k is not None and any(FIGURE.match(l["text"]) for l in b.looks if l["view"] != "page") for R in s.boxes[s.head:] for b, k in zip(R, s.roles))
    return told, held


def form_roles(roles: list[str | None]) -> list[str | None]:
    """The printed form is always built alike: date, description, number, length, breadth, depth, contents, reference. Two or more sizes that were read place the rest."""
    F = ["number", "length", "breadth", "depth", "quantity", "reference"]; at = Counter(F.index(k) - i for i, k in enumerate(roles) if k in F).most_common()
    if not at or at[0][1] < 3 or sum(n for _, n in at[1:]) > at[0][1] - 2:      # "Contents" may have slipped by one, under a "Dimensions" that was written out too wide or too narrow
        return roles
    d = at[0][0]; out = [F[i + d] if 0 <= i + d < 6 else k if k not in F else None for i, k in enumerate(roles)]; first = -d
    if first >= 1 and "description" not in out:
        out[first - 1] = "description"
    if first >= 2 and not {"date", "item_no"} & set(out[:first]):
        out[0] = "date"
    return out


def two_in_one(roles: list[str | None], H: list[str], reads: list[dict], t: int) -> list[str | None]:
    """The printed line between depth and contents was not found: one column carries both headings, and the one after it that of the last column. As long as the page itself tells of no depth, what stands in the shared column is the contents."""
    from .led import body
    H = [" ".join(r["text"] for r in reads if r["kind"] == "head" and r["table"] == t and r["col"] == c) for c in range(len(H))]      # as they were read here; one that was hard to read may have been filled in from the page, and then one column off
    c = roles.index("depth") if "depth" in roles else None; own = re.compile(r"\bcontents?\b|\bquantity\b", re.I)
    if c is None or "reference" in roles or roles[c + 1:c + 2] != ["quantity"] or not own.search(H[c]) or own.search(H[c + 1]) or not re.search(r"\bdepth\b", H[c], re.I):
        return roles
    now = roles[:c] + ["quantity", "reference"] + roles[c + 2:]; page = next((r for r in reads if r["kind"] == "page"), None); P = body(page["text"], roles)[0] if page else []
    return now if sum("quantity" in p for p in P) > 2 and not any(value(clean(p.get("depth", ""))) is not None for p in P) else roles


def doubtful(reads: list[dict], roles: list[list[str | None]], most: int = 90) -> list[tuple[int, int, int]]:
    """Boxes worth more looks: every sum, every box where two looks differ, every box where only the strip saw something, and the least sure ones."""
    W = []
    for s in sheets(reads, roles):
        t = s.grid
        if s.led is not None or t is None:                    # the figures of a list without rulings had their own looks (page.py: printed)
            continue
        for r in range(s.head, len(s.rows)):
            words = " ".join(b.best() for b, k in zip(s.boxes[r], s.roles) if k not in NUMBERS); sums = row_kind(words) is not None
            for b, k in zip(s.boxes[r], s.roles):
                box = next((l for l in b.looks if l["view"] == "box"), None); st = [clean(l["text"]) for l in b.looks if l["view"] == "strip"]; a = clean(box["text"]) if box else ""
                if box is None and not (k in NUMBERS and any(st)):
                    continue
                if box is None or not a and any(st):
                    W.append((1.5, (t, r, b.col)))
                elif sums:
                    W.append((3., (t, r, b.col)))
                elif st and st[0] != a or value(a) is None and a:
                    W.append((2., (t, r, b.col)))
                elif box["sure"] < .9:
                    W.append((1 - box["sure"], (t, r, b.col)))
    return [c for _, c in sorted(W, key=lambda x: -x[0])[:most]]
