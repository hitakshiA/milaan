"""How one page was read, told from the saved readings: what was done to the picture, what our own cutting found, how often Patram looked, and what every look at a figure said.
Nothing is read again and nothing is decided here. It is the same data the solver works with, so what a person sees is what really happened."""
from __future__ import annotations
import re
from collections import Counter
from .engine import PageReads
from .types import Box, Look, Page, PageStory, Paper, Stage

VIEW = {"box": "alone in its box", "near": "closer", "wide": "with more around it", "sharp": "with more contrast", "words": "as words", "words2": "as words, larger", "line": "as one line", "large": "as one line, larger", "found": "where Patram points", "found near": "where Patram points, closer", "found wide": "where Patram points, with more around it"}
KIND = {"line": "a line outside the tables", "head": "a heading", "print": "a printed figure", "found": "a figure Patram pointed at", "led": "a line of the form", "across": "a line that runs over the columns", "rate": "as a rate", "fact": "where Patram points"}
BY = {"row_product": "by the multiplication in their row", "page_sum": "by the total at the end", "carry": "by the page before", "amount": "by quantity times price", "second_paper": "by a second paper", "in_words": "by the words beside them", "pdf_text": "from the text inside the PDF", "person": "by a person"}
MANY = lambda n, w, s=None: f"{n:,} {w if n == 1 else s or w + 's'}"


def _in(a: Box | dict, b: Box) -> float:
    """How much of the smaller of two boxes lies in the other."""
    a = a if isinstance(a, dict) else a.model_dump(); w, h = min(a["x1"], b.x1) - max(a["x0"], b.x0), min(a["y1"], b.y1) - max(a["y0"], b.y0); area = min((a["x1"] - a["x0"]) * (a["y1"] - a["y0"]), (b.x1 - b.x0) * (b.y1 - b.y0)); return w * h / area if w > 0 and h > 0 and area > 0 else 0.


def _said(t: str) -> str: return re.sub(r"\s+", " ", re.sub(r"<[^>]*>", " ", t)).strip()


def story(page: Page, reads: PageReads, papers: list[Paper], release: str = "") -> PageStory:
    R = [r for r in reads.reads if not r.get("copy")]; by = lambda *k: [r for r in R if r.get("kind") in k]; lay = next(iter(by("layout")), {}); G = lay.get("grids", []); S: list[Stage] = []; words = next((m for m in page.marks if m.get("kind") == "pdf_text"), None)
    def add(id: str, title: str, text: str, L=(), boxes=None) -> None:
        B = boxes if boxes is not None else list(dict.fromkeys(tuple(round(r["box"][k], 4) for k in ("x0", "y0", "x1", "y1")) for r in L if r.get("box")))
        S.append(Stage(id=id, title=title, text=text, looks=len(L), tokens=sum(r.get("tokens", 0) for r in L), seconds=round(max((r.get("seconds", 0) for r in L), default=0), 2), boxes=[list(b) for b in B]))

    turn = next((m["by"] for m in page.marks if m.get("kind") == "turned"), 0); mended = lay.get("mended"); slant = next((abs(m["by"]) for m in page.marks if m.get("kind") == "levelled"), 0)
    add("picture", "Picture", "; ".join(x for x in (f"photographed at a slant of {slant:.0f}°, turned level" if slant else "", f"turned by {turn}°, the one way Patram does not call upside down" if turn else "upright already", "cut at the fold, because the photo also shows the page beside it" if any(m.get("kind") == "part" and tuple(m["x"]) != (0., 1.) for m in page.marks) else "", "flattened", f"{mended} for finding the lines, because they were weak" if mended else "", page.quality_reason or "") if x).capitalize())
    if lay:
        n = Counter(m["kind"] for m in lay.get("marks", [])); found = [MANY(len(G), "table"), MANY(sum(len(g["rows"]) - g.get("head", 0) for g in G), "row")] if G else ["no table"]
        add("layout", "The table and the marks", ", ".join(found + [MANY(n[k], w, s) for k, w, s in (("stamp", "stamp", None), ("signature", "signature", None), ("tick", "tick", None), ("struck_out", "struck row", None)) if n[k]]))
    if P := by("page"):
        add("page", "A look at the whole page", "The PDF carries its own text" if words and not P[0].get("tokens") else "Patram reads everything once: words, headings, order", P, [])
    if L := by("line", "head"):
        add("lines", "Lines and headings", f"{MANY(len(by('line')), 'line')} outside the table and {MANY(len(by('head')), 'heading')}, each read alone", L)
    C = by("cell", "print", "found"); first = [r for r in C if r.get("view") in ("box", "words", None)]; more = [r for r in C if r not in first] + by("led", "across", "rate")
    if first:
        add("boxes", "Each number alone", f"Patram sees {MANY(len(first), 'box', 'boxes')}, one at a time, so it can't guess from the numbers around them", first)
    if L := by("strip", "half"):
        add("strips", "Each number in its row", "The same numbers again, now with their neighbours, as a second opinion", L)
    if more:
        add("closer", "A closer look", f"{MANY(len(more), 'more look')}, wherever two readings differ and at every total and price", more)
    if L := by("facts"):
        from .reader.facts import details
        n = len(details(L[0]["text"])[1]); add("details", "Labelled details", f"{MANY(n, 'detail')} asked for as a form, then each looked for on the paper", L + by("fact"), [tuple(round(r["box"][k], 4) for k in ("x0", "y0", "x1", "y1")) for r in by("written")])
    F = {f.id: f for p in papers for f in [*p.fields.values(), *(f for r in p.rows for f in r.figures.values())] if f.box and f.box.page_id == page.id}; ok = [f for f in F.values() if f.state.value == "accept"]; why = Counter(next((q.kind.value for q in f.proofs if q.kind.value != "alike"), "alike") for f in ok); same = why.pop("alike", 0)
    if F:
        add("proof", "The sums decide", f"{len(ok) - same} of {MANY(len(F), 'number')} are proved" + (": " + ", ".join(f"{n} {BY[k]}" for k, n in why.most_common(4)) if why else "") + (f". {MANY(same, 'typed one')} read the same every time, which counts for the table and the search but never for money" if same else ""))
    looks: dict[str, list[Look]] = {}; near = [r for r in R if r.get("box") and r.get("text") is not None and r.get("kind") in ("cell", "line", "print", "found", "led", "across", "rate", "fact")]
    for f in F.values():
        L = [r for r in near if _in(r["box"], f.box) > .6 and (r["box"]["y1"] - r["box"]["y0"]) < 3 * max(.004, f.box.y1 - f.box.y0)]
        if L:
            looks[f.id] = [Look(how=KIND.get(r["kind"]) or VIEW.get(r.get("view") or "", r.get("view") or "a look"), text=_said(r["text"])[:80] if f.state.value == "accept" else None, first=_said(r["first"])[:80] if r.get("first") and f.state.value == "accept" else None, sure=r.get("sure")) for r in L[:12]]
    return PageStory(page_id=page.id, release=reads.release, seconds=next((r["seconds"] for r in R if r.get("kind") == "time"), None), stages=S, tables=[{"x": g["x"], "rows": g["rows"], "head": g.get("head", 0), "slanted": bool(g.get("form"))} for g in G], marks=[m for m in lay.get("marks", []) if m.get("box")], looks=looks)
