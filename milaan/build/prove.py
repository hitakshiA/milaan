"""Proofs. A figure is accepted because the paper's own sums, or a second paper, say so; never because the model was sure."""
from __future__ import annotations
import hashlib, math, pickle, re, threading
from collections import OrderedDict, defaultdict
from dataclasses import dataclass, field, replace
from datetime import date, timedelta
from decimal import Decimal
from ..solve.accept import CUT, Decision, Finding, decide
from ..solve.chain import Page
from ..solve.figures import Cand, Field, Read, clean, field_of, value
from ..solve.rows import RowIn
from ..types import Candidate, ClerkSlip, Figure, Paper, PaperKind as K, Proof, ProofKind, Row, State
from ..engine import PersonAnswer
from .rows import Draft, Seg
from .view import Spot, norm, tidy

KIND = {"row_product": ProofKind.ROW_PRODUCT, "page_sum": ProofKind.PAGE_SUM, "carry": ProofKind.CARRY, "amount": ProofKind.AMOUNT}
WORDS = {"date", "test_date", "invoice_no", "lr_no", "vehicle_no", "from", "to", "agreement_no", "bill_no", "report_no", "contract_no", "goods", "book_no", "page_no", "origin", "destination"}      # not solved as numbers

PLACES = {"from", "to", "origin", "destination"}


@dataclass
class Settled:
    """What the sums say about one figure, from every sum it takes part in."""
    decisions: list[Decision] = field(default_factory=list)
    findings: list[Finding] = field(default_factory=list)


SIZED = {"number", "length", "breadth", "breadth_1", "breadth_2", "depth", "quantity"}
_DONE: OrderedDict[str, bytes] = OrderedDict()                # sums already solved: after one answer only the sums that hold this figure are solved again
_LOCK = threading.Lock()


def _decided(pages: list[Page]) -> list:
    k = hashlib.sha256(repr(pages).encode()).hexdigest()
    with _LOCK:
        b = _DONE.get(k)
        if b is not None:
            _DONE.move_to_end(k)
    if b is None:
        b = pickle.dumps(decide(pages))
        with _LOCK:
            _DONE[k] = b
            while len(_DONE) > 4000:
                _DONE.popitem(last=False)
    return pickle.loads(b)


def _step(dp: int) -> Decimal:
    return Decimal(1).scaleb(-dp)


def _blunt(F: dict[tuple[str, str], Decision], unit: Decimal) -> None:
    """12.20 x 4389.4 = 53551 and 12.20 x 4389.46 = 53551: an amount in whole rupees fits both. A product proves a figure only when the next figure up or down would give another product."""
    for (row, box), d in list(F.items()):
        o = F.get((row, {"length": "number", "number": "length"}.get(box, "")))
        if o is None or d.state != "accept" or d.text is None or o.text is None or (v := value(o.text)) is None:
            continue
        step = Decimal("0.01") if box == "length" else _step(len(d.text.split(".")[1]) if "." in d.text else 0)
        if abs(v) * step < unit:
            d.state = "review"; d.proof = []; d.blocker = f"the amount is written in {'whole rupees' if unit == 1 else 'rupees and paise'}, and the last digit of this figure does not change it"


