"""Two readers for one page. Patram as published and our tuned copy make different mistakes, so each of them reads the page and proves its own figures, and the two results are laid over each other here.
The published copy is the first reader: on the seen city bills that order accepted 17 figures more of 2,041 than the other one.

  both read the same           the figure is taken as soon as one of them has proved it
  one saw nothing there        the figure of the other one stays as it is
  they read different figures  nothing is taken, whatever was proved: a person decides, and sees neither of the two

The lines of a page are those of the reader that saw more figures there. The rows of the second reader carry their own names (page.s0r3 beside page.t0r3), so that the answer a person gave to one row never lands in another.
The same copy reading twice repeats its own mistakes, so this is done with two different copies only."""
from __future__ import annotations
import re
from ..types import Candidate, ClerkSlip, Figure, Paper, Proof, Row, State

APART = "the two readings of this place differ"
NEW = {"measurement", "bill_line", "rate_line", "invoice_line", "pipe_line", "material_line", "test_line"}      # rows that may come from the second reader alone


def _span(r: Row, page: str | None = None) -> tuple[float, float] | None:
    B = [f.box for f in r.figures.values() if f.box and (page is None or f.box.page_id == page)]
    return (min(b.y0 for b in B), max(b.y1 for b in B)) if B else None


def _like(a: Row, b: Row) -> float:
    """How much two rows are the same line of the paper: the same place, and the same figures in it."""
    s, t = _span(a), _span(b)
    if s is None or t is None or a.page_id != b.page_id: return 0.
    over = min(s[1], t[1]) - max(s[0], t[0]); low = min(s[1] - s[0], t[1] - t[0])
    if over <= .3 * low: return 0.
    same = sum(n in b.figures and f.value is not None and f.value == b.figures[n].value for n, f in a.figures.items()); return min(1., over / max(low, 1e-9)) + same + .5 * (a.kind == b.kind)


def _pairs(A: list[Row], B: list[Row]) -> dict[int, int]:
    """Rows of one page next to each other, in order."""
    n, m = len(A), len(B); S = [[0.] * (m + 1) for _ in range(n + 1)]; W = {}
    for i in range(1, n + 1):
        for j in range(1, m + 1):
            s = _like(A[i - 1], B[j - 1]); S[i][j], W[i, j] = max((S[i - 1][j - 1] + s, 0) if s > 0 else (-1., 0), (S[i - 1][j], 1), (S[i][j - 1], 2))
    i, j, out = n, m, {}
    while i and j:
        if W[i, j] == 0: out[i - 1] = j - 1; i -= 1; j -= 1
        elif W[i, j] == 1: i -= 1
        else: j -= 1
    return out


def _figure(a: Figure | None, b: Figure | None, id: str) -> Figure:
    if a is not None and a.read_by == "person": return a
    if a is None or b is not None and (b.read_by == "person" or a.value is None and (b.value is not None or not a.text)): return b.model_copy(update={"id": id})
    if b is None or b.value is None: return a
    if a.value == b.value:
        if a.state == State.ACCEPT or b.state != State.ACCEPT: return a
        return a.model_copy(update={"state": State.ACCEPT, "blocker": None, "proofs": [Proof(**p.model_dump()) for p in b.proofs], "box": a.box or b.box})
    first, other = (b, a) if b.state == State.ACCEPT != a.state else (a, b); C = {c.text: c for c in [*first.candidates, *other.candidates]}
    for f in (first, other):
        if f.text and f.text not in C: C[f.text] = Candidate(text=f.text, p=.5)
    return first.model_copy(update={"id": id, "state": State.REVIEW, "proofs": [], "blocker": APART, "candidates": sorted(C.values(), key=lambda c: -c.p)[:10]})


def _row(a: Row, b: Row) -> Row:
    F = {n: _figure(a.figures.get(n), b.figures.get(n), f"{a.id}.{n}") for n in [*a.figures, *(n for n in b.figures if n not in a.figures)]}; apart = any(f.blocker == APART for f in F.values()); up = {"figures": F}
    if a.slip != b.slip and (apart or a.slip == ClerkSlip.NONE): up |= {"slip": ClerkSlip.NONE, "slip_text": None, "should_be": None} if apart else {"slip": b.slip, "slip_text": b.slip_text, "should_be": b.should_be}      # a mistake of the clerk is only one when the figures are certain
    if b.basis and a.basis != b.basis and any(f.state == State.ACCEPT for f in b.figures.values()) and not any(f.state == State.ACCEPT for f in a.figures.values()): up |= {"basis": b.basis, "description": b.description}      # before or after the deductions: the reader that proved the total knows which one it is
    if a.item_no is None and b.item_no is not None: up["item_no"] = b.item_no
    if not a.description and b.description: up["description"] = b.description
    return a.model_copy(update=up)


