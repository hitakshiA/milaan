"""Which question first? The one whose answer is expected to settle the most rupees.

    gain = rupees that hang on the open figures now - rupees expected to hang on them after the answer
The expected value runs over the likely readings of that figure. One figure can sit in several checks of one line (a row, a page, the book total).
That is the same money, so a line counts its best check once.
"""
from __future__ import annotations
from collections import defaultdict
from decimal import Decimal
from ..engine import CheckOut
from ..types import Figure, Paper, PaperKind, Question, Result, Row
from .base import Finding, read
from .judge import Op
from .num import half_up
from .run import analyse
from .settings import DEFAULT, Settings


def _crop(figure_id: str, pad: str) -> str:
    return f"/api/figures/{figure_id}/crop?pad={pad}"


def questions(papers: list[Paper], out: CheckOut | None = None, settings: Settings = DEFAULT) -> list[Question]:
    pack = "freight" if any(p.kind == PaperKind.FREIGHT_BILL for p in papers) else "construction"
    ctx, findings = analyse(pack, papers, settings)
    # Only what check() left open. A caller may pass an older result with lines already decided.
    decided = {l.id for l in out.lines if l.decision} if out else set()
    gain: dict[str, dict[str, float]] = defaultdict(dict)      # figure -> line -> rupees
    risk: dict[str, dict[str, float]] = defaultdict(dict)
    settles: dict[str, float] = defaultdict(float)
    figure: dict[str, Figure] = {}
    for f in findings:
        if not f.judge or f.result not in (Result.ASK, Result.HOLD) or not f.verdict.open or f.line and f.line.row.id in decided:
            continue
        line = f.line.row.id if f.line else "bill"
        for n in f.verdict.open:
            x = f.judge.ops[n].fig
            if x is None:
                continue
            g, s = f.judge.gain(n)
            figure[x.id] = x
            gain[x.id][line] = max(gain[x.id].get(line, 0.0), g)
            risk[x.id][line] = max(risk[x.id].get(line, 0.0), f.verdict.risk)
            settles[x.id] = max(settles[x.id], s)
    row_of: dict[str, tuple[Paper, Row]] = {x.id: (p, r) for p in ctx.all for r in p.rows for x in r.figures.values()}

    def place(i: str) -> list[str]:
        if i in row_of:
            p, r = row_of[i]; row = ctx.where(r).split(", ")           # "row 5, page 42"
            return [f"{p.title}, {row[-1]}", *row[:-1]]
        return [next((p.title for p in ctx.all if any(x.id == i for x in p.fields.values())), ""), figure[i].field.replace("_", " ")]

    worth = {l.id: float(l.claimed_amount) for l in out.lines if l.claimed_amount is not None} if out else {}; whole = sum(worth.values())
    hang = lambda by: min(sum(min(v, worth.get(k, v)) for k, v in by.items()), whole or float("inf"))      # one wrong digit can multiply an amount by ten; more than is claimed can't be paid

    def ask(i: str) -> str:
        x = figure[i]; r = row_of[i][1] if i in row_of else None
        if x.field == "item_no":
            return "Which item number stands in this heading?"
        if x.box is None:
            return f"What does the paper say for \u201c{x.field.replace('_', ' ')}\u201d?"      # no place is known: the whole page is shown
        if x.box.x1 - x.box.x0 < .3 or r is None:
            return "What is written in this box?"
        return f"What {x.field.replace('_', ' ')} is written in this row?" if r.kind == "measurement" or not r.description else f"Which figure stands at \u201c{r.description[:60]}\u201d?"      # no place of its own is known: the whole row is shown

    def pictures(i: str) -> dict[str, str]:
        if figure[i].box is not None:
            return {"crop_url": _crop(i, "0.005"), "context_url": _crop(i, "0.08")}
        p = row_of[i][0] if i in row_of else next(p for p in ctx.all if any(x.id == i for x in p.fields.values())); g = row_of[i][1].page_id if i in row_of else max((g for g in p.page_ids if i.startswith(g)), key=len, default=p.page_ids[0]); u = f"/api/pages/{g}/image?w=1600"
        return {"crop_url": u, "context_url": u}

    found: list[tuple[float, float, str, Question]] = []
    asked: set[str] = set()
    # One page question instead of many: the same size, the same two or three likely readings, on several rows of one page.
    groups: dict[tuple, list[str]] = defaultdict(list)
    for i, x in figure.items():
        if i in row_of and row_of[i][1].kind == "measurement" and x.field in ("breadth", "depth", "length", "number", "height", "width"):
            r = read(Op(x, ""), settings)
            if 2 <= len(r.options) <= 3 and not r.loose:
                texts = tuple(sorted({c.text.strip() for c in x.candidates if c.p >= settings.likely_p}))
                groups[(row_of[i][1].page_id, x.field, texts)].append(i)
    for (page, field, texts), ids in sorted(groups.items()):
        if len(ids) < settings.page_question_rows or len(texts) > 3:
            continue
        by_line: dict[str, float] = defaultdict(float)
        for i in ids:
            for line, g in gain[i].items():
                by_line[line] += g
        together: dict[str, float] = defaultdict(float)
        for i in ids:
            for line, v in risk[i].items():
                together[line] += v
        total, hangs = hang(by_line), hang(together)
        first = max(ids, key=lambda i: (sum(gain[i].values()), i))
        p = row_of[first][0]
        asked |= set(ids)
        found.append((total, hangs, first, Question(
            id=f"page:{page}:{field}:{first}", figure_id=first, crop_url=_crop(first, "0.005"), context_url=f"/api/pages/{page}/image?w=1600",
            text=f"On {ctx.page(p, page)}, {len(ids)} rows have the same doubt. Is the {field} {' or '.join(texts)}?", rupees=half_up(Decimal(str(hangs))), settles=len(ids), options=list(texts), applies_to=[first, *sorted(set(ids) - {first})], where=place(first)[0])))
    for i, x in figure.items():
        if i in asked:
            continue
        total, hangs = hang(gain[i]), hang(risk[i])
        found.append((total, hangs, i, Question(id=f"figure:{i}", figure_id=i, **pictures(i), text=ask(i),
                                                rupees=half_up(Decimal(str(hangs))), settles=max(1, round(settles[i])), where=", ".join(place(i)))))
    found.sort(key=lambda q: (-round(q[0], 2), -round(q[1], 2), q[2]))
    return [q for _, _, _, q in found]


def page_question_figures(papers: list[Paper], question_id: str, settings: Settings = DEFAULT) -> list[str]:
    """The figures one page question stands for, so the server can store the answer for each."""
    kind, _, rest = question_id.partition(":")
    if kind != "page":
        return [rest]
    for p in papers:
        for r in p.rows:
            for x in r.figures.values():
                if question_id == f"page:{r.page_id}:{x.field}:{x.id}":
                    same = {c.text.strip() for c in x.candidates if c.p >= settings.likely_p}
                    return [y.id for q in p.rows if q.page_id == r.page_id and q.kind == "measurement" for y in q.figures.values()
                            if y.field == x.field and not read(Op(y, ""), settings).proven and {c.text.strip() for c in y.candidates if c.p >= settings.likely_p} == same]
    return []