class Solver:
    """Collects decisions per figure id, so that one figure can be proved by several sums."""

    def __init__(self, answers: dict[str, PersonAnswer]):
        self.answers = answers; self.of: dict[str, Settled] = defaultdict(Settled); self.adds: set[str] = set()

    def field(self, fid: str, s: Spot) -> Field:
        a = self.answers.get(fid)
        if a is not None and a.text is not None and (v := value(clean(a.text))) is not None:
            return Field([Cand(clean(a.text), v, math.log(.998))], math.log(.002), seen=1, texts=[clean(a.text)])
        return field_of([Read(tidy(l["text"]), l["view"], [(c["text"], c["p"]) for c in l.get("candidates") or []]) for l in s.looks if l["view"] != "pdf"])

    def run(self, pages: list[Page], names: dict[tuple[str, str], str], proof=lambda kind, text, d: (kind, text), shift: dict[tuple[str, str], Decimal] | None = None, unit: Decimal | None = None) -> None:
        """names: (row, box) of the solver -> figure id. shift: a figure that was rounded on paper, and by how much. unit: the smallest step the products are written in, a rupee or a paisa."""
        pages = [p for p in pages if p.rows or p.bf and p.total]
        if not pages:
            return
        for D in _decided(pages):
            if unit is not None:
                _blunt(D.figures, unit)
            for k, d in D.figures.items():
                if k in names:
                    if shift and k in shift and d.text is not None:
                        d.text = f"{Decimal(d.text) - shift[k]:.2f}"; d.others = [(f"{x - shift[k]:.2f}", p) for t, p in d.others if (x := value(t)) is not None]
                    d.proof = [proof(a, b, d) for a, b in d.proof]; self.of[names[k]].decisions.append(d)
            for f in D.findings:
                q = names.get((f.row, "quantity")) or names.get((f.row, "bf" if f.kind == "carry_wrong" else "total"))
                if q:
                    self.of[q].findings.append(f)

    # the sums of each kind of paper ------------------------------------------------

    def book(self, segs: list[Seg]) -> None:
        chain: list[list[Seg]] = []
        for s in segs:
            if s.linked and chain:
                chain[-1].append(s)
            else:
                chain.append([s])
        for C in chain:
            pages, names = [], {}; lost = _points([d for s in C for d in s.rows]); dec = [len(t.split(".")[1]) if "." in t else 0 for s in C for d in [*s.rows, s.bf, s.total] if d for t in [clean((d.figs.get("quantity") or next(iter(d.figs.values()))).text)] if t]; dp = max(set(dec), key=lambda x: (dec.count(x), x)) if dec else 2
            for s in C:
                R = []
                for d in s.rows:
                    R.append(RowIn(d.id, {n: f for n in ("number", "length", "breadth", "depth", "quantity") if n in d.figs and ((f := (_repoint if n in lost else lambda x: x)(self.field(f"{d.id}.{n}", d.figs[n]))).cands or f.seen and not f.blank)}, d.sign)); names |= {(d.id, n): f"{d.id}.{n}" for n in d.figs}
                one = lambda d, k: None if d is None else self.field(f"{d.id}.{k}", d.figs[k]); foot = "" if s.total is None else "total" if "total" in s.total.figs else s.total.kind
                pages.append(Page(s.id, R, one(s.bf, "brought_forward"), one(s.total, foot), dp, s.linked and bool(pages), sizes=True))
                if s.bf:
                    names[s.id, "bf"] = f"{s.bf.id}.brought_forward"
                if s.total:
                    names[s.id, "total"] = f"{s.total.id}.{foot}"
            self.run(pages, names)
            for d in (d for s in C for d in s.rows if {"breadth_1", "breadth_2", "breadth"} <= set(d.figs)):
                self._mean(d)

    def _mean(self, d: Draft) -> None:
        """A trench is measured at both ends, and the book multiplies with the mean: 10.20 and 8.40 give 9.30. Once the mean is proved, the two ends are too."""
        ok = [x for x in self.of[f"{d.id}.breadth"].decisions if x.state == "accept" and x.text] if f"{d.id}.breadth" in self.of else []; E = [self.field(f"{d.id}.{n}", d.figs[n]) for n in ("breadth_1", "breadth_2")]
        if not ok or any(f.best is None or l["view"] == "page" and len(d.figs[n].looks) == 1 for f, n in zip(E, ("breadth_1", "breadth_2")) for l in d.figs[n].looks[:1]):
            return
        a, b = (f.best for f in E); m = (a.value + b.value) / 2
        if abs(m - value(ok[0].text)) <= Decimal("0.0051") and math.exp(a.lp) > .5 and math.exp(b.lp) > .5:
            for n, f in (("breadth_1", a), ("breadth_2", b)):
                self.of[f"{d.id}.{n}"].decisions.append(Decision(d.id, n, f.text, .999, "accept", [("row_product", f"the mean of {a.text} and {b.text} is {ok[0].text}, the width this row was multiplied with")]))

    def amounts(self, rows: list[Draft], qty: str, total: tuple[str, Spot] | None, amount: str = "amount", rate: str = "rate") -> None:
        """quantity x rate = amount on every line, and the amounts add up to the total."""
        R, names = [], {}; dp = _whole([d.figs[amount] for d in rows if amount in d.figs] + ([total[1]] if total else [])); say = lambda k, t, d: ("amount", t) if k == "row_product" else (k, t.replace("the rows on this page", "the lines").replace("the rows", "the lines"))
        for d in rows:
            by = rate if rate in d.figs else "rate"; F = {b: self.field(f"{d.id}.{n}", d.figs[n]) for b, n in (("number", qty), ("length", by), ("quantity", amount)) if n in d.figs}; F = {b: f for b, f in F.items() if f.cands}
            if "quantity" in F:
                R.append(RowIn(d.id, F)); names |= {(d.id, b): f"{d.id}.{n}" for b, n in (("number", qty), ("length", by), ("quantity", amount))}
        self.run([Page("list", R, None, None, dp, typed=True)], names, say, unit=_step(dp))      # every line by itself: a line that is missing, or a total that is something else, takes nothing away from a line that multiplies out
        if total and R:
            T = self.field(*total); names["list", "total"] = total[0]; S = sum((r.fields["quantity"].best.value for r in R), Decimal(0)); off = S - T.best.value if T.cands else Decimal(0)
            if off and abs(off) <= Decimal(".5") + Decimal(".005") * len(R) and T.best.value == T.best.value.to_integral_value():      # lines with paise, a total in whole rupees
                T = replace(T, cands=[replace(c, value=c.value + off, text=f"{c.value + off:.2f}") for c in T.cands]); whole = f"the lines add up to {S:.2f}, written as {T.best.value - off:.2f}"

                def back(k, t, d):
                    return (k, whole) if k == "page_sum" else say(k, t, d)
                self.run([Page("list", R, None, T, dp, typed=True)], names, back, {("list", "total"): off}, _step(dp))
            else:
                self.run([Page("list", R, None, T, dp, typed=True)], names, say, unit=_step(dp))
                if not off and len({r.fields["quantity"].best.value for r in R}) > 2:      # a rate typed with fewer places than were used spoils one product, not the addition of the amounts
                    self.run([Page("list", [RowIn(r.id, {"quantity": r.fields["quantity"]}) for r in R], None, T, dp)], names, say)

    def across(self, T: list[tuple[tuple[str, Spot], tuple[str, Spot], tuple[str, Spot]]]) -> None:
        """quantity x rate = amount where the three stand on different lines, as in a book that prices every item."""
        R, names = [], {}; dp = _whole([a[1] for *_, a in T])
        for k, (q, r, a) in enumerate(T):
            F = {n: f for n, x in (("number", q), ("length", r), ("quantity", a)) if (f := self.field(*x)).cands}
            if len(F) == 3:
                R.append(RowIn(f"r{k}", F)); names |= {(f"r{k}", n): x[0] for n, x in (("number", q), ("length", r), ("quantity", a))}
        if R:
            self.run([Page("across", R, None, None, dp)], names, lambda k, t, d: ("amount", t), unit=_step(dp))

    def sum(self, parts: list[tuple[str, Spot, int]], total: tuple[str, Spot], words: str = "") -> None:
        """a + b - c = total, three or more figures written on the same paper."""
        F = [(i, self.field(i, s), g) for i, s, g in parts]; T = self.field(*total)
        if any(not f.cands for _, f, _ in F) or not T.cands or len(F) < 2:
            return
        plus, less = ({f.best.value for _, f, g in F if (g > 0) == up} for up in (True, False))
        if plus & less:                                       # x - x = 0 whatever x is, so such a sum proves nothing about it
            return
        dp = max((len(c.text.split(".")[1]) if "." in c.text else 0) for f in [T, *(f for _, f, _ in F)] for c in f.cands[:1]); line = " ".join(("- " if g < 0 else "+ " if k else "") + f.best.text for k, (_, f, g) in enumerate(F)) + f" = {T.best.text}"; self.run([Page("sum", [RowIn(i, {"quantity": f}, g) for i, f, g in F], None, T, dp)], {(i, "quantity"): i for i, *_ in parts} | {("sum", "total"): total[0]}, lambda k, t, d: (k, words + line))

    def share(self, percent: str, of: tuple[str, Spot], part: tuple[str, Spot]) -> None:
        """Security deposit 5% of the bill, CGST 9% of the taxable value."""
        p = Decimal(percent) / 100; pct = Field([Cand(str(p), p, math.log(.99))], math.log(.01), seen=1, texts=[str(p)]); a, b = self.field(*of), self.field(*part)
        if a.cands and b.cands:
            self.run([Page("share", [RowIn("r", {"number": pct, "length": a, "quantity": b})], None, None, 2)], {("r", "length"): of[0], ("r", "quantity"): part[0]}, lambda k, t, d: ("amount", f"{percent}% of {a.best.text} is {b.best.text}"))

    def cube(self, d: Draft, side: int = 150) -> None:
        """Strength of a test cube = load / area."""
        k = (Decimal(1000) / side ** 2).quantize(Decimal("1e-8")); F = {"number": self.field(f"{d.id}.load", d.figs["load"]), "length": Field([Cand(str(k), k, math.log(.995))], math.log(.005), seen=1, texts=[str(k)]), "quantity": self.field(f"{d.id}.strength", d.figs["strength"])}
        if F["number"].cands and F["quantity"].cands:
            self.run([Page("cube", [RowIn("r", F)], None, None, 2)], {("r", "number"): f"{d.id}.load", ("r", "quantity"): f"{d.id}.strength"}, lambda k, t, x: ("row_product", f"{F['number'].best.text} kN on a {side} mm cube is {F['quantity'].best.text} N/sq mm"))

    # one figure, from everything known ------------------------------------------------

    def figure(self, fid: str, name: str, s: Spot, unit: str | None = None) -> Figure:
        a = self.answers.get(fid); S = self.of.get(fid)
        if name in WORDS or name == "pipe_no":
            return self._words(fid, name, s, a)
        f = self.field(fid, s); D = S.decisions if S else []; yes = [d for d in D if d.state == "accept"]; clash = len({value(d.text) for d in yes}) > 1; d = (yes or sorted(D, key=lambda d: -d.p) or [None])[0]
        if d is None or d.text is None:
            C = [Candidate(text=c.text, p=round(math.exp(c.lp), 4)) for c in f.cands[:4]]; t = f.best.text if f.best else None; p = math.exp(f.best.lp) if f.best else 0.; block = (d.blocker if d else None) or ("no sum covers it" if t else "nothing could be read here"); state = State.REVIEW if t and p > .05 else State.CANNOT_READ; proofs = []
        else:
            t, p = d.text, d.p; seen = dict(d.others); C = [Candidate(text=t, p=round(p, 4))] + [Candidate(text=x, p=round(y, 4)) for x, y in seen.items() if y > 1e-4 and value(x) is not None]; block = d.blocker; state = State(d.state) if d.state != "accept" or not clash else State.REVIEW; proofs = []
            if state == State.ACCEPT:
                for x in yes:
                    proofs += [Proof(kind=KIND[k], text=w) for k, w in x.proof if (KIND[k], w) not in {(q.kind, q.text) for q in proofs}]
                if {q.kind for q in proofs} == {ProofKind.ROW_PRODUCT} and name in SIZED and all(l["view"] == "page" for l in s.looks) and not self._seen_beside(fid, proofs):      # a reading that slips a line writes 0.79 for 0.80, and 2.30 x 2.30 x 0.15 comes to 0.79 as well
                    state = State.REVIEW; proofs = []; block = "it multiplies out, but only the reading of the whole page shows it: nothing was read at its own place"
            elif clash:
                block = "two sums on this paper call for different figures"
        raw = written(s, t); fg = Figure(id=fid, field=name, text=raw, value=value(t) if t else None, unit=unit, state=state, proofs=proofs, blocker=None if state == State.ACCEPT else block, candidates=C, box=s.box)
        return self._person(fg, a)

    def _seen_beside(self, fid: str, proofs: list[Proof]) -> bool:
        """On a line that counts ("1x1" in one box, 1 in the other) a person has read one of the two boxes, so the other one needs no question of its own."""
        line = fid.rsplit(".", 1)[0]; return any(re.search(r"\d[xX×*]\d", p.text) for p in proofs) and any((a := self.answers.get(f"{line}.{n}")) is not None and a.text for n in SIZED)

    def _words(self, fid: str, name: str, s: Spot, a: PersonAnswer | None) -> Figure:
        t = s.text; other = [x for x in dict.fromkeys(tidy(l["text"]) for l in s.looks) if x and norm(x) != norm(t)]; p = min(.97, .6 + .4 * s.agree) if len(s.looks) > 1 else .85; p = p * s.agree if other else p
        if name == "pipe_no" and value(clean(t)) is None:
            t = ""
        fg = Figure(id=fid, field=name, text=t or None, value=value(clean(t)) if name == "pipe_no" and t else None, state=State.REVIEW if t else State.CANNOT_READ, blocker="no second paper says the same yet" if t else "nothing could be read here", candidates=([Candidate(text=t, p=round(p, 3))] if t else []) + [Candidate(text=x, p=round((1 - p) / len(other), 3)) for x in other[:3]], box=s.box); return self._person(fg, a)

    def item(self, d: Draft) -> Figure:
        """The item number of a heading. Open until the words beside it, or the total below it, name the same item."""
        s, why = d.figs["item_no"], d.why.get("item_no"); T = [l["text"] for l in s.looks]; share = {t: T.count(t) / len(T) for t in dict.fromkeys(T)}; share = dict(sorted(share.items(), key=lambda x: x[0] != d.item)); one = len(share) == 1
        return self._person(Figure(id=f"{d.id}.item_no", field="item_no", text=d.item, value=value(clean(d.item or "")), state=State.ACCEPT if why else State.REVIEW, proofs=[Proof(kind=ProofKind.SECOND_PAPER, text=why)] if why else [], blocker=None if why else "no item number of this bill stands over these rows" if not T else "nothing else on paper names the item" if one else "the looks at this item number differ",
                                   candidates=[Candidate(text=t, p=round(.95 if one else .9 * p + .02, 3)) for t, p in share.items()], box=s.box), self.answers.get(f"{d.id}.item_no"))

    @staticmethod
    def _person(fg: Figure, a: PersonAnswer | None) -> Figure:
        if a is None:
            return fg
        if a.text is None:
            fg.state = State.CANNOT_READ; fg.read_by = "person"; fg.proofs = []; fg.blocker = f"{a.who} could not read it either"; return fg
        t = a.text.strip(); fg.text = t; fg.value = value(clean(t)) if fg.field not in WORDS else None; fg.state = State.ACCEPT; fg.read_by = "person"; fg.proofs = [Proof(kind=ProofKind.PERSON, text=f"{a.who} read it on the paper")] + [p for p in fg.proofs if p.kind != ProofKind.PERSON]; fg.blocker = None; fg.candidates = [Candidate(text=t, p=.998)]; return fg