ROW = re.compile(r"(?<=\.)[ts](?=\d+r\d)")       # the part of a name that says whose table a row stands in


def told(answers: list, second: bool) -> list:
    """The answers one of the two readers may use. What a person said about a row belongs to the reader whose row it is; everything else (the kind of a page, a date) to both."""
    whose = lambda a: m[0] if (m := ROW.search(a.figure_id)) else ""
    return [a.model_copy(update={"figure_id": ROW.sub("t", a.figure_id)}) if second else a for a in answers if whose(a) != ("t" if second else "s")]


def _names(papers: list[Paper]) -> list[Paper]:
    """The second reader's rows and figures under names of their own."""
    n = lambda i: ROW.sub("s", i); F = lambda D: {k: f.model_copy(update={"id": n(f.id), "proofs": [p.model_copy(update={"figures": [n(i) for i in p.figures]}) for p in f.proofs]}) for k, f in D.items()}
    return [p.model_copy(update={"fields": F(p.fields), "rows": [r.model_copy(update={"id": n(r.id), "figures": F(r.figures)}) for r in p.rows]}) for p in papers]


def _seen(L: list[Row]) -> int: return sum(f.value is not None for r in L for f in r.figures.values())


def join(A: list[Paper], B: list[Paper]) -> list[Paper]:
    """The papers of the first reader, with what the second one saw laid over them."""
    out, free, now = [], _names(B), {}                       # now: which name a figure has after the two were laid together
    for p in A:
        q = max((q for q in free if q.kind == p.kind and set(q.page_ids) & set(p.page_ids)), key=lambda q: len(set(q.page_ids) & set(p.page_ids)), default=None)
        if q is None: out.append(p); continue
        rows: list[Row] = []
        for page in dict.fromkeys([*p.page_ids, *(r.page_id for r in p.rows)]):
            R, S = [r for r in p.rows if r.page_id == page], [r for r in q.rows if r.page_id == page]
            if _seen(S) > _seen(R): R, S = S, R
            at = _pairs(R, S); took = set(at.values()); L = [_row(r, S[at[i]]) if i in at else r for i, r in enumerate(R)]; spans = [s for r in L if (s := _span(r, page))]
            for i, j in at.items(): now |= {f.id: f"{R[i].id}.{n}" for n, f in S[j].figures.items()}
            for j, r in enumerate(S):                        # a line that only the other reader has, at a place where this one has nothing
                s = _span(r, page)
                if j in took or r.kind not in NEW or s is None or any(min(s[1], t[1]) - max(s[0], t[0]) > .3 * min(s[1] - s[0], t[1] - t[0]) for t in spans): continue
                L.append(r)
            mid = lambda r: (sum(_span(r, page)) / 2 if _span(r, page) else None); last = 0.; K = []
            for r in L[:len(R)]: last = m if (m := mid(r)) is not None else last; K.append((last, r))
            for r in L[len(R):]: K.append((mid(r) or last, r))
            rows += [r.model_copy(update={"order": i + 1, "paper_id": p.id}) for i, (_, r) in enumerate(sorted(K, key=lambda x: x[0]))]
        fields = {n: _figure(p.fields.get(n), q.fields.get(n), (p.fields.get(n) or q.fields[n]).id) for n in [*p.fields, *(n for n in q.fields if n not in p.fields)]}
        now |= {f.id: fields[n].id for n, f in q.fields.items()}; out.append(p.model_copy(update={"rows": rows, "fields": fields}))
    for p in out:
        for f in [*p.fields.values(), *(f for r in p.rows for f in r.figures.values())]:
            if any(i in now for x in f.proofs for i in x.figures): f.proofs = [x.model_copy(update={"figures": [now.get(i, i) for i in x.figures]}) for x in f.proofs]
    return out
