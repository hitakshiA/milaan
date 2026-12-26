"""Pages and their readings -> papers. The one entry point of this folder."""
from __future__ import annotations
import re
from decimal import Decimal
from ..types import Figure, Paper, PaperKind as K, Page, Proof, ProofKind, Row, State
from ..engine import PersonAnswer
from ..links import norm_item
from .aside import aside
from .prove import Solver, row, two_papers
from .trace import headings, trace
from .units import units_seen
from .alike import alike
from .by_hand import by_hand
from .closing import closing
from .facts import facts
from .pens import pens
from .rings import rings
from .two import join, told
from .rows import Draft, book, clauses, lists, spoken_to_machine
from . import form, priced
from .piles import piles
from .sort import NUMBER, Group, group, leaves
from .view import Spot, View, cut_off, view_of, norm
from ..solve.figures import clean, value

HEADER = {                                                    # which labelled values each kind of paper keeps
    K.AGREEMENT: ("agreement_no", "date", "total"), K.MEASUREMENT_BOOK: ("book_no",), K.INVOICE: ("invoice_no", "date", "taxable", "cgst", "sgst", "igst", "total"),
    K.TEST_REPORT: ("report_no", "date", "invoice_no"), K.LAST_BILL: ("bill_no", "agreement_no", "date", "total", "security_deposit", "income_tax", "labour_cess", "net_payable"),
    K.RATE_CONTRACT: ("contract_no", "date"), K.LORRY_RECEIPT: ("lr_no", "date", "vehicle_no", "from", "to", "goods", "number", "weight"), K.FREIGHT_BILL: ("bill_no", "date", "total"), K.OTHER: (),
}
HEADER[K.RUNNING_BILL] = HEADER[K.LAST_BILL]


def _fields(g: Group, sums: dict[str, tuple[Spot, str]]) -> dict[str, tuple[str, Spot]]:
    """Name -> (figure id, looks). Totals inside a table win over a label found elsewhere."""
    out = {}
    for n in HEADER[g.kind]:
        if n in sums:
            out[n] = (f"{sums[n][1]}.f.{n}", sums[n][0])
        elif n in g.fields and g.fields[n].text:
            out[n] = (f"{g.where[n].page.id}.f.{n}", g.fields[n])
    if g.kind == K.INVOICE:
        for v in g.views:
            s = Spot([{"view": "page", "text": v.text, "candidates": []}]).part(r"length of each[^\d]{0,12}(\d+(?:\.\d+)?)")
            if s.looks and "pipe_length" not in out:
                out["pipe_length"] = (f"{v.page.id}.f.pipe_length", s)
    if g.kind in (K.RUNNING_BILL, K.LAST_BILL):
        out |= _memo(g, out)
    if g.kind == K.TEST_REPORT:
        for v in g.views:
            m = re.search(r"pipe numbers?\s*[:\-]?\s*(\d{3,6})\s*(?:to|-)\s*(\d{3,6})", v.text, re.I)
            if m:
                for n, x in (("pipe_from_no", m[1]), ("pipe_to_no", m[2])):
                    out.setdefault(n, (f"{v.page.id}.f.{n}", Spot([{"view": "page", "text": x, "candidates": []}], next((l.spot.box for l in v.lines if x in l.text), None))))
    return out


MEMO = [("net_payable", r"net\s*(pay\w*|amount)?"), ("income_tax", r"i\W{0,2}\s?t|income tax|94|1\.?t"), ("labour_cess", r"l\W{0,2}\s?c|labour cess"), ("welfare_fund", r"[clk]\W{0,2}\s?b\W{0,2}\s?f"), ("royalty", r"ro?y\w*|ray"), ("security_deposit", r"f\W{0,2}\s?s\W{0,2}\s?d|s\W{0,2}\s?d"), ("deductions_total", r"t\W{0,2}\s?d|total deductions?")]
LESSER = ("income_tax", "labour_cess", "welfare_fund", "royalty", "security_deposit")


