"""One row of a measurement book: number x length x breadth x depth = quantity.
Every box keeps its own written figure. The row can be right, or wrong in one of the ways clerks go wrong; each way has a small prior chance, shared out over the number of ways it can happen."""
from __future__ import annotations
import math
from dataclasses import dataclass, field
import numpy as np
from .figures import Cand, Field, density, one_off

STATES = ("ok", "left_out", "wrong_factor", "factor_digit", "result_digit", "unknown")
SLIP = .03                                                    # 6 of 277 real rows
SHARE = {"left_out": .15, "wrong_factor": .30, "factor_digit": .10, "result_digit": .40, "unknown": .05}
FACTORS = ("number", "length", "breadth", "depth")


@dataclass
class RowIn:
    id: str
    fields: dict[str, Field]                                  # number, length, breadth, depth, quantity; a box with nothing written is left out
    sign: int = 1                                             # -1 for a deduction


@dataclass
class Mode:
    """What one clerk does on a whole page: how halves are rounded, and one wrong size used on every row."""
    cut: int = 0                                              # what happens to the places that are not written: 0 rounded, 1 cut off, 2 always up to the next one
    habit: tuple[str, float] | None = None                    # ("depth", 0.10): every row was multiplied with 0.10
    lp: float = 0.
    kept: bool = False                                        # a typed bill that keeps more places of the quantity than it prints: 353.1356 shows as 353.14


@dataclass
class Table:
    """All readings of one row that are worth keeping, with their weight per clerk state."""
    row: RowIn
    names: list[str]
    q: np.ndarray                                             # quantity, whole units of the last place
    tup: np.ndarray                                           # index of the reading of each factor
    lw: np.ndarray                                            # log weight, all states together
    st: np.ndarray                                            # weight per state, rows sum to 1
    inferred: np.ndarray                                      # quantity that no read said
    lz: float = 0.


HALF = .00501                                                 # half of the last place a typed quantity shows
FULL = .25                                                    # on such a bill, the share of lines whose quantity had no more places than are printed: 789.00 pieces, 31.20 sqm


def room(prod, qty, dp: int):
    """How far an amount may be from printed quantity x rate, in units of its last place, when places of the quantity were kept but not printed."""
    qty = np.asarray(qty, float); return HALF * np.asarray(prod, float) / np.where(qty > 0, qty, 1) * 10 ** dp + .5 + 1e-6


def units(x: np.ndarray, dp: int, cut: int) -> np.ndarray:
    return np.floor(np.asarray(x, float) * 10 ** dp + (.5 + 1e-6, 1e-6, 1 - 1e-6)[cut]).astype(np.int64)


