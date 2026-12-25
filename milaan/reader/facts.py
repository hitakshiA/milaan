"""The labelled details of a printed paper: a work order, a lab report, a receipt, a letter nobody prepared for.

Tables have sums. "Date of testing: 03/01/2018" has none, so a detail is asked for in another way: Patram is told to name the details of the page and what they say, and may answer "unclear".
A model that fills in a form also tidies up: "Rs: 20.00 Lakhs", written by hand, came back as Rs 20,00,000.00 from one question and as 20.00.2018 from another. So every value is then looked for on the paper.
Three ways of asking stand side by side: the form, the reading of the whole page, and the line alone. What becomes of them is decided later (build/facts.py)."""
from __future__ import annotations
import json, re
from ..solve.figures import DEVANAGARI

UNCLEAR = re.compile(r"^\W*(unclear|illegible|not (?:readable|legible|clear)|can(?:no|')?t be read|i don'?t know)\W*$", re.I)
PAIR = re.compile(r'"label"\s*:\s*"((?:[^"\\]|\\.)*)"\s*,\s*"value"\s*:\s*(?:"((?:[^"\\]|\\.)*)"|(-?[\d.,]+))', re.S)


def words(t: str) -> list[str]:
    """What is compared: words and figures in small letters, without signs. "Rs.98,712.00" and "Rs 98712.00" are the same two."""
    t = re.sub(r"<[^>]*>", " ", t or "").translate(DEVANAGARI).lower(); t = re.sub(r"(?<=\d),(?=\d)", "", t); return re.findall(r"\d+(?:[./\-]\d+)*|[^\W\d_]+(?:[\u0900-\u097f]*)", t)


def details(text: str) -> tuple[str, list[tuple[str, str]]]:
    """What the paper calls itself, and its details: label, value. Also from an answer that was cut off in the middle."""
    def un(s: str) -> str:
        try: s = json.loads(f'"{s}"') if "\\" in s else s
        except ValueError: s = re.sub(r"\\[nrt]", " ", s).replace("\\", "")      # an escape that JSON does not know, or a line end in the middle of the text
        return re.sub(r"\s+", " ", s).strip()
    name = re.search(r'"document"\s*:\s*"((?:[^"\\]|\\.)*)"', text or ""); out: list[tuple[str, str]] = []; seen = set()
    for m in PAIR.finditer(text or ""):
        a, b = un(m[1]), un(m[2] if m[2] is not None else m[3]); k = (" ".join(words(a)), " ".join(words(b)))
        if a and b and k not in seen and len(a) < 120 and len(b) < 240:
            seen.add(k); out.append((a, b))
    return (un(name[1]) if name else ""), out[:40]


def has(value: str, text: str) -> float:
    """Share of the value's words that stand in this text, in their order. Figures count three times: they are what matters."""
    V, T = words(value), words(text); at = 0; got = all_ = 0.
    for w in V:
        k = 3. if w[0].isdigit() else 1.; all_ += k; i = next((i for i in range(at, len(T)) if T[i] == w), None)
        if i is not None:
            got += k; at = i + 1
    return got / all_ if all_ else 0.


def follows(label: str, value: str, page: str, gap: int = 3) -> bool:
    """In the reading of the whole page the value stands right behind its label. "3" stands on many lines; behind "No. of cubes tested" it stands once."""
    L, V, T = words(label), words(value), words(page); n = len(L)
    if not L or not V:
        return False
    for i in range(len(T) - n + 1):
        if T[i:i + n] == L or n > 3 and sum(a == b for a, b in zip(T[i:i + n], L)) >= .8 * n:
            if any(T[j:j + len(V)] == V for j in range(i + n, i + n + gap + 1)): return True
    return False


def beside(label: str, box: dict, lines: list[dict]) -> float:
    """How near a line stands to its label: 1 the label is in it, .8 the label is to its left, .5 the label is right above it, 0 none of these."""
    best = 0.
    for r in lines:
        if has(label, r["text"]) < .7: continue
        b = r["box"]
        if b == box: return 1.
        h = min(b["y1"] - b["y0"], box["y1"] - box["y0"]); over = min(b["y1"], box["y1"]) - max(b["y0"], box["y0"]); wide = min(b["x1"], box["x1"]) - max(b["x0"], box["x0"])
        if over > .4 * h and b["x0"] < box["x0"]: best = max(best, .8)
        elif wide > 0 and 0 <= box["y0"] - b["y0"] < 3.5 * (b["y1"] - b["y0"]): best = max(best, .5)
    return best


def lines_of(value: str, lines: list[dict], label: str = "") -> list[dict]:
    """The looks at single lines that show this value: one line, or for a long value the lines it runs over. Of several lines with the same value the one beside the label."""
    if not words(value) or not lines:
        return []
    full = [r for r in lines if has(value, r["text"]) > .99]
    if full:
        best = max(full, key=lambda r: beside(label, r["box"], lines)) if label else full[0]
        return [r for r in lines if r["box"] == best["box"] and has(value, r["text"]) > .5]
    best = max(lines, key=lambda r: has(value, r["text"]))
    V = set(words(value)); near = [r for r in lines if len(V & set(words(r["text"]))) >= 2 and len(V & set(words(r["text"]))) >= .5 * min(len(V), len(words(r["text"])))]
    if len(near) > 1 and has(value, " ".join(r["text"] for r in sorted(near, key=lambda r: (r["box"]["y0"], r["box"]["x0"])))) > .85:
        y0 = min(r["box"]["y0"] for r in near); y1 = max(r["box"]["y1"] for r in near)
        return near if y1 - y0 < .12 else []
    return [r for r in lines if r["box"] == best["box"]] if has(value, best["text"]) > .5 else []