def _points(rows: list[Draft]) -> set[str]:
    """Columns in which people write every figure with places after the point."""
    out = set()
    for n in ("length", "breadth", "depth", "quantity"):
        T = [clean(d.figs[n].text) for d in rows if n in d.figs]; T = [t for t in T if t]
        if len(T) > 3 and sum("." in t for t in T) >= .7 * len(T):
            out.add(n)
    return out


def _repoint(f: Field) -> Field:
    """"1500" in a column of figures like 15.00: a faint copy loses the point. Then 2 x 1500 x 0.15 x 0.60 = 270.00 multiplies out just as well as the true 15.00 and 2.70, so both readings go on side by side, and only a sum over other rows can tell them apart."""
    new = [Cand(f"{c.text[:-2]}.{c.text[-2:]}", Decimal(f"{c.text[:-2]}.{c.text[-2:]}"), c.lp) for c in f.cands if re.fullmatch(r"\d{3,6}", c.text)]; have = {c.value for c in f.cands}; new = [c for c in new if c.value not in have]
    if not new:
        return f
    twin = {c.lp for c in new}; return replace(f, cands=sorted([c if c.lp not in twin else replace(c, lp=c.lp - math.log(2)) for c in f.cands] + [replace(c, lp=c.lp - math.log(2)) for c in new], key=lambda c: -c.lp))


