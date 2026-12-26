"""The answer keys, checked by the papers' own arithmetic: quantity times rate gives the amount, and number times length times breadth times depth gives the contents.
usage: python results/city/products.py [-v]          -v also prints every product that does not come out
A figure that was typed wrong breaks the product it stands in, so this check asks nobody's opinion. Products with a nought in them say nothing and are left out. Where a road is measured from peg to peg, the breadth is the mean of the two ends: the second one stands beside it (c) or in the next row.
  exact      the result follows from the typed factors to its last digit, or to the rupee when it is a whole amount
  right      exact, or within the rounding of the typed factors: a quantity of 169.11 may stand for 169.106. A whole number is a count and stands for itself
  noticed    how sharp the check is. Every digit of every figure in a product that comes out is changed into each of the nine others, one at a time. This is the share of these mistakes after which a product comes out less well than before, or not at all"""
from __future__ import annotations
import json, re, sys
from decimal import Decimal as D
from pathlib import Path
KEYS = Path(__file__).resolve().parent / "keys"; SETS = ("first", "second", "third"); HALF = D("0.5")
MONEY = (("q", "r", "a"), ("u", "r", "v"), ("p", "r", "w"), ("g", "h", "k"))      # this bill, up to date, the bill before, the agreement. What the letters mean: score.py
EXACT, ROUNDED, NOT = 0, 1, 2


def figure(t: str) -> tuple[D, D] | None:
    """A typed figure and half a step of its last digit. "4x1" is a number of times written as a product."""
    t = t.replace(",", "")
    if m := re.fullmatch(r"(\d+(?:\.\d+)?)x(\d+(?:\.\d+)?)", t): return D(m[1]) * D(m[2]), D(0)
    return (D(t), D(1).scaleb(-len(t.partition(".")[2])) / 2) if re.fullmatch(r"\d+(\.\d+)?", t) else None


def products(row: dict[str, str]) -> list[tuple[str, ...]]:
    """The factors that stand in this row and, last, their result."""
    F = {k: figure(t) for k, t in row.items()}; size = tuple(k for k in "nlbd" if k in row)
    return [r for r in (*MONEY, *([(*size, "q")] if len(size) > 1 and "r" not in row else [])) if all(F.get(k) and F[k][0] for k in r)]


def comes_out(row: dict[str, str], r: tuple[str, ...], after: dict[str, str] = {}) -> int:
    F = {k: figure(row[k]) for k in r}; v, half = F[r[-1]]; money = r in MONEY; near = HALF if half == HALF or money and v == v.to_integral_value() else 2 * half; best = NOT; two = [figure(x["b" if x is after else "c"]) for x in (row, after) if "b" in r and ("b" if x is after else "c") in x]
    for b in (F.get("b"), *(((F["b"][0] + o[0]) / 2, (F["b"][1] + o[1]) / 2) for o in two if o)):
        p = low = high = D(1)
        for x, h in (b if k == "b" else F[k] for k in r[:-1]): h = h if h < HALF else D(0); p *= x; low *= max(x - h, D(0)); high *= x + h
        best = min(best, EXACT if abs(p - v) <= near else ROUNDED if low - near <= v <= high + near else NOT)
    return best


def rows():
    """Every typed row with the one below it."""
    for f in (f for s in SETS for f in sorted((KEYS / s).glob("*.b*.txt"))):
        R = [dict(w.split("=", 1) for w in l.split("#")[0].split() if "=" in w) for l in f.read_text().splitlines()[1:]]; R = [r for r in R if r]
        for row, after in zip(R, [*R[1:], {}]): yield f"{f.parent.name}/{f.name}", row, after


def count(verbose: bool = False) -> dict:
    n = dict(figures=0, products=0, exact=0, right=0, figures_in_a_right_product=0); changed = noticed = 0
    for name, row, after in rows():
        L = {r: comes_out(row, r, after) for r in products(row)}; good = {r: how for r, how in L.items() if how != NOT}; inside = {k for r in good for k in r}
        for k, x in zip(n, (sum(figure(t) is not None for t in row.values()), len(L), list(L.values()).count(EXACT), len(good), len(inside))): n[k] += x
        if verbose: [print(name, "x".join(r[:-1]), "=", r[-1], "|", *(f"{k}={t}" for k, t in row.items())) for r in L if r not in good]
        for k in inside:
            for i, c in enumerate(row[k]):
                for other in set("0123456789") - {c} if c.isdigit() else ():
                    new = row | {k: row[k][:i] + other + row[k][i + 1:]}; changed += 1; noticed += any(comes_out(new, r, after) > how for r, how in good.items() if k in r)
    return n | {"noticed": round(noticed / changed, 4)}


if __name__ == "__main__": print(json.dumps(count("-v" in sys.argv), indent=1))