def _memo(g: Group, have: dict[str, tuple[str, Spot]]) -> dict[str, tuple[str, Spot]]:
    """The money slip a clerk writes across a printed certificate: "IT 19013=00, LC 19013=00 ... T.D 153992=00, Net 1747296=00". The first figure is the bill."""
    for v in g.views:
        t = re.sub(r"<[^>]*>", " ", v.whole); H = [(re.sub(r"\s+", " ", m[1]).strip(" .:-"), re.sub(r"\s", "", m[2])) for m in re.finditer(r"((?:(?:[A-Za-z0-9][A-Za-z.]{0,10}|94)\s){0,2})\s*(\d[\d,]{2,10}\s*=\s*\d\d)\b", t)]
        if len(H) < 4:
            continue
        out: dict[str, tuple[str, Spot]] = {}; bill = value(clean(have["total"][1].text)) if "total" in have else None

        def spot(x: str) -> Spot:
            w = value(clean(x)); L = [l for l in v.lines if (y := re.findall(r"\d[\d,]*\s*=\s*\d\d|\d{4,}", l.text)) and any(value(clean(z)) == w for z in y)]; return Spot([{"view": "page", "text": x, "candidates": []}] + [{"view": q["view"], "text": m[0], "candidates": []} for l in L[:1] for q in l.spot.looks if (m := re.search(r"\d[\d,]*\s*=\s*\d\d", q["text"]))], L[0].spot.box if L else None)
        for a, x in H:
            n = next((n for n, p in MEMO if re.search(rf"(?:^|\s)(?:{p})$", a, re.I)), None)
            if n and n not in out:
                out[n] = (f"{v.page.id}.f.{n}", spot(x))
            elif n is None and "total" not in out and (bill is None or value(clean(x)) == bill):
                out["total"] = (f"{v.page.id}.f.total", spot(x))
        if "net_payable" in out and len([n for n in out if n in LESSER]) >= 2:
            if "total" in have:                               # the abstract has its own total: this one is a second place that says it
                out.pop("total", None)
            return out
    return {}


def _receipt(g: Group, rows: list[Draft], F: dict[str, tuple[str, Spot]], units: dict[str, str]) -> list[Draft]:
    """A lorry receipt has one line of goods: it becomes fields of the paper."""
    if len(rows) != 1:
        return rows
    d = rows[0]
    for n in ("number", "weight"):
        if n in d.figs:
            F[n] = (f"{d.id}.{n}", d.figs[n])
            if n in d.units:
                units[n] = d.units[n]
    if d.words and "goods" not in F:
        F["goods"] = (f"{d.id}.goods", Spot([{"view": "words", "text": d.words, "candidates": []}], d.box))
    return []


def _sums(sv: Solver, g: Group, rows: list[Draft], F: dict[str, tuple[str, Spot]]) -> None:
    """Every sum this kind of paper holds."""
    if g.kind in (K.AGREEMENT, K.INVOICE):
        sv.amounts([d for d in rows if d.kind in ("rate_line", "invoice_line")], "quantity", F.get("taxable") if g.kind == K.INVOICE else F.get("total"))
    elif g.kind == K.FREIGHT_BILL:
        sv.amounts([d for d in rows if d.kind == "bill_line"], "weight", F.get("total"))
    elif g.kind in (K.RUNNING_BILL, K.LAST_BILL):
        L = [d for d in rows if d.kind == "bill_line"]; sv.amounts(L, "qty_this_bill" if any("qty_this_bill" in d.figs for d in L) else "quantity", F.get("total")); _ladder(sv, rows)
        if any({"qty_agreement", "agreed_amount"} <= set(d.figs) for d in L):
            sv.amounts([d for d in L if {"qty_agreement", "agreed_amount"} <= set(d.figs) and {"rate", "agreed_rate"} & set(d.figs)], "qty_agreement", None, "agreed_amount", "agreed_rate")
        if any({"qty_upto_date", "upto_amount"} <= set(d.figs) for d in L):
            sv.amounts([d for d in L if {"qty_upto_date", "rate", "upto_amount"} <= set(d.figs)], "qty_upto_date", None, "upto_amount")
        for d in L:
            if {"qty_last_bill", "qty_this_bill", "qty_upto_date"} <= set(d.figs):
                sv.sum([(f"{d.id}.{n}", d.figs[n], 1) for n in ("qty_last_bill", "qty_this_bill")], (f"{d.id}.qty_upto_date", d.figs["qty_upto_date"]))
    elif g.kind == K.TEST_REPORT:
        for d in rows:
            if {"load", "strength"} <= set(d.figs):
                sv.cube(d)
    base = F.get("taxable") if g.kind == K.INVOICE else F.get("total")
    if base:
        for n in ("cgst", "sgst", "igst", "security_deposit", "income_tax", "labour_cess"):
            m = re.search(r"(\d+(?:\.\d+)?)\s*%", g.labels.get(n, ""))
            if n in F and m:
                sv.share(m[1], base, F[n])
        if g.kind == K.INVOICE and "total" in F:
            sv.sum([(*F[n], 1) for n in ("taxable", "cgst", "sgst", "igst") if n in F], F["total"])
        if g.kind in (K.RUNNING_BILL, K.LAST_BILL) and "net_payable" in F:
            sv.sum([(*base, 1)] + [(*F[n], -1) for n in LESSER if n in F], F["net_payable"])
            if "deductions_total" in F:
                sv.sum([(*F[n], 1) for n in LESSER if n in F], F["deductions_total"]); sv.sum([(*base, 1), (*F["deductions_total"], -1)], F["net_payable"])