def _whole(S: list[Spot]) -> int:
    """Places after the point: many offices round every amount to the whole rupee (4308.24 is billed as 4308.00). Lines billed at 0.00 say nothing about that."""
    V = [v for s in S if (v := value(clean(s.text)))]; return 0 if len(V) >= 3 and sum(v == v.to_integral_value() for v in V) >= .8 * len(V) else 2


def written(s: Spot, t: str | None) -> str | None:
    """The figure as it stands on the paper: 2,66,640.00 and not 266640.00."""
    if t is None:
        return None
    for l in sorted(s.looks, key=lambda l: l["view"] not in ("strip", "page", "words")):      # these looks keep commas
        x = tidy(l["text"])
        if value(clean(x)) is not None and value(clean(x)) == value(t):
            m = re.search(r"\(?[\d०-९](?:.*[\d०-९)])?", x); w = re.split(r"\s*[^\W\d_xX]", m[0])[0] if m else t      # "7.38 m3" and what was misread for it: the unit is told apart
            if value(clean(w)) == value(t) and len(w) < len(t) + 8:
                return w
    return t


SLIPS = {"product_wrong": ClerkSlip.PRODUCT_WRONG, "factor_mismatch": ClerkSlip.FACTOR_MISMATCH, "sum_wrong": ClerkSlip.SUM_WRONG, "carry_wrong": ClerkSlip.CARRY_WRONG}


