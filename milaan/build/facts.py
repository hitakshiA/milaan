"""The labelled details of a paper, each with its status.

A detail stands in no sum, so nothing can prove it the way a figure of a bill is proved. It is accepted only when Patram says the same in three separate ways (the form, the reading of the whole page, the line alone), the value stands behind its own label in two of them, the writing is typed, and the look at the line is certain.
Anything written by hand waits for a person. "Unclear" is an answer too: such a detail says "can't read" and shows no guess. How often this rule is wrong is measured (docs/RESULTS.md)."""
from __future__ import annotations
import re
from ..reader.facts import UNCLEAR, beside, details, follows, has, lines_of, words
from ..solve.figures import clean, value
from ..types import Box, Candidate, Figure, Paper, PaperKind as K, Proof, ProofKind, State
from .alike import TYPED
from .trace import _on

SURE = .9                                                     # how certain the look at the line has to be, as one chance for the whole line
LINES = ("line", "cell", "print", "fact")
NAME = re.compile(r"[^\W\d_]{2,}|[\u0900-\u097f]{2,}")       # "a" and "7" number the lines of a printed form: what follows is the form's own text, not a detail somebody filled in


def slug(label: str) -> str:
    return re.sub(r"[^\w\u0900-\u097f]+", "_", label.lower()).strip("_")[:60]


def fact(page_id: str, label: str, said: str, reads: list[dict]) -> Figure:
    f = Figure(id=f"{page_id}.d.{slug(label)}", field=slug(label)); page = next((r["text"] for r in reads if r["kind"] == "page"), "")
    if UNCLEAR.match(said):
        f.state = State.CANNOT_READ; f.blocker = "Patram says it can't be read"; return f
    R = [r for r in reads if r["kind"] in LINES and r["finish"] != "error" and (r["kind"] != "fact" or r.get("said") == said)]; L = lines_of(said, R, label); f.text = said; f.value = value(clean(said)) if re.fullmatch(r"(?:rs\.?\s*)?[\d,]+(?:\.\d+)?", said.strip(), re.I) else None
    if not L:
        f.blocker = "no line of the page shows it"; return f
    B = [r["box"] for r in L]; f.box = Box(page_id=page_id, x0=min(b["x0"] for b in B), y0=min(b["y0"] for b in B), x1=max(b["x1"] for b in B), y1=max(b["y1"] for b in B)); one = all(b == B[0] for b in B)
    lean = [r["lean"] for r in reads if r["kind"] == "written" and any(_on(Box(**r["box"]), Box(**b)) > .5 for b in B)]; hand = not lean or max(lean) > TYPED
    line = all(has(said, r["text"]) > .99 for r in L) if one else has(said, " ".join(r["text"] for r in sorted(L, key=lambda r: (r["box"]["y0"], r["box"]["x0"])))) > .99
    sure = min(r["candidates"][0]["p"] if r.get("candidates") else r.get("sure") or 0. for r in L); whole = follows(label, said, page); tied = any(beside(label, b, R) for b in B)
    if whole and line and tied and not hand and sure >= SURE:
        f.state = State.ACCEPT; f.proofs = [Proof(kind=ProofKind.ALIKE, text="typed, and the form, the page and the line alone all say the same")]; return f
    f.candidates = [Candidate(text=t, p=round(p, 3)) for t, p in dict([(re.sub(r"<[^>]*>", " ", r["text"]).strip()[:120], r.get("sure") or 0.) for r in L]).items()][:4]
    f.blocker = "the looks at it differ" if not (has(said, page) > .99 and line) else "it is not clear that this belongs to the label" if not (whole and tied) else "written by hand, and no sum covers it" if hand else "the look at the line is not certain enough"; return f


UNREAD = re.compile(r"\bunclear\b|<[^>]*>|!\[[^\]]*\]\([^)]*\)", re.I)                    # what the reader writes when there is nothing to write


def _writing(reads: list[dict]) -> bool:
    """Is there any writing on this page? Of an empty page or a photo of something else Patram gives a picture and a description of it, in words that stand nowhere on the paper."""
    said = lambda r: UNREAD.sub(" ", str(r.get("text") or "")); page = [r for r in reads if r["kind"] == "page"]
    if any(re.search(r"\w{2}", said(r)) for r in reads if r["kind"] in LINES + ("strip",)): return True
    if any(re.search(r"\w{2}", UNREAD.sub(" ", t)) for r in reads if r["kind"] == "facts" for n, D in [details(r["text"])] for t in (n or "", *(v for _, v in D))): return True
    return not page or any(re.search(r"\w{2}", said(r)) and not str(r["text"]).lstrip().startswith("<img") for r in page)


def facts(papers: list[Paper], reads: dict[str, list[dict]]) -> None:
    for p in papers:
        if p.kind in (K.MEASUREMENT_BOOK, K.LORRY_RECEIPT):
            continue
        if p.kind == K.OTHER and not any(_writing(reads.get(i, [])) for i in p.page_ids):
            p.title = "No writing on this page" if len(p.page_ids) == 1 else "No writing on these pages"; continue
        have = {t for f in p.fields.values() if len(t := " ".join(words(f.text or ""))) > 5}      # what a stage before this one found needs no second line
        for page in p.page_ids:
            r = next((r for r in reads.get(page, []) if r["kind"] == "facts"), None)
            if r is None:
                continue
            name, D = details(r["text"])
            if p.kind == K.OTHER and page == p.page_ids[0] and name and not UNCLEAR.match(name) and len(name) < 70 and re.fullmatch(r"(?i)other|paper|document|page.*|", p.title or ""):
                p.title = name[:1].upper() + name[1:].lower() if name.isupper() else name
            for label, said in D:
                k = slug(label); t = " ".join(words(said))
                if not k or t in have or not NAME.search(label):
                    continue
                f = fact(page, label, said, reads[page]); twins = [n for n in p.fields if re.fullmatch(re.escape(k) + r"(_\d+)?", n)]; same = next((n for n in twins if " ".join(words(p.fields[n].text or "")) == t), None)
                if same:                                             # five lab reports in one file: the same customer on every page is said once, the density of each sample is not
                    if f.state == State.ACCEPT != p.fields[same].state: p.fields[same] = f
                else:
                    if twins: f.id += f"_{len(twins) + 1}"
                    p.fields[k if not twins else f"{k}_{len(twins) + 1}"] = f
