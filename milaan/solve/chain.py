"""Rows -> page total -> carried forward -> next page: every page of one item solved together, exactly.

A page is: brought forward (b) + rows = written total (t). The next page's b should be this page's t.
The sum over every combination of row readings is done with a Fourier transform on distances from the most likely reading, so a page of 30 doubtful rows costs well under a second.
The clerk may have slipped in the total or in the copying; those states compete with "we misread it". The total adds up what is WRITTEN in the quantity boxes, not the products.
"""
from __future__ import annotations
import math
from dataclasses import dataclass, field
import numpy as np
from scipy.fft import irfft, next_fast_len, rfft
from .figures import Field, density, elsewhere, one_off, swapped
from .rows import STATES, Mode, RowIn, Table, modes, table

TOTAL = {"ok": .86, "digit": .07, "row_missing": .03, "row_twice": .01, "unknown": .03}      # 6 of 42 real page totals did not add up
COPY = .02
NONE = -1                                                     # index for "a figure that no reading holds"


@dataclass
class Page:
    """The part of one page that belongs to one item."""
    id: str
    rows: list[RowIn]
    bf: Field | None = None                                   # None: there is no such box on the page
    total: Field | None = None
    dp: int = 2
    linked: bool = False                                      # the brought-forward figure should equal the total of the page before
    typed: bool = False                                       # made with a machine: quantities may have more places than are printed
    sizes: bool = False                                       # a page of measurements. Money may be rounded to whole rupees, a measured quantity may not


@dataclass
class RowOut:
    id: str
    p: dict[str, dict[str, float]]                            # box -> written text -> probability
    state: dict[str, float]                                   # clerk state -> probability
    inferred: float                                           # probability that the quantity is one no read ever said
    joint: list[tuple[dict[str, str], str, float]]            # best whole-row readings with clerk state


@dataclass
class PageOut:
    id: str
    rows: list[RowOut]
    bf: dict[str, float]
    total: dict[str, float]
    total_state: dict[str, float]
    copy_ok: float                                            # brought forward really equals the figure carried on the page before
    mode: tuple[Mode, float]
    all_rows: float                                           # probability that every best row reading is right at once
    best_sum: int = 0


def _vals(f: Field | None, dp: int) -> tuple[list[int], list[str], np.ndarray, float]:
    """Candidates of a sum box in whole units of the last place, their probabilities, and the share for none of them."""
    if f is None or not f.cands:
        return [], [], np.zeros(0), 1.
    top = f.cands[0].lp; C = [c for c in f.cands if c.lp > top - 12]
    return [int(round(float(c.value) * 10 ** dp)) for c in C], [c.text for c in C], np.exp([c.lp for c in C]), math.exp(f.none)


LONGEST = 17                                                  # the table of sums has at most 2^17 places


def _near(d: np.ndarray, N: int) -> np.ndarray:
    return np.ones(d.shape, bool) if N == 1 << LONGEST else np.abs(d) < N // 2