def row(sv: Solver, d: Draft, paper_id: str, order: int) -> Row:
    F = {n: sv.item(d) if n == "item_no" else sv.figure(f"{d.id}.{n}", n, s, d.units.get(n)) for n, s in d.figs.items()}; r = Row(id=d.id, paper_id=paper_id, page_id=d.page_id, order=order, kind=d.kind, item_no=d.item, description=d.words, figures=F, basis=d.basis)
    for n, v in d.spoken.items():                             # the rate stands a second time, in words
        f = F.get(n)
        if f is not None and f.value == v:
            f.proofs.append(Proof(kind=ProofKind.IN_WORDS, text=f"written out in words as well: {v:.2f}")); f.state = State.ACCEPT; f.blocker = None
        elif f is not None and f.value is not None and f.read_by != "person":
            f.state = State.REVIEW; f.proofs = []; f.blocker = "the words beside it name another figure"
    for n in d.figs:
        for f in sv.of[f"{d.id}.{n}"].findings if f"{d.id}.{n}" in sv.of else []:
            if r.slip == ClerkSlip.NONE:
                r.slip = SLIPS[f.kind]; r.slip_text = f.text; r.should_be = f.should_be
    return r


# the same thing on two papers ----------------------------------------------------------

def day(t: str | None) -> date | None:
    m = re.fullmatch(r"\W*(\d{1,2})\W+(\d{1,2})\W+(\d{2}|\d{4})\W*", tidy(t).translate(str.maketrans("०१२३४५६७८९", "0123456789")))
    try:
        return date(int(m[3]) + (2000 if len(m[3]) == 2 else 0), int(m[2]), int(m[1])) if m else None
    except ValueError:
        return None


