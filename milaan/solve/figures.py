"""Readings of one box -> likely figures.

All reads by Patram (plain, tuned, any crop) are ONE witness that looked several times: if a 7 looks like a 1, it looks like a 1 every time.
So each digit has a hidden "look" shared by all reads (S), and each read may slip on its own (R). Ten equal reads add little beyond two.
A second kind of witness (the ink network, trained apart, digits only) multiplies in by itself, damped.
Some probability always stays on "none of these".
"""
from __future__ import annotations
import math, re
from dataclasses import dataclass, field
from functools import lru_cache
from decimal import Decimal
from typing import Callable
import numpy as np


@dataclass
class Read:
    """One reading of one box."""
    text: str
    view: str = "strip"                                       # strip, strip_big, cell, cell_blind ...
    alts: list[tuple[str, float]] = field(default_factory=list)   # other texts the reader considered, with their probability
    blind: bool = False                                       # True: the crop did not show the other figures of the row, so the answer cannot have been worked out


@dataclass
class Cand:
    text: str
    value: Decimal
    lp: float                                                 # log probability from the ink alone
    inferred: bool = False                                    # no read ever said this; it came from arithmetic. Never accepted, only asked about


@dataclass
class Tables:
    """How often a digit looks like another (S) and how often one read slips (R). Fitted on pages kept apart from every test."""
    S: np.ndarray
    R: np.ndarray
    ink: float = .7                                           # damping of the ink network
    none: float = .02                                         # the truth is in no reading
    shape_slip: float = .02                                   # a read lost or added a digit or a point

    @staticmethod
    def default(look: float = .012, slip: float = .02) -> "Tables":
        S = np.full((10, 10), look * .5 / 9)
        for a, b, w in ((7, 1, 3), (1, 7, 2), (9, 8, 1.5), (8, 9, 1), (3, 8, 1), (9, 4, 1), (4, 9, 1), (2, 7, 1), (5, 6, 1), (6, 5, .5), (0, 6, 1), (6, 0, .5), (3, 5, 1), (2, 9, .5), (9, 3, .5), (9, 7, .5)):
            S[a, b] += look * w / 6
        np.fill_diagonal(S, 0); np.fill_diagonal(S, 1 - S.sum(1))
        R = np.full((10, 10), slip / 9); np.fill_diagonal(R, 1 - slip)
        return Tables(S, R)


def fit(samples: list[tuple[str, list[str]]], rounds: int = 15, none: float | None = None) -> Tables:
    """samples: (true figure, reads of it). Learns S and R by going back and forth between "what did it look like" and "how often does that happen".
    Weak starting counts keep rare mix-ups possible even when the samples never show them."""
    T = Tables.default(); s0 = Tables.default(.02).S; S, R = T.S, T.R; miss = tot = off = shp = 0
    for _ in range(rounds):
        s = s0 * 60; r = np.full((10, 10), .3) + np.eye(10) * 20; miss = tot = off = shp = 0
        for t, reads in samples:
            C = [c for c in (clean(x) for x in reads) if c]; tot += 1; miss += bool(C) and t not in C; d = [int(c) for c in t if c.isdecimal()]; same = [x for x in C if shape(x) == shape(t)]; shp += len(C) - len(same); off += len(C)
            for i, v in enumerate(d):
                o = [[int(c) for c in x if c.isdecimal()][i] for x in same]
                if not o:
                    continue
                q = S[v] * np.prod([R[:, k] for k in o], 0); q = q / q.sum(); s[v] += q
                for k in o:
                    r[:, k] += q
        S = s / s.sum(1, keepdims=True); R = r / r.sum(1, keepdims=True)
    return Tables(S, R, none=max(.005, min(.08, none if none is not None else miss / max(1, tot))), shape_slip=max(.005, min(.1, shp / max(1, off))))


DEVANAGARI = str.maketrans("०१२३४५६७८९", "0123456789")      # १२.५० is worked with as 12.50; what is written stays in the read itself
EXPR = re.compile(r"^\(?\s*(\d+(?:\.\d+)?)\s*\+\s*(\d+(?:\.\d+)?)\s*\)?\s*/\s*(\d)\s*$")
TIMES = re.compile(r"^\s*(\d+(?:\.\d+)?)(?:\s*[x×X*]\s*(\d+(?:\.\d+)?))+\s*$")