def _foots(rows: list[Draft], F: dict[str, tuple[str, Spot]]) -> None:
    """The first total under the lines is what the work comes to. What is added below it, and the last total, stay lines of their own."""
    first = next((i for i, d in enumerate(rows) if d.kind in ("bill_line", "rate_line")), len(rows)); T = [d for d in rows[first:] if d.kind == "total" and "total" in d.figs]
    if T:
        d = T[0]; F["total"] = (f"{d.id}.total", d.figs["total"])
        if len(T) > 1:
            F["grand_total"] = (f"{T[-1].id}.total", T[-1].figs["total"])


def _ladder(sv: Solver, rows: list[Draft]) -> None:
    """Total of the lines, plus what is added in per cent, less what is taken off, makes the next total."""
    last: Draft | None = None; parts: list[Draft] = []
    for d in rows[next((i for i, d in enumerate(rows) if d.kind == "bill_line"), len(rows)):]:
        if d.kind in ("added", "taken_off"):
            parts.append(d)
            m = re.search(r"(\d+(?:\.\d+)?)\s*%", d.words)
            if last is not None and m:
                sv.share(m[1], (f"{last.id}.total", last.figs["total"]), (f"{d.id}.amount", d.figs["amount"]))
        elif d.kind == "total" and "total" in d.figs:
            if last is not None and parts:
                sv.sum([(f"{last.id}.total", last.figs["total"], 1)] + [(f"{p.id}.amount", p.figs["amount"], -1 if p.kind == "taken_off" else 1) for p in parts], (f"{d.id}.total", d.figs["total"]))
            elif last is not None:                            # the same total written twice
                pass
            last, parts = d, []


def _from_file(papers: list[Paper], views: dict[str, View]) -> None:
    """A PDF that carries its figures as computer text: when that text and what Patram reads from the picture are the same, the figure is proved."""
    from ..solve.figures import clean, value
    for p in papers:
        for f in [*p.fields.values(), *(f for r in p.rows for f in r.figures.values())]:
            v = views.get(f.box.page_id) if f.box else None
            if v is None or not v.words or not f.text or f.read_by == "person":
                continue
            t = v.from_file(f.box)
            if t and (norm(t) == norm(f.text) or f.value is not None and value(clean(t)) == f.value):
                f.proofs.append(Proof(kind=ProofKind.PDF_TEXT, text=f"the file itself holds {f.text} as computer text")); f.state = State.ACCEPT; f.blocker = None; f.read_by = "pdf"


def assemble(project_id: str, pack: str, pages: list[Page], reads: list, answers: list[PersonAnswer]) -> list[Paper]:
    """From the readings to the papers. Where a second reader has read the pages too (its looks carry the mark "copy"), each reader proves its own figures first, and then the two are laid over each other."""
    L = [r.reads for r in reads]
    if not any(x.get("copy") for r in L for x in r):
        return _papers(project_id, pages, {r.page_id: r.reads for r in reads}, answers)
    one, two = (_papers(project_id, [p.model_copy(deep=True) for p in pages] if c else pages, {r.page_id: [x for x in r.reads if bool(x.get("copy")) == c] for r in reads}, told(answers, c)) for c in (False, True))
    out = join(one, two); once(out); closing(out); rings(out); return out


