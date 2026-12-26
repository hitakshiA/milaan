"""Do the texts say what was counted? Every sentence with a result in it stands in claims.txt as a pattern, with the name of the number where the number goes. Here they are compared with numbers.json.
usage: python results/claims.py               says which sentences are missing or carry another number; exit code 1 if there is one
       python results/claims.py write         puts the counted numbers into the texts
       python results/claims.py left FILE     the lines of a text with a number in it that no pattern covers

In claims.txt a line without a space in front names a text, the lines below it are its patterns. {name:format} stands for a number:
  name     a name in numbers.json, or several with * / - + between them (with spaces around the sign); name#1 is the second value of a list; low(a / b) and high(a / b) are the ends of the 95 % interval of a share (Wilson)
  format   p0 p1 p2 percent, n whole number, d the same without commas, inr rupees grouped the Indian way, f0 f1 f2 decimals, s1 percentage points with their sign, crore1 lakh1 rupees in crores and lakhs"""
from __future__ import annotations
import json, math, re, sys
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path
HERE = Path(__file__).resolve().parent; ROOT = HERE.parent
NUMBER = r"[+\-−]?\d+(?:[.,]\d+)*"; HOLE = re.compile(r"\{([^{}:]+):(\w+)\}")


def wilson(a: float, n: float, z: float = 1.959964) -> tuple[float, float]:
    p = a / n; m = (p + z * z / 2 / n) / (1 + z * z / n); d = z * math.sqrt(p * (1 - p) / n + z * z / 4 / n / n) / (1 + z * z / n); return max(0., m - d), min(1., m + d)


def value(x: str, N: dict) -> float:
    x = x.strip()
    if m := re.fullmatch(r"(low|high)\((.+?) / (.+)\)", x): return wilson(value(m[2], N), value(m[3], N))[m[1] == "high"]
    for sign in (" + ", " - "):
        if sign in x: a, b = x.rsplit(sign, 1); return value(a, N) + value(b, N) * (1 if sign == " + " else -1)
    if " / " in x: a, b = x.rsplit(" / ", 1); return value(a, N) / value(b, N)
    if " * " in x: a, b = x.rsplit(" * ", 1); return value(a, N) * value(b, N)
    if re.fullmatch(r"\d+(\.\d+)?", x): return float(x)
    k, _, i = x.partition("#")
    if k not in N: raise KeyError(k)
    return float(N[k][int(i)] if i else N[k])


def said(v: float, how: str) -> str:
    kind, places = re.fullmatch(r"([a-z]+)(\d?)", how).groups(); by = {"p": 100, "s": 100, "crore": 1e-7, "lakh": 1e-5}.get(kind, 1); d = Decimal(repr(round(v * by, 9))).quantize(Decimal(1).scaleb(-int(places or 0)), ROUND_HALF_UP); t = f"{d:,}"
    if kind == "inr": a, b = str(abs(int(d)))[:-3], str(abs(int(d)))[-3:]; t = ("-" if d < 0 else "") + (re.sub(r"(?<=\d)(?=(\d\d)+$)", ",", a) + "," + b if a else b)
    return ("+" if d > 0 else "") + t if kind == "s" else t.replace(",", "") if kind == "d" else t


def patterns(f: Path = HERE / "claims.txt") -> list[tuple[Path, str]]:
    out: list[tuple[Path, str]] = []; at = None
    for l in f.read_text().splitlines():
        if not l.strip() or l.startswith("#"): continue
        if not l[0].isspace(): at = ROOT / l.strip()
        else: out.append((at, l.strip()))
    return out


def regex(p: str) -> re.Pattern:
    """The pattern with any number in its holes. Line breaks count as spaces, because the texts are wrapped."""
    out = ""; end = 0; words = lambda t: re.sub(r"(?:\\?\s)+", lambda _: r"\\s+", re.escape(t)).replace(r"\\s+", r"\s+")
    for m in HOLE.finditer(p): out += words(p[end:m.start()]) + f"({NUMBER})"; end = m.end()
    return re.compile(out + words(p[end:]))


def check(write: bool = False, N: dict | None = None, P: list | None = None) -> list[str]:
    """The sentences that say something else than N, the numbers of a run. A name that is not in N is said: it is never looked up in the published numbers. Without N the published numbers are meant."""
    N = json.loads((HERE / "numbers.json").read_text()) if N is None else N; bad = []; T: dict[Path, str] = {}
    for f, p in P if P is not None else patterns():
        if not f.exists(): bad.append(f"{f.name}: this text is not here"); continue
        t = T.setdefault(f, f.read_text())
        try: want = [said(value(a, N), b) for a, b in HOLE.findall(p)]
        except KeyError as e: bad.append(f"{f.name}: no number is called {e} in: {p}"); continue
        M = list(regex(p).finditer(t))
        if not M: bad.append(f"{f.name}: this sentence is not in the text: {p}"); continue
        for m in reversed(M):
            got = list(m.groups())
            if [g.replace("−", "-") for g in got] == want: continue
            bad.append(f"{f.name}: {' '.join(m[0].split())}\n     counted: {', '.join(f'{g} -> {w}' for g, w in zip(got, want) if g.replace('−', '-') != w)}")
            if write:
                for i in range(len(got), 0, -1): t = t[:m.start(i)] + (want[i - 1].replace("-", "−") if "−" in m[i] else want[i - 1]) + t[m.end(i):]
        T[f] = t
    if write:
        for f, t in T.items():
            if t != f.read_text(): f.write_text(t)
    return bad


def left(f: Path) -> list[str]:
    t = f.read_text(); had = [False] * (len(t) + 1)
    for g, p in patterns():
        if g.resolve() == f.resolve():
            for m in regex(p).finditer(t): had[m.start():m.end()] = [True] * (m.end() - m.start())
    L = {t.count("\n", 0, m.start()) for m in re.finditer(r"(?<![\w./-])\d[\d.,]*(?![\w/-])", t) if not had[m.start()]}; return [f"{i + 1}: {t.splitlines()[i].strip()[:220]}" for i in sorted(L)]


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["left"] and len(a) == 2: print("\n".join(left(Path(a[1])))); sys.exit()
    if a not in ([], ["write"]): raise SystemExit(__doc__)
    bad = check(bool(a)); print("\n".join(bad) or "Every sentence says what was counted."); print(f"\n{len(patterns())} sentences, {len(bad)} {'changed or missing' if a else 'not as counted'}"); sys.exit(1 if bad and not a else 0)