class _PageSolver:
    def __init__(self, page: Page, rate: float, memo: dict | None = None):
        self.page = page; self.rate = rate; self.wrong = min(.6, (1 - TOTAL["ok"]) * rate); k = self.wrong / (1 - TOTAL["ok"]); self.pt = {s: (1 - self.wrong if s == "ok" else v * k) for s, v in TOTAL.items()}
        self.b, self.bt, self.pb, self.nb = _vals(page.bf, page.dp); self.t, self.tt, self.pcf, self.nt = _vals(page.total, page.dp)
        self.pcf = np.array([p / density(t) for p, t in zip(self.pcf, self.t)])      # against the plain chance of that figure: a total that fits the rows by luck is rare
        self.pbl = np.array([p / density(b) for p, b in zip(self.pb, self.b)])
        if page.bf is None:
            self.b, self.bt, self.pb, self.nb = [0], [""], np.ones(1), 0.; self.pbl = self.pb
        col: dict[str, set[float]] = {}
        for r in page.rows:
            for n, f in r.fields.items():
                if n != "quantity" and f.best and f.best.lp > -1.5:
                    col.setdefault(n, set()).add(float(f.best.value))
        self.M: list[tuple[Mode, list[Table], float]] = []
        for m in modes(page.rows, page.dp, page.typed):
            T = [t for t in (table(r, page.dp, m, col, rate, memo=memo) for r in page.rows) if len(t.q)]; lp = m.lp + sum(t.lz for t in T)
            if self.M and len(T) == len(self.M[0][1]) and m.habit is None and all(len(a.q) == len(b.q) and (a.q == b.q).all() and np.allclose(a.lw, b.lw) for a, b in zip(T, self.M[0][1])):
                self.M[0] = (self.M[0][0], self.M[0][1], float(np.logaddexp(self.M[0][2], lp))); continue      # rounding makes no difference on this page
            self.M.append((m, T, lp))
        top = max(l for *_, l in self.M); self.M = [x for x in self.M if x[2] > top - 30]; self.top = top; self.S = [self._sums(T) for _, T, _ in self.M]

    def _sums(self, T: list[Table]):
        """Distribution of (sum of written quantities - sum of the most likely ones), and what is needed to leave one row out again."""
        ref = [int(t.q[t.lw.argmax()]) for t in T]; D = []
        for t, r in zip(T, ref):
            d = t.q - r; w = np.exp(t.lw); D.append((d, w))
        big = max([int(np.abs(d[w > 1e-7]).max()) for d, w in D if (w > 1e-7).any()] or [1]); need = 4 * big + 1024; N = 1 << int(np.clip(math.ceil(math.log2(need)), 12, LONGEST)); X = np.zeros((len(T), N))      # larger differences go round the end of the table: two sums then meet by luck once in N, and decide() adds the figures up again
        for i, (d, w) in enumerate(D):
            g = _near(d, N); np.add.at(X[i], d[g] % N, w[g])
        Fx = rfft(X, axis=1, workers=2) if len(T) else np.ones((0, N // 2 + 1), complex); s = irfft(Fx.prod(0), N) if len(T) else np.eye(1, N)[0]; s[s < 1e-15 * s.max()] = 0
        return ref, sum(ref), D, N, Fx, s

    def _points(self, k: int, need: np.ndarray, t: int | None, b: int) -> list[tuple[str, np.ndarray, float]]:
        """Which row sums explain total t with brought forward b, per clerk state: (state, sums, weight of each)."""
        ref = np.array(self.S[k][0], np.int64); o = [("ok", np.array([t - b]), self.pt["ok"])]
        x = one_off(t) if t > 0 else []
        if x:
            y = swapped(t); o.append(("digit", np.array(x) - b, self.pt["digit"] * (.75 if y else 1) / len(x)))
            if y:
                o.append(("digit", np.array(y) - b, self.pt["digit"] * .25 / len(y)))
        if len(ref):
            o.append(("row_missing", t - b + ref, self.pt["row_missing"] / len(ref))); o.append(("row_twice", t - b - ref, self.pt["row_twice"] / len(ref)))
        return o

    def matrix(self) -> list[np.ndarray]:
        """Per mode: weight of (rows, total) for every pair of brought forward and total readings. Last row/column = none of the readings."""
        out = []
        for k, (m, T, lp) in enumerate(self.M):
            ref, R0, D, N, Fx, s = self.S[k]; A = np.zeros((len(self.b) + 1, len(self.t) + 1)); w = math.exp(lp - self.top)
            for i, b in enumerate(self.b):
                for j, t in enumerate(self.t):
                    v = self.pt["unknown"] * density(t)
                    for _, x, p in self._points(k, None, t, b):
                        d = x - R0; g = _near(d, N); v += p * s[d[g] % N].sum()
                    A[i, j] = v * self.pcf[j]
                A[i, -1] = self.nt                            # a total nobody could read says nothing about the rows
            for j, t in enumerate(self.t):
                A[-1, j] = density(t) * self.pcf[j]
            A[-1, -1] = self.nt; out.append(A * w)
        return out

    def rows(self, W: list[np.ndarray]) -> tuple[list[RowOut], dict[str, float], float, int, tuple[Mode, float]]:
        """W: per mode, posterior weight of every (b, t) pair BEFORE the page's own matrix is applied (what the other pages say, times the readings of b)."""
        P = self.page; acc: dict[str, dict] = {r.id: {"p": {}, "s": np.zeros(6), "inf": 0., "j": {}} for r in P.rows}; st = {s: 0. for s in TOTAL}; tot = 0.; best = None; md = []
        for k, (m, T, lp) in enumerate(self.M):
            ref, R0, D, N, Fx, s = self.S[k]; w = math.exp(lp - self.top); E = np.zeros(N); flat = 0.
            for i in range(len(self.b) + 1):
                for j in range(len(self.t) + 1):
                    c = W[k][i, j] * w * (self.pcf[j] if j < len(self.t) else self.nt)
                    if c <= 0:
                        continue
                    if i == len(self.b) or j == len(self.t):
                        flat += c * (density(self.t[j]) if j < len(self.t) else 1.); continue
                    t, b = self.t[j], self.b[i]; flat += c * self.pt["unknown"] * density(t); st["unknown"] += c * self.pt["unknown"] * density(t)
                    for n, x, p in self._points(k, None, t, b):
                        d = x - R0; g = _near(d, N); np.add.at(E, d[g] % N, c * p); st[n] += c * p * s[d[g] % N].sum()
            Z = float((s * E).sum()) + flat * float(s.sum())
            if Z <= 0:
                continue
            tot += Z; md.append((Z, m)); FE = rfft(E); one = np.ones((1, Fx.shape[1]), complex); pre = np.concatenate([one, np.cumprod(Fx[:-1], 0)]) if len(T) else one; suf = np.concatenate([np.cumprod(Fx[:0:-1], 0)[::-1], one]) if len(T) > 1 else one; lb = 0.; sb = 0
            for i, t in enumerate(T):
                C = irfft(np.conj(pre[i] * suf[i]) * FE, N); d = D[i][0]; g = _near(d, N); x = np.where(g, np.maximum(C[d % N], 0), 0) + flat; x = x * D[i][1]; z = x.sum()
                if z <= 0:
                    continue
                x = x / z * Z; a = acc[t.row.id]; a["s"] += x @ t.st; a["inf"] += float(x[t.inferred].sum()); o = np.argsort(-x)
                for q in o[:60]:
                    if x[q] < 1e-9 * Z:
                        break
                    r = {n: t.row.fields[n].cands[t.tup[q][j]].text for j, n in enumerate(t.names)}; r["quantity"] = f"{abs(int(t.q[q])) / 10 ** P.dp:.{P.dp}f}"
                    for n, v in r.items():
                        e = a["p"].setdefault(n, {}); e[v] = e.get(v, 0.) + float(x[q])
                    u = int(t.st[q].argmax()); key = (tuple(sorted(r.items())), STATES[u]); a["j"][key] = a["j"].get(key, 0.) + float(x[q])
                b = o[0]; lb += math.log(D[i][1][b] + 1e-300); sb += int(t.q[b])
            dd = sb - R0; v = math.exp(lb) * ((E[dd % N] if _near(np.array([dd]), N)[0] else 0.) + flat)
            if best is None or Z > best[0]:
                best = (Z, v, sb)
        out = []
        for r in P.rows:
            a = acc[r.id]; z = tot or 1.; j = sorted(a["j"].items(), key=lambda x: -x[1])[:6]
            out.append(RowOut(r.id, {n: {v: p / z for v, p in sorted(e.items(), key=lambda x: -x[1])[:8]} for n, e in a["p"].items()}, dict(zip(STATES, (a["s"] / z).tolist())), a["inf"] / z, [(dict(k[0]), k[1], p / z) for k, p in j]))
        zs = sum(st.values()) or 1.; md.sort(key=lambda x: -x[0]); return out, {k: v / zs for k, v in st.items()}, (best[1] / tot if best else 0.), (best[2] if best else 0), ((md[0][1], md[0][0] / tot) if md else (Mode(), 0.))


def _link(tv: list[int], bv: list[int], copy: float) -> np.ndarray:
    """P(brought forward on the next page is written so | carried forward on this page is written so). Last index: a figure no reading holds."""
    L = np.zeros((len(tv) + 1, len(bv) + 1))
    for i, t in enumerate(tv):
        near = set(one_off(t)) if t > 0 else set(); sw = set(swapped(t)) if t > 0 else set()
        for j, b in enumerate(bv):
            L[i, j] = (1 - copy) * (b == t) + copy * (.6 / max(1, len(near)) * (b in near) + .3 / max(1, len(sw)) * (b in sw) + .1 * density(b))
        L[i, -1] = 1.
    for j, b in enumerate(bv):
        L[-1, j] = density(b)
    L[-1, -1] = 1.
    return L


def _share(a: _PageSolver, b: _PageSolver) -> None:
    """The figure carried forward and the one brought forward are written twice. What was read at one end is considered at the other, with little weight if a reading there says something else."""
    tv, bv = list(a.t), list(b.b)
    for v, x in zip(bv, b.bt):
        if v not in a.t and a.page.total is not None:
            a.t.append(v); a.tt.append(x); a.pcf = np.append(a.pcf, elsewhere(a.page.total, x, v))
    for v, x in zip(tv, a.tt):
        if v not in b.b and b.page.bf is not None:
            b.b.append(v); b.bt.append(x); w = elsewhere(b.page.bf, x, v); b.pbl = np.append(b.pbl, w); b.pb = np.append(b.pb, w * density(v))


def solve(pages: list[Page], rate: float = 1., memo: dict | None = None) -> list[PageOut]:
    """Pages of one item, in order. rate: how common clerk slips are compared with our counts (see accept.py). memo: the same dict for the same pages with another rate."""
    S = [_PageSolver(p, rate, memo) for p in pages]
    for k in range(1, len(S)):
        if pages[k].linked:
            _share(S[k - 1], S[k])
    M = [s.matrix() for s in S]; copy = min(.3, COPY * rate); n = len(S); A: list[np.ndarray] = []; L: list[np.ndarray | None] = []
    for k, s in enumerate(S):                                 # forward: what the pages before say about this page's brought-forward figure
        e = np.append(s.pbl if k and pages[k].linked else s.pb, s.nb)
        if k and pages[k].linked:
            K = _link(S[k - 1].t, s.b, copy); L.append(K); a = (A[k - 1] @ sum(M[k - 1])) @ K; a = a / a.max() * e
        else:
            L.append(None); a = e
        A.append(a / a.max())
    B = [None] * n
    for k in range(n - 1, -1, -1):                            # backward: what the pages after say about this page's total
        if k + 1 < n and pages[k + 1].linked:
            s = S[k + 1]; e = np.append(s.pbl, s.nb); b = L[k + 1] @ (e * (sum(M[k + 1]) @ B[k + 1])); B[k] = b / b.max()
        else:
            B[k] = np.ones(len(S[k].t) + 1)
    out = []
    for k, s in enumerate(S):
        F = A[k][:, None] * sum(M[k]) * B[k][None]; F /= F.sum(); W = np.outer(A[k], B[k]); r, st, allr, bs, md = s.rows([W] * len(s.M)); pb = F.sum(1); pt = F.sum(0); same = 1.
        if L[k] is not None:                                  # copied right?
            e = np.append(s.pbl, s.nb); f = A[k - 1] @ sum(M[k - 1]); g = e * (sum(M[k]) @ B[k]); J = f[:, None] * L[k] * g[None]; J /= J.sum(); same = float(sum(J[i, j] for i, t in enumerate(S[k - 1].t) for j, b in enumerate(s.b) if t == b))
        none = lambda f: "" if f is None else "?"
        out.append(PageOut(s.page.id, r, {**{t: float(p) for t, p in zip(s.bt, pb)}, "?": float(pb[-1])} if s.page.bf else {}, {**{t: float(p) for t, p in zip(s.tt, pt)}, "?": float(pt[-1])} if s.page.total else {}, st, same, md, allr, bs))
    return out