@lru_cache(200_000)
def clean(t: str | None) -> str:
    """The figure inside a read-out: tags, commas, units and rupee endings dropped. '' when there is no figure."""
    t = re.sub(r"<[^>]*>|[$\\]|\*\*|`", "", t or "").replace("×", "x").translate(DEVANAGARI)
    if "?" in t:                                              # Patram says a digit can't be seen: this look knows no figure
        return ""
    t = re.sub(r"(?i)\b(rs|inr)\b\.?|रु\.?|₹|@", " ", t).strip()
    m = EXPR.match(t)
    if m:
        return f"({m[1]}+{m[2]})/{m[3]}"
    if TIMES.match(t):
        return re.sub(r"\s*[xX*]\s*", "x", t)
    t = re.sub(r"(?<=\d),(?=\d)", "", t)
    t = re.sub(r"(?<=\d)\s*=\s*(\d\d)\s*$", r".\1", t)         # 586976=00 is how many clerks write 586976.00
    t = re.sub(r"(?<=\d)\s*/-\s*$", "", t)
    m = re.search(r"\d+(?:\s*[.:]\s*\d+)?|\.\d+", t)
    return re.sub(r"\s*[.:]\s*", ".", m[0]) if m else ""


MOST = Decimal(10) ** 11                                      # 10,000 crore. A longer row of digits is an account or order number, or two figures run together


def value(t: str) -> Decimal | None:
    m = EXPR.match(t)
    if m:
        return (Decimal(m[1]) + Decimal(m[2])) / Decimal(m[3]) if int(m[3]) else None
    if "x" in t:
        v = Decimal(1)
        for p in t.split("x"):
            if not re.fullmatch(r"\d+(\.\d+)?", p):
                return None
            v *= Decimal(p)
        return v if v < MOST else None
    if re.fullmatch(r"0\d{2,}", t):                             # 060 has lost its point somewhere; as 60 it could still "fit" a sum that lost its point too
        return None
    v = Decimal(t) if re.fullmatch(r"\d+(\.\d+)?|\.\d+", t) else None; return v if v is not None and v < MOST else None


def shape(t: str) -> str:
    return re.sub(r"\d", "d", t)


@dataclass
class Field:
    """What a box may say."""
    cands: list[Cand]
    none: float                                               # log probability that the truth is not in the list
    blank: bool = False                                       # nothing written there
    seen: int = 0                                             # how many reads
    texts: list[str] = field(default_factory=list)            # what they said, cleaned
    slip: float = .02                                         # chance that a read lost or added a digit
    empty: int = 0                                            # reads that saw a dash, or nothing

    @property
    def best(self) -> Cand | None:
        return max(self.cands, key=lambda c: c.lp, default=None)


@dataclass
class Ink:
    """The second witness: a tiny network that sees only strokes. score(texts) -> log probability of the ink given each text."""
    score: Callable[[list[str]], np.ndarray]
    best: list[str] = field(default_factory=list)


def digits_lp(reads: list[list[np.ndarray]], T: Tables) -> np.ndarray:
    """reads: per read, per digit, a weight over 0-9. -> log probability per digit, 10 values each."""
    n = len(reads[0])
    out = np.zeros((n, 10))
    for i in range(n):
        z = np.ones(10)
        for r in reads:
            z = z * (T.R @ r[i])
        e = T.S @ z
        out[i] = np.log(e / e.sum() + 1e-12)
    return out