def once(papers: list[Paper]) -> None:
    """The total of a bill stands in its row and at the head of the paper under one id. It is one figure, so whatever a later step finds out about it holds in both places."""
    for p in papers:
        R = {f.id: f for r in p.rows for f in r.figures.values()}
        for k, f in p.fields.items(): p.fields[k] = R.get(f.id, f)


def _papers(project_id: str, pages: list[Page], R: dict[str, list[dict]], answers: list[PersonAnswer]) -> list[Paper]:
    pages, shut = aside(project_id, pages); A = {a.figure_id: a for a in sorted(answers, key=lambda a: a.at)}; views = piles([view_of(p, R.get(p.id, [])) for p in pages]); out: list[Paper] = []; priced.lead(views); G = group(views); listed = {id(g): lists(g) if g.again is None else ([], {}) for g in G if g.kind != K.MEASUREMENT_BOOK}; known = _items(G, listed); told = {i: a.text for i, a in A.items() if a.text and i.endswith(".item_no")}
    for g in G:
        sv = Solver(A); units: dict[str, str] = {}
        if g.kind == K.MEASUREMENT_BOOK:
            F = _fields(g, {})
            if form.is_form(g.views):
                mine, price = _numbers_of(g, G, listed, known); g.views = form.in_order(g.views, mine, price); g.pages = leaves(g.views); rows, segs, B = form.book(g.views, mine, price); by_hand(rows, segs, told); sv.book(segs); _across(sv, B)
            else:
                rows, segs = book(g, known, told); by_hand(rows, segs, told); sv.book(segs)
        else:
            rows, sums = listed[id(g)]; F = _fields(g, sums)
            if g.kind in (K.RUNNING_BILL, K.LAST_BILL, K.AGREEMENT):
                _foots(rows, F)
            if g.kind == K.LORRY_RECEIPT:
                rows = _receipt(g, rows, F, units)
            _sums(sv, g, rows, F)
            if g.kind in (K.AGREEMENT, K.RATE_CONTRACT):
                rows = [c for v in g.views for c in clauses(v)] + rows
        rows += [d for v in g.views for d in spoken_to_machine(v)]; first = min(v.page.id for v in g.views); pid = f"{first}.p"; order = {v.page.id: i for i, v in enumerate(g.views)}; n: dict[str, int] = {}; done: list[Row] = []
        for d in sorted(rows, key=lambda d: order[d.page_id]):
            n[d.page_id] = n.get(d.page_id, 0) + 1; done.append(row(sv, d, pid, n[d.page_id]))
        fields = {k: sv.figure(fid, k, s, units.get(k)) for k, (fid, s) in F.items()}; no = fields.get(NUMBER.get(g.kind, ""))
        number = f"MB {no.text}" if no and g.kind == K.MEASUREMENT_BOOK else no.text if no else g.number
        out.append(Paper(id=pid, project_id=project_id, kind=g.kind, title=g.title, number=number, date=fields["date"].text if "date" in fields else None, party=g.party, page_ids=[v.page.id for v in g.views], page_numbers=g.pages, fields=fields, rows=done, cut_pages=[v.page.id for v in g.views if cut_off(v)] if g.kind == K.MEASUREMENT_BOOK else []))
    once(out); _from_file(out, {v.page.id: v for v in views}); _nothing_billed(out); two_papers(out); _units(out); units_seen(out, R); trace(out, R); headings(out, R); alike(out, R); facts(out, R); pens(out, R); closing(out); rings(out); return out + shut