def _p(f: Figure | None) -> float:
    return 0. if f is None or f.text is None else 1. if f.state == State.ACCEPT else next((c.p for c in f.candidates if c.text == f.text or value(clean(c.text)) is not None and value(clean(c.text)) == f.value), 0.)


def _same(a: Figure, b: Figure) -> bool:
    if a.text is None or b.text is None:
        return False
    x, y = day(a.text), day(b.text)
    if x or y:
        return x == y
    if a.value is not None and b.value is not None:
        return a.value == b.value
    p, q = norm(a.text), norm(b.text)
    if a.field in PLACES and b.field in PLACES and min(len(p), len(q)) > 5:      # "Devgaon yard" and "Zarnika Precast Works, Devgaon yard"
        return p in q or q in p
    return p == q


def agree(a: Figure | None, b: Figure | None, A: Paper, B: Paper, what: str = "", least: float = .6) -> None:
    """Two papers, two different pieces of ink, one figure: each is the other's witness."""
    if a is None or b is None or A.id == B.id or a.read_by == "person" and a.text is None or _p(a) < least or _p(b) < least or not _same(a, b):
        return
    for f, o, P in ((a, b, B), (b, a, A)):
        t = f"{P.title} also says {o.text}" + (f" {what}" if what else "")
        if not any(p.kind == ProofKind.SECOND_PAPER and p.text == t for p in f.proofs) and sum(p.kind == ProofKind.SECOND_PAPER for p in f.proofs) < 3:
            f.proofs.append(Proof(kind=ProofKind.SECOND_PAPER, text=t, figures=[o.id]) if "figures" in Proof.model_fields else Proof(kind=ProofKind.SECOND_PAPER, text=t))
        f.state = State.ACCEPT; f.blocker = None
        if f.read_by == "person" and not any(p.kind == ProofKind.PERSON for p in f.proofs): f.read_by = "patram"      # the person said "can't read". What settles it is our reading and the other paper


def _item(t: str | None) -> str:
    from ..links import norm_item
    return norm_item(t)


def _the_total(m: Paper, item: str, q: Figure | None, last: Figure | None) -> Figure | None:
    """The total of the item in the book. Where one number has several, "Up to 125 %" and "Above 125 %", the one with the quantity of the line."""
    from ..links import STEPS
    T = [r for r in m.rows if r.kind in ("total", "part_total") and r.item_no and _item(r.item_no) == item]
    if q is None or last is None or _same(last, q) or len(T) < 2 or any(r.basis in STEPS for r in T):
        return last
    return next((f for r in T if (f := r.figures.get("total")) is not None and f.value is not None and _same(f, q)), last)


