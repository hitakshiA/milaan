"""Which figures may be used without a person.

A figure is accepted only when ALL of these hold:
1. its probability stays above the cut-off even if clerks slip four times more, or four times less, than we counted
2. the ink supports it by itself: a read really said it (or came within 100 to 1 of the best). A figure that only the sums call for is never accepted, it is asked about
3. a named proof covers it: the row multiplies out, or the page adds up, or it is carried over correctly. "The model was sure" is no proof
4. every digit that could change with all sums still passing (a length of 12.04 or 12.05 may give the same rounded quantity) is sure from the ink alone. A 1 changes no product at all: where half of the reads see a dash or nothing, it is asked about

A clerk's mistake is a finding of its own: both figures are shown, nothing is repaired.
"""
from __future__ import annotations
import math
import re
from dataclasses import dataclass, field
from decimal import ROUND_CEILING, ROUND_DOWN, ROUND_HALF_UP, Decimal
import numpy as np
from .chain import Page, PageOut, solve
from .figures import Field, one_off, value
from .rows import FACTORS, RowIn, room

CUT = .995                                                    # set on tuning books, see release tables
RATES = (1., .25, 4.)
TIMES = re.compile(r"\d{1,3}\s*[xX×*]\s*\d{1,3}")


@dataclass
class Decision:
    row: str
    box: str
    text: str | None
    p: float                                                  # lowest probability over the clerk rates
    state: str                                                # accept, review, cannot_read
    proof: list[tuple[str, str]] = field(default_factory=list)  # (kind, plain sentence)
    blocker: str | None = None
    others: list[tuple[str, float]] = field(default_factory=list)


@dataclass
class Finding:
    """What the paper itself gets wrong."""
    row: str
    kind: str                                                 # product_wrong, factor_mismatch, sum_wrong, carry_wrong
    text: str
    should_be: Decimal | None
    p: float


@dataclass
class PageDecision:
    id: str
    figures: dict[tuple[str, str], Decision]
    findings: list[Finding]
    adds_up: bool
    out: PageOut


def _round(x: Decimal, dp: int, cut: int) -> Decimal:
    return x.quantize(Decimal(1).scaleb(-dp), rounding=(ROUND_HALF_UP, ROUND_DOWN, ROUND_CEILING)[cut])


def _lp(f: Field, t: str) -> float:
    return next((c.lp for c in f.cands if c.text == t or c.value == value(t)), -99.)


def _top(e: dict[str, float]) -> str:
    """The most likely figure. 1 and 1.0 are one figure written in two ways, so they count together."""
    W: dict = {}
    for t, p in e.items(): W.setdefault(t if value(t) is None else value(t), []).append((p, t))
    return max(max(W.values(), key=lambda l: sum(p for p, _ in l)))[1]


def _share(e: dict[str, float], t: str) -> float:
    v = value(t); return min(1., sum(p for x, p in e.items() if x == t or v is not None and value(x) == v))


def _loose(f: Field, t: str, passes) -> float:
    """Weight of all other figures, one digit away, that would pass the same sums, against this one, from the ink alone."""
    v = value(t)
    if v is None or not all(c.isdecimal() or c == "." for c in t):
        return 0.
    me = _lp(f, t); s = 0.
    for i, c in enumerate(t):
        if c.isdecimal():
            for d in "0123456789":
                o = t[:i] + d + t[i + 1:]
                if d != c and passes(value(o)):
                    s += math.exp(max(_lp(f, o), me - 7.5) - me)      # not in the list: at least the floor every digit has
    return s


def _exact(P: Page, O: PageOut, total: str) -> bool:
    """The most likely figures, added up once more in plain whole paise."""
    sign = {r.id: r.sign for r in P.rows}; bf = max(O.bf, key=O.bf.get) if O.bf else "0"
    if bf == "?":
        return False
    q = [(sign[r.id], max(r.p["quantity"], key=r.p["quantity"].get)) for r in O.rows if r.p.get("quantity")]; return sum((g * value(t) for g, t in q), value(bf)) == value(total)