def _nothing_billed(papers: list[Paper]) -> None:
    """Items that were not carried out stand in the bill with 0.00. When the other lines already make the whole total, nothing is left for these."""
    for p in papers:
        total = p.fields.get("total")
        if p.kind not in (K.RUNNING_BILL, K.LAST_BILL) or total is None or not total.proofs or total.state != State.ACCEPT:
            continue
        L = [r for r in p.rows if r.kind == "bill_line" and "amount" in r.figures]; done = [r for r in L if (a := r.figures["amount"]).state == State.ACCEPT and a.proofs]; rest = [r for r in L if r not in done]
        if not rest or len(done) < 2 or any(r.figures["amount"].value != 0 for r in rest) or any(r.kind == "bill_line" and "amount" not in r.figures for r in p.rows) or sum(Decimal(r.figures["amount"].value) for r in done) != Decimal(total.value):
            continue
        for r in rest:
            for n, f in r.figures.items():
                if n in ("amount", "qty_this_bill", "quantity", "qty_upto_date", "upto_amount") and f.value == 0:
                    f.state = State.ACCEPT; f.blocker = None; f.proofs.append(Proof(kind=ProofKind.PAGE_SUM if n in ("amount", "upto_amount") else ProofKind.ROW_PRODUCT, text=f"the other {len(done)} lines already make the whole total of {total.text}, so nothing is billed here"))


def _numbers_of(g: Group, G: list[Group], listed: dict, known: dict[str, list[str]]) -> tuple[dict[str, list[str]], dict]:
    """Bill and agreement can number the same work differently: item 59 of the bill is item 60 of the agreement. The book follows one of them, and its own headings, number and words together, say which."""
    rates = _rates(G, listed); bills = [x for x in G if x.kind == K.RUNNING_BILL]
    if not bills or not any(x.kind == K.AGREEMENT for x in G):
        return known, rates
    theirs = _items(bills, listed); both = [i for i in theirs if i in known]; apart = [i for i in both if max((form._like(a, b) for a in theirs[i] for b in known[i]), default=0.) < .3]
    if len(apart) < 2 or len(apart) < .1 * len(both):
        return known, rates
    prices = _rates(G, listed, K.RUNNING_BILL); a, b = form.fit(g.views, known, rates), form.fit(g.views, theirs, prices)
    return (theirs, prices) if b > a + .5 else (known, rates)


def _rates(G: list[Group], listed: dict, kind: K = K.AGREEMENT) -> dict:
    """Item number -> agreed rate. Only used to tell which figure of the book is the rate, never to change one."""
    return {norm_item(d.item): x for g in G if g.kind == kind for d in listed[id(g)][0] if d.item and "rate" in d.figs and (x := value(clean(d.figs["rate"].text))) is not None}


def _across(sv: Solver, B: list) -> None:
    """Sums that go across the lines of one item: total less deductions, and quantity x rate = amount."""
    T = []
    for b in B:
        S = {c: d for c, d in reversed(b.sums)}; f = lambda d, n: (f"{d.id}.{n}", d.figs[n])
        if {"gross", "deductions", "net"} <= S.keys():
            sv.sum([(*f(S["gross"], "total"), 1), (*f(S["deductions"], "total"), -1)], f(S["net"], "total"))
        last = next((d for _, d in b.sums if d.kind == "total"), None) or b.paid; n = "total" if last is not None and "total" in last.figs else "quantity"
        if last is not None and n in last.figs and last.figs[n].looks and b.rate and b.amount:
            T.append((f(last, n), f(b.rate, "rate"), f(b.amount, "amount")))
    sv.across(T)


def _items(G: list[Group], listed: dict) -> dict[str, list[str]]:
    """Item number -> its words, from the agreement; from the bills only where no agreement is in the file."""
    for kinds in ((K.AGREEMENT,), (K.LAST_BILL, K.RUNNING_BILL)):
        out: dict[str, list[str]] = {}
        for g in G:
            for d in listed[id(g)][0] if g.kind in kinds else []:
                if d.item and d.words and d.kind in ("rate_line", "bill_line"):
                    out.setdefault(norm_item(d.item), []).append(d.words)
        if out:
            return out
    return {}


def _units(papers: list[Paper]) -> None:
    """A book page often leaves the unit out. The agreement says it for the item."""
    U: dict[str, str] = {}
    for p in papers:
        if p.kind in (K.AGREEMENT, K.RUNNING_BILL):
            for r in p.rows:
                u = next((f.unit for f in r.figures.values() if f.unit), None)
                if r.item_no and u:
                    U.setdefault(norm_item(r.item_no), u)
    for p in papers:
        if p.kind == K.MEASUREMENT_BOOK:
            for r in p.rows:
                for n, f in r.figures.items():
                    if n in ("quantity", "total", "carried_forward", "brought_forward") and not f.unit and r.item_no:
                        f.unit = U.get(norm_item(r.item_no))