def differ(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    """In how many digits two arrays of figures differ (right aligned)."""
    a, b = np.broadcast_arrays(a, b); a, b = a.copy(), b.copy(); n = np.zeros(a.shape, int)
    while (a > 0).any() or (b > 0).any():
        n += a % 10 != b % 10; a //= 10; b //= 10
    return n


def table(row: RowIn, dp: int, mode: Mode, column: dict[str, set[float]], rate: float = 1., keep: int = 64) -> Table:
    """`column`: sizes seen elsewhere in the same column of the page. `rate`: clerk slips this many times as common, used to test how much an answer leans on that guess."""
    names = [n for n in FACTORS if n in row.fields and row.fields[n].cands]; Q = row.fields.get("quantity"); slip = min(.5, SLIP * rate); P = {s: slip * w for s, w in SHARE.items()}; ok = 1 - slip
    F = [np.array([float(c.value) for c in row.fields[n].cands[:8]]) for n in names]; LF = [np.array([c.lp for c in row.fields[n].cands[:8]]) for n in names]
    if names:
        ix = np.stack([g.ravel() for g in np.meshgrid(*[np.arange(len(f)) for f in F], indexing="ij")], 1); lt = sum(LF[j][ix[:, j]] for j in range(len(F))); o = np.argsort(-lt)[:400]; ix, lt = ix[o], lt[o]; V = np.stack([F[j][ix[:, j]] for j in range(len(F))], 1)
    else:
        ix = np.zeros((1, 0), int); lt = np.zeros(1); V = np.zeros((1, 0))
    qc = [(int(round(float(c.value) * 10 ** dp)), c.lp, False) for c in (Q.cands if Q else [])]; prod = V.prod(1) if names else None; none = Q.none if Q and Q.cands else 0.
    use = V.copy()
    if mode.habit and mode.habit[0] in names:
        use[:, names.index(mode.habit[0])] = mode.habit[1]
    imp = units(use.prod(1), dp, mode.cut) if names else None
    known = {q for q, _, _ in qc}
    if names:                                                 # quantities nobody read but the sizes call for
        for q in dict.fromkeys(int(v) for v in imp[:6]):
            if q not in known:
                near = qc and differ(np.array([q]), np.array([qc[0][0]]))[0] == 1; qc.append((q, none + math.log(.6 / 40 if near else max(.2 * density(q), 1e-12)), True)); known.add(q)
    if qc:
        for q in one_off(qc[0][0]):                           # one digit away from the best reading: lets a page total point at it
            if q not in known:
                qc.append((q, none + math.log(.6 / 40), True)); known.add(q)
    if not qc:
        return Table(row, names, np.zeros(0, np.int64), np.zeros((0, len(names)), int), np.zeros(0), np.zeros((0, 6)), np.zeros(0, bool))
    q = np.array([a for a, _, _ in qc], np.int64); inf = np.array([c for *_, c in qc]); T, K = len(lt), len(q); W = np.zeros((T, K, 6)); den = np.array([density(v) for v in q])
    lq = np.array([b for _, b, _ in qc]) - np.log(den)        # the sizes now say how likely a quantity is, so the plain chance of seeing it is taken out: agreeing by luck is rare and must count
    if names:
        W[..., 0] = ok * (imp[:, None] == q[None])
        if mode.kept and names[0] == "number" and len(names) > 1:      # every amount inside the room is as likely as the next, so a wide room proves little
            p = V.prod(1); w = room(p, V[:, 0], dp); W[..., 0] = ok * (FULL * (imp[:, None] == q[None]) + (1 - FULL) * (np.abs(p[:, None] * 10 ** dp - q[None]) <= w[:, None]) / (2 * w + 1)[:, None])      # but a line that comes out to the paisa hardly does so by chance
        full = V.prod(1)
        J = [j for j in range(len(names))]
        if len(names) > 1:
            H = np.zeros((T, K)); m = 0
            for j in J:
                live = V[:, j] != 1; m += 1
                with np.errstate(divide="ignore", invalid="ignore"):
                    a = np.where(V[:, j] > 0, full / np.where(V[:, j] > 0, V[:, j], 1), -1)
                H += (units(a, dp, mode.cut)[:, None] == q[None]) & live[:, None]
            W[..., 1] = P["left_out"] * H / m
            H = np.zeros((T, K)); m = 0
            for j in J:
                rest = np.where(V[:, j] > 0, full / np.where(V[:, j] > 0, V[:, j], 1), 0)
                for w in sorted(column.get(names[j], set()))[:14]:
                    m += 1; H += (units(rest * w, dp, mode.cut)[:, None] == q[None]) & (np.abs(V[:, j] - w) > 1e-9)[:, None]
            if m:
                W[..., 2] = P["wrong_factor"] * H / m
        H = np.zeros((T, K))
        for j in J:                                           # one digit of a size misread by the clerk when multiplying
            rest = np.where(V[:, j] > 0, full / np.where(V[:, j] > 0, V[:, j], 1), 0); x = np.round(q[None] / 10 ** dp / np.where(rest > 0, rest, 1)[:, None] * 1000).astype(np.int64); y = np.round(V[:, j] * 1000).astype(np.int64)
            x2 = np.round(x / 10).astype(np.int64) * 10       # sizes mostly have two places
            for z in (x, x2) if (y % 10 != 0).any() else (x2,):
                H = np.maximum(H, ((rest > 0)[:, None] & (differ(z, y[:, None]) == 1) & (units(rest[:, None] * z / 1000, dp, mode.cut) == q[None])) / (len(J) * 27.))
        W[..., 3] = P["factor_digit"] * H
        n = np.array([max(1, len(str(v))) for v in imp]); W[..., 4] = P["result_digit"] * (differ(imp[:, None], q[None]) == 1) / (9. * n[:, None]); W[..., 5] = P["unknown"] * den[None]
    else:
        W[..., 5] = den[None]                                 # nothing to multiply: the reading stands alone
    s = W.sum(2)
    with np.errstate(divide="ignore"):
        lw = lt[:, None] + lq[None] + np.log(s)
    a, b = np.unravel_index(np.argsort(-lw, axis=None)[:4000], lw.shape); L = lw[a, b]; g = np.isfinite(L) & (L > L[0] - 30); a, b, L = a[g], b[g], L[g]
    if len(L) > keep:                                         # keep the best few of every quantity, so no quantity is lost
        seen: dict[int, int] = {}; pick = []
        for i, v in enumerate(q[b]):
            if seen.get(v, 0) < 4 or i < keep:
                pick.append(i); seen[v] = seen.get(v, 0) + 1
        a, b, L = a[pick], b[pick], L[pick]
    z = float(np.logaddexp.reduce(L)); return Table(row, names, q[b] * row.sign, ix[a], L - z, W[a, b] / s[a, b][:, None], inf[b], z)


def modes(rows: list[RowIn], dp: int, typed: bool = False) -> list[Mode]:
    """The usual two, plus any size that would explain three or more rows at once. Real case: depth 0.07 written, 0.10 used, six rows, all ticked by the checker."""
    out = [Mode(0, None, math.log(.85 * .96)), Mode(1, None, math.log(.15 * .96))] + ([Mode(2, None, math.log(.1))] if typed and dp == 0 else []); hit: dict[tuple[str, float], int] = {}; good = 0
    for r in rows:
        b = {n: float(f.best.value) for n, f in r.fields.items() if f.best}; q = b.pop("quantity", None)
        if q is None or len(b) < 2:
            continue
        p = math.prod(b.values())
        if p > 0 and abs(p - q) <= 1.01 * 10 ** -dp:
            good += 1; continue
        for n, v in b.items():
            if v <= 0 or v == 1 and n == "number":
                continue
            rest = p / v; k = q / rest if rest else 0
            for d in (2, 3):
                kk = round(k, d)
                if 0 < kk < 100 and kk != v and abs(rest * kk - q) <= 1.01 * 10 ** -dp:
                    hit[n, kk] = hit.get((n, kk), 0) + 1; break
    if typed:                                                 # rows that miss by less than the places not printed can explain, and hardly any that miss by more
        near = far = 0
        for r in rows:
            b = {n: float(f.best.value) for n, f in r.fields.items() if f.best}; q = b.pop("quantity", None)
            if q and len(b) > 1 and "number" in b and (p := math.prod(b.values())) > 0 and abs(p - q) > 1.01 * 10 ** -dp:
                w = float(room(p, b["number"], dp)) / 10 ** dp; near += abs(p - q) <= w; far += abs(p - q) > w
        if near > 1 and near > 2 * far:
            out.append(Mode(0, None, math.log(.2), True))
    h = [k for k, c in hit.items() if c >= 3 and c >= good]
    return out + [Mode(c, k, math.log(.04 / (2 * len(h)))) for k in h for c in (0, 1)]