def two_papers(papers: list[Paper]) -> None:
    from ..links import by_price
    of = lambda *k: [p for p in papers if p.kind in k]; lines = lambda p, *k: [r for r in p.rows if r.kind in k]; by_item = lambda p, *k: {_item(r.item_no): r for r in lines(p, *k) if r.item_no}
    # the number of a paper, written on the paper itself and on another one
    for name in ("agreement_no", "invoice_no", "contract_no", "report_no", "lr_no"):
        H: dict[str, list[tuple[Paper, Figure]]] = defaultdict(list)
        for p in papers:
            for f in [p.fields.get(name)] + [r.figures.get(name) for r in p.rows]:
                if f is not None and f.text and len(re.findall(r"\d", f.text)) >= 3:
                    H[norm(f.text)].append((p, f))
        for L in H.values():
            for i, (p, f) in enumerate(L):
                q = next(((o, g) for o, g in L if o.id != p.id), None)
                if q:
                    agree(f, q[1], p, q[0])
    for a in of(K.AGREEMENT, K.LAST_BILL):                    # rates, and what was paid up to the last bill
        A = by_item(a, "rate_line", "bill_line")
        for b in of(K.LAST_BILL, K.RUNNING_BILL):
            if a.id == b.id:
                continue
            for i, r in by_item(b, "bill_line").items():
                if i in A:
                    agree(A[i].figures.get("rate"), r.figures.get("rate"), a, b, f"for item {i}")
                    if a.kind == K.AGREEMENT:                 # the quantity of the agreement stands on the bill again, or was billed in full
                        for n in ("qty_agreement", "quantity", "qty_upto_date", "qty_this_bill"):
                            agree(A[i].figures.get("quantity"), r.figures.get(n), a, b, f"for item {i}")
                    if a.kind == K.LAST_BILL and b.kind == K.RUNNING_BILL:
                        agree(A[i].figures.get("qty_upto_date"), r.figures.get("qty_last_bill"), a, b, f"for item {i}")
    for m in of(K.MEASUREMENT_BOOK):
        T = {_item(r.item_no): r.figures.get("total") for r in lines(m, "total") if r.item_no}; W = _groups_of([r for r in lines(m, "measurement") if r.item_no], lambda r: _item(r.item_no))
        for i, R in W.items():                                # one row and no total: the row is what goes into the bill
            if len(R) == 1 and i not in T:
                T[i] = R[0].figures.get("quantity")
        for b in of(K.RUNNING_BILL, K.LAST_BILL):
            for i, r in by_item(b, "bill_line").items():
                if i in T:
                    q = r.figures.get("qty_this_bill") or r.figures.get("quantity"); agree(_the_total(m, i, q, T[i]), q, m, b, f"for item {i}")
            for id, (k, same) in by_price([r for r in lines(b, "bill_line")], [m]).items():      # the line has no number the book knows, but its price and quantity stand there together
                r = next(r for r in b.rows if r.id == id); P = [x.figures.get("rate") for x in lines(m, "book_rate") if _item(x.item_no) == k]
                if same and k in T:
                    q = r.figures.get("qty_this_bill") or r.figures.get("quantity"); agree(_the_total(m, k, q, T[k]), q, m, b, f"for item {k}")
                    for x in P:
                        agree(x, r.figures.get("rate"), m, b, f"for item {k}")
        for R in W.values():                                  # 01 = 01 no: the count and what it comes to are two figures in two boxes, and the bill confirms the second
            for r in R:
                S = [f for n, f in r.figures.items() if n in ("number", "length", "breadth", "depth") and f.value is not None]; q = r.figures.get("quantity")
                if len(S) == 1 and q is not None and q.state == State.ACCEPT and any(x.kind == ProofKind.SECOND_PAPER for x in q.proofs) and S[0].state != State.ACCEPT and S[0].value == q.value and _p(S[0]) >= .6:
                    S[0].state = State.ACCEPT; S[0].blocker = None; S[0].proofs = [Proof(kind=ProofKind.ROW_PRODUCT, text=f"{S[0].text} counted, and the quantity {q.text} is the same")]
        for b in of(K.AGREEMENT, K.RUNNING_BILL, K.LAST_BILL):      # a book that prices its items holds rate and amount too
            L = by_item(b, "rate_line", "bill_line")
            for kind, name in (("book_rate", "rate"), ("book_amount", "amount")):
                for i, r in by_item(m, kind).items():
                    if i in L and (name == "rate" or b.kind != K.AGREEMENT):
                        agree(r.figures.get(name), L[i].figures.get(name), m, b, f"for item {i}")
        pipes = [r.figures["pipe_no"] for r in lines(m, "measurement") if "pipe_no" in r.figures]; once = lambda L: {k: v[0] for k, v in _groups(L).items() if len(v) == 1}
        for inv in of(K.INVOICE):                             # a pipe number proves itself only when it stands once in each list
            P = [r.figures["pipe_no"] for r in lines(inv, "pipe_line")]; x, y = once(pipes), once(P)
            for n in (n for n in x if n in y):
                agree(x[n], y[n], m, inv)
        for t in of(K.TEST_REPORT):                           # the day of concreting stands in the book and on the cube report
            cast = _groups([r.figures["date"] for r in lines(t, "test_line") if "date" in r.figures], lambda f: str(day(f.text)))
            for r in m.rows:
                f = r.figures.get("date"); k = str(day(f.text)) if f else ""
                if k in cast and k != "None":
                    for g in cast[k]:
                        agree(f, g, m, t)
    for b in of(K.LAST_BILL, K.RUNNING_BILL):                 # statement of materials against the invoices
        for r in lines(b, "material_line"):
            for inv in of(K.INVOICE):
                n, k = r.figures.get("invoice_no"), inv.fields.get("invoice_no")
                if n and k and n.text and k.text and norm(n.text) == norm(k.text):
                    agree(r.figures.get("date"), inv.fields.get("date"), b, inv)
                    for l in lines(inv, "invoice_line"):
                        agree(r.figures.get("quantity"), l.figures.get("quantity"), b, inv)
        for o in of(K.LAST_BILL, K.RUNNING_BILL):
            if o.id != b.id:
                for r in lines(b, "material_line"):
                    for q in lines(o, "material_line"):
                        if (x := r.figures.get("invoice_no")) and (y := q.figures.get("invoice_no")) and x.text and y.text and norm(x.text) == norm(y.text):
                            agree(r.figures.get("date"), q.figures.get("date"), b, o); agree(r.figures.get("quantity"), q.figures.get("quantity"), b, o)
    for b in of(K.FREIGHT_BILL):                              # receipts and rates against the transporter's bill
        for r in lines(b, "bill_line"):
            for l in of(K.LORRY_RECEIPT):
                n, k = r.figures.get("lr_no"), l.fields.get("lr_no")
                if n and k and n.text and k.text and norm(n.text) == norm(k.text):
                    for name in ("date", "vehicle_no", "weight", "to", "from"):
                        agree(r.figures.get(name), l.fields.get(name), b, l)
            for c in of(K.RATE_CONTRACT):
                for q in lines(c, "rate_line"):
                    if (x := r.figures.get("to")) and (y := q.figures.get("to")) and x.text and y.text and norm(x.text) == norm(y.text):
                        agree(x, y, b, c); agree(r.figures.get("rate"), q.figures.get("rate"), b, c, f"to {y.text}")
    for c in of(K.RATE_CONTRACT):
        for l in of(K.LORRY_RECEIPT):
            for q in lines(c, "rate_line"):
                for name in ("from", "to"):
                    agree(q.figures.get(name), l.fields.get(name), c, l)
    for p in of(K.TEST_REPORT):                               # cast and tested 28 days apart: two dates that confirm each other
        for r in lines(p, "test_line"):
            a, b = r.figures.get("date"), r.figures.get("test_date"); x, y = (day(a.text), day(b.text)) if a and b else (None, None)
            if x and y and y - x in (timedelta(28), timedelta(7)) and min(_p(a), _p(b)) >= .6:
                for f in (a, b):
                    if f.state != State.ACCEPT:
                        f.state = State.ACCEPT; f.blocker = None
                    f.proofs.append(Proof(kind=ProofKind.ROW_PRODUCT, text=f"tested on {b.text}, {(y - x).days} days after {a.text}"))


def _groups_of(L: list, key) -> dict:
    out = defaultdict(list)
    for x in L:
        out[key(x)].append(x)
    return out


def _groups(L: list[Figure], key=lambda f: norm(f.text or "")) -> dict[str, list[Figure]]:
    out: dict[str, list[Figure]] = defaultdict(list)
    for f in L:
        if f.text:
            out[key(f)].append(f)
    return out