def decide(pages: list[Page], cut: float = CUT) -> list[PageDecision]:
    memo: dict = {}; runs = [solve(pages, r, memo) for r in RATES]; out = []
    for k, P in enumerate(pages):
        O = runs[0][k]; low = lambda get: min(get(r[k]) for r in runs); D: dict[tuple[str, str], Decision] = {}; find: list[Finding] = []; m, pm = O.mode; tstate = low(lambda o: o.total_state.get("ok", 0.)); tt = max(O.total, key=O.total.get) if O.total else None; pt = low(lambda o: o.total.get(tt, 0.)) if tt else 0.
        adds = bool(tt and tt != "?" and tstate >= cut and pt >= cut) and _exact(P, O, tt); fr = {r.id: r for r in P.rows}; best: dict[str, dict[str, str]] = {}
        for j, r in enumerate(O.rows):
            F = fr[r.id].fields; v = {n: _top(e) for n, e in r.p.items() if e}; best[r.id] = v; pok = low(lambda o: o.rows[j].state["ok"]); fac = [n for n in FACTORS if n in v]; prod = math.prod([value(v[n]) for n in fac], start=Decimal(1)) if fac else None; q = value(v["quantity"]) if "quantity" in v else None
            hit = q is not None and prod is not None and _round(prod, P.dp, m.cut) == abs(q)
            near = lambda x, y, n: abs(float(x) - float(y)) * 10 ** P.dp <= float(room(x, n, P.dp)); num = value(v["number"]) if m.kept and not hit and "number" in v and len(fac) > 1 else None      # kept places: see rows.Mode
            exact = hit or q is not None and prod is not None and bool(num) and near(prod, abs(q), num); real = [n for n in fac if value(v[n]) != 1]; copyrow = len(real) <= 1 and not any(TIMES.fullmatch(v[n]) for n in fac)      # quantity only repeats the length: the same hand and the same look twice, so no proof by itself. "1x1" in one box and 1 in another is a product that somebody wrote down
            bare = P.sizes and P.dp == 0 and prod is not None and abs(prod - prod.to_integral_value()) > Decimal(".005")      # 30.00 x 1.65 = 49.50 and only 49 was read: the places after the point were outside the box, or the clerk left them out. The sum can't say which
            rowproof = exact and pok >= cut and not copyrow and not bare; words = " x ".join(v[n] for n in fac) + f" = {v.get('quantity')}" if fac else ""
            if exact and num:
                words += f", with places of {v['number']} that are not printed"
            for n, f in F.items():
                if n not in v:
                    D[r.id, n] = Decision(r.id, n, None, 0., "cannot_read", blocker="nothing could be read here"); continue
                t = v[n]; p = low(lambda o: _share(o.rows[j].p.get(n, {}), t)); proof = []; block = None; b = f.best; ink = b is not None and _lp(f, t) >= b.lp - 4.6
                if rowproof:
                    proof.append(("row_product", words))
                if adds and n == "quantity":
                    proof.append(("page_sum", f"the rows on this page add up to {tt}"))
                if adds and n != "quantity" and exact and pok >= cut:
                    proof.append(("page_sum", f"{words}, and the page adds up to {tt}"))
                if n == "quantity":
                    passes = (lambda x: exact and x is not None and (near(prod, x, num) if num else _round(prod, P.dp, m.cut) == x)) if not adds else (lambda x: False)
                else:
                    rest = prod / value(t) if value(t) else Decimal(0); passes = lambda x, rest=rest, n=n: x is not None and q is not None and (near(rest * x, abs(q), x if n == "number" else num) if num else _round(rest * x, P.dp, m.cut) == abs(q))
                loose = _loose(f, t, passes) if proof else 0.
                if not ink:
                    block = "the sums call for a figure nobody read here"
                elif p < cut:
                    o = [x for x in r.p[n] if x != t and (value(t) is None or value(x) != value(t))][:1]; block = "two readings of it are possible" if o else "the reading is not sure enough"
                elif not proof and bare:
                    block = "the places after the point may be missing"
                elif not proof:
                    block = "no sum covers it" if P.total is None else "the page total does not settle it"
                elif loose > (1 - cut) * 2:
                    block = "a digit here could be different and the sums would still pass"
                elif n != "quantity" and value(t) == 1 and 2 * f.empty >= f.seen > 0:
                    block = "a 1 changes no product, and most readings see no figure here"
                D[r.id, n] = Decision(r.id, n, t, p, "accept" if block is None else ("review" if p > .05 else "cannot_read"), proof if block is None else [], block, [(x, round(y, 4)) for x, y in r.p[n].items() if x != t][:3])
            # what the clerk got wrong
            bad = low(lambda o: 1 - o.rows[j].state["ok"]) if fac and q is not None else 0.
            if fac and q is not None and not exact and bad >= .9 and all(low(lambda o: o.rows[j].p[n].get(v[n], 0.)) >= .9 for n in v):
                s = _round(prod, P.dp, m.cut); h = m.habit if m.habit and pm > .9 and m.habit[0] in fac else None
                find.append(Finding(r.id, "factor_mismatch" if h else "product_wrong", (f"{h[0]} is written {v[h[0]]}, but the quantity was worked out with {h[1]:g}. " if h else "") + f"{' x '.join(v[n] for n in fac)} is {s}, the book says {v['quantity']}", s, bad))
        for n, f, d in (("total", P.total, O.total), ("bf", P.bf, O.bf)):
            if f is None:
                continue
            t = max(d, key=d.get) if d else "?"; p = low(lambda o: (o.total if n == "total" else o.bf).get(t, 0.)); ok = n == "total" and adds or n == "bf" and P.linked and low(lambda o: o.copy_ok) >= cut
            D[P.id, n] = Decision(P.id, n, None if t == "?" else t, p, "accept" if ok and p >= cut else "review" if t != "?" else "cannot_read", ([("page_sum", f"the rows add up to {t}")] if n == "total" else [("carry", f"the page before carries {t} forward")]) if ok and p >= cut else [], None if ok and p >= cut else "the rows and this figure do not settle each other", [(x, round(y, 4)) for x, y in d.items() if x not in (t, "?") and y > 1e-4][:3])
        if tt and tt != "?" and not adds and pt >= .9:
            bad = low(lambda o: 1 - o.total_state.get("ok", 0.)); s = sum((value(best[r.id]["quantity"]) * r.sign for r in P.rows if "quantity" in best.get(r.id, {})), Decimal(0)); b = value(max(O.bf, key=O.bf.get)) if O.bf and max(O.bf, key=O.bf.get) != "?" else Decimal(0)
            if bad >= .9 and (P.bf is None or max(O.bf, key=O.bf.get) != "?" and low(lambda o: max(o.bf.values())) >= .9) and all(D[r.id, "quantity"].p >= .9 for r in P.rows if (r.id, "quantity") in D):
                find.append(Finding(P.id, "sum_wrong", f"the rows add up to {s + (b or 0)}, the page says {tt}", s + (b or 0), bad))
        if P.linked and P.bf is not None and O.bf:
            c = low(lambda o: 1 - o.copy_ok); t = max(O.bf, key=O.bf.get); prev = runs[0][k - 1].total if k else {}
            if c >= .9 and t != "?" and prev:
                a = max(prev, key=prev.get)
                if a != "?" and value(a) != value(t):
                    find.append(Finding(P.id, "carry_wrong", f"the page before carries {a} forward, this page brings {t} forward", value(a), c))
        out.append(PageDecision(P.id, D, find, adds, O))
    return out