def field_of(reads: list[Read], T: Tables | None = None, ink: Ink | None = None, keep: int = 16) -> Field:
    """All readings of one box -> candidates. `ink`: the ink network's score for any figure, and its own best figures."""
    T = T or Tables.default(); G: dict[str, list[tuple[str, list[np.ndarray]]]] = {}; blank = 0; n = 0
    for r in reads:
        t = clean(r.text); n += 1
        if value(t) is None:
            blank += 1; continue
        w = [np.eye(10)[int(c)] * .0 for c in t if c.isdecimal()]
        alts = [(t, 1.)] if not r.alts else [(clean(a), p) for a, p in r.alts]; mass = 0.
        for a, p in alts:
            if shape(a) == shape(t):
                mass += p
                for k, c in enumerate(c for c in a if c.isdecimal()):
                    w[k][int(c)] += p
        if mass <= 0:
            w = [np.eye(10)[int(c)] for c in t if c.isdecimal()]; mass = 1.
        G.setdefault(shape(t), []).append((t, [x / mass for x in w]))
    m = sum(len(v) for v in G.values())
    if not m:
        return Field([], 0. if n else math.log(.5), blank=bool(blank), seen=n)
    out: dict[str, float] = {}
    for s, L in G.items():
        D = digits_lp([w for _, w in L], T); base = (m - len(L)) * math.log(T.shape_slip) if len(G) > 1 else 0.
        base += min(blank, 2) * math.log(.1)
        beam = [(base, "")]
        k = 0
        for c in s:
            if c != "d":
                beam = [(p, t + c) for p, t in beam]; continue
            o = np.argsort(-D[k])[:5]; beam = sorted(((p + D[k][d], t + str(d)) for p, t in beam for d in o), reverse=True)[:keep]; k += 1
        for p, t in beam:
            out[t] = max(out.get(t, -99.), p)
    if ink is not None and out:
        lo = max(out.values()) - 12
        for t in ink.best:                                    # what the ink network sees counts as a candidate too, with what Patram's reads leave for it
            if t not in out and value(t) is not None:
                L = G.get(shape(t)); out[t] = max(lo, float(sum(digits_lp([w for _, w in L], T)[i][int(c)] for i, c in enumerate(c for c in t if c.isdecimal()))) + (m - len(L)) * math.log(T.shape_slip) if L else lo)
        k = list(out); v = np.asarray(ink.score(k), float); v = T.ink * (v - v.max()); out = {t: float(np.logaddexp(out[t] + x, out[t] - 9.)) for t, x in zip(k, v)}      # one bad look can't rule a figure out for good
    Z = np.logaddexp.reduce(list(out.values())); C = sorted((Cand(t, value(t), float(p - Z + math.log(1 - T.none))) for t, p in out.items() if value(t) is not None), key=lambda c: -c.lp)
    top = C[0].lp; return Field([c for c in C if c.lp > top - 14][:keep], math.log(T.none), seen=n, texts=[t for L in G.values() for t, _ in L], slip=T.shape_slip, empty=blank)


def density(units: int) -> float:
    """Probability of one exact figure when we know nothing but how long it is: 1 in 6 for its length, then all figures of that length alike."""
    n = max(1, len(str(abs(int(units))))); return 1 / 6 / (9 * 10 ** (n - 1))


def elsewhere(f: Field | None, t: str, units: int) -> float:
    """How well the reads of this box fit a figure that was read somewhere else (the same total, written again on the next page). Against the plain chance of that figure, like every other weight."""
    if f is None or not f.cands:
        return 1.                                             # nothing was read here, so nothing speaks against it
    d = re.sub(r"\D", "", t); w = .4 * math.exp(f.none)
    for r in f.texts:
        r = re.sub(r"\D", "", r)
        if len(r) == len(d) - 1 and any(d[:i] + d[i + 1:] == r for i in range(len(d))):      # one digit was not seen: 388594 read as 38894
            w = max(w, f.slip * .5 / (10 * len(d)) / density(units))
        elif len(r) == len(d) + 1 and any(r[:i] + r[i + 1:] == d for i in range(len(r))):
            w = max(w, f.slip * .5 / len(r) / density(units))
    return w


def one_off(units: int) -> list[int]:
    """All figures that differ from this one in one digit (same length)."""
    s = str(int(units)); return [int(s[:i] + d + s[i + 1:]) for i in range(len(s)) for d in "0123456789" if d != s[i] and not (i == 0 and d == "0" and len(s) > 1)]


def swapped(units: int) -> list[int]:
    """Two neighbouring digits changed places: 184 written as 148. The other common slip when a figure is copied."""
    s = str(int(units)); return sorted({int(s[:i] + s[i + 1] + s[i] + s[i + 2:]) for i in range(len(s) - 1) if s[i] != s[i + 1] and not (i == 0 and s[1] == "0")})
