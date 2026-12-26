"""One question to a file: which pages answer it, where on the page, what stands there, and which other papers hang on it. Or: it is not here.

  1. what is asked for: a number or code, a bill or item by its number, a kind of paper, a kind of value (rate, date, weight ...)
  2. a number must match exactly. If it is nowhere in the file, or not on the kind of paper asked for, the answer says so
  3. word search (the trade's words in fourteen languages, Hindi and Marathi also typed in English letters) and search by meaning each bring their best pieces
  4. a second model reads the question with each of these pieces and says how well it answers. Too little for all of them: not found
  5. the answer is put together from what stands on the paper, never made up by a model
A question for a total, a count or a comparison goes another way: worked.py
Without the search models, steps 3 and 4 use the words alone.
"""
from __future__ import annotations
import difflib, math, re, threading
from collections import Counter, OrderedDict
from dataclasses import dataclass, field
from ..engine import PageReads
from ..links import norm_item, norm_unit
from ..types import Answer, Found, Paper, PaperKind as K, Step
from .. import tongues
from . import words as W, worked
from .passages import Passage, name_of, passages, shown, sure

KINDS = {"agreement": {K.AGREEMENT, K.RATE_CONTRACT}, "book": {K.MEASUREMENT_BOOK}, "invoice": {K.INVOICE}, "receipt": {K.LORRY_RECEIPT}, "test": {K.TEST_REPORT}, "cube": {K.TEST_REPORT}, "report": {K.TEST_REPORT}, "bill": {K.RUNNING_BILL, K.LAST_BILL, K.FREIGHT_BILL}}
VALUES = {"rate": ("rate",), "quantity": ("quantity", "qty_this_bill", "total", "qty_upto_date", "weight", "number"), "amount": ("amount", "total", "net_payable"), "total": ("total", "amount", "net_payable"), "date": ("date", "test_date"), "weight": ("weight",), "length": ("length",), "breadth": ("breadth",), "depth": ("depth",), "number": ("number",),
          "lorry": ("vehicle_no",), "strength": ("strength", "yield_strength", "tensile_strength"), "deposit": ("security_deposit",), "tax": ("income_tax", "cgst", "sgst", "igst"), "yield": ("yield_strength",), "tensile": ("tensile_strength",), "elongation": ("elongation",), "paid": ("net_payable", "total")}
NUMBER = {K.AGREEMENT: "agreement_no", K.RATE_CONTRACT: "contract_no", K.INVOICE: "invoice_no", K.LORRY_RECEIPT: "lr_no", K.TEST_REPORT: "report_no", K.RUNNING_BILL: "bill_no", K.FREIGHT_BILL: "bill_no"}
LINKS = ("pipe_no", "invoice_no", "lr_no", "report_no", "agreement_no", "contract_no"); OWN = ("invoice_no", "lr_no", "report_no", "agreement_no", "contract_no", "bill_no")
PLACE = set("page appear appears stand mentioned present packing paper papers file list entry".split())      # words that only ask where
ORDER = {w: i for i, L in enumerate(("first 1st पहला पहले पहिले पहिला", "second 2nd दूसरा दूसरे दुसरे दुसरा", "third 3rd तीसरा तीसरे तिसरे तिसरा", "fourth 4th चौथा चौथे", "fifth 5th पाँचवाँ पाचवे"), 1) for w in L.split()}
NAMED = re.compile(r"(?i)\b(?:sri|shri|smt|mr|mrs|ms|m/s|messrs|dr|er)\b\.?|\b(?:name|by|agency|contractor|laborator\w+|labs?|suppliers?|traders|enterprises|constructions?)\b|श्री")
WHO = {"who", "whom", "whose", "किसने", "कौन", "किसका", "कोण", "कोणी", "कोणाचा", "kisne", "kaun", "kon", "koni"}
PER = re.compile(r"\bper\s+(?:square|cubic|running)?\s*(?:sq\.?\s?m|cum|cu\.?\s?m|cft|sft|rmt|rm|metre|meter|kg|quintal|tonne|ton|mt|nos?|each|bag|litre|piece|unit|day|trip|km)\b|प्रति\s"); MEASURED = re.compile(r"\bmeasured\b|\bmapa\b|मापा|नापा|मोजल|मोजमाप")
NEAR = .5                                                     # how much the first step's nearness counts beside the second model's mark: that one knows Marathi and the languages of the south less well
COST = re.compile(r"\bcosts?\b|\bspen[td]\b|\bmoney\b|लागत|खर्च|कीमत|क़ीमत|किंमत")
ENOUGH, OTHER, IN_SCOPE, FIRST = 1.55, 1.2, .6, 24           # what the second model must give: a question in English, in another language, about a number that is on the paper. How many pieces each search brings
FORM = set("number quantity amount total date rate weight length breadth depth paid work site certified signed carried last limit deducted page item book lorry test report contractor supplier".split())   # words that ask, not things


@dataclass
class Asked:
    """What a question asks for."""
    text: str
    words: Counter
    ids: list[str]
    item: str | None
    bill: int | None
    kinds: set[K]
    want: list[str]
    rest: list[str] = field(default_factory=list)             # what is left when the numbers and the words for "where" are gone
    figure: bool = False                                      # asks for a number, so a piece without one is no answer
    plain: str = ""                                           # the same in plain English words, for questions in another language
    who: bool = False                                         # asks for a person or a firm
    bare: str = ""                                            # the question without its numbers: they choose the paper, the rest asks something of it
    steps: list[Step] = field(default_factory=list)           # what was done, for the person who asked
    about: dict[str, str] = field(default_factory=dict)       # items whose own words name the thing that is asked about: number -> as it is written

    @classmethod
    def of(cls, q: str) -> "Asked":
        t = (tongues.plain(q) if tongues.other(q) else q.translate(W.DIGITS)).lower(); w = W.content(q); Q = Counter(w); I = W.ids(q); m = re.search(r"(?:item|बाब|मद|\bbab|\bmad)\s*(?:no\.?|number|क्र\.?|नंबर)?\s*(\d{1,2})\b", t); b = re.search(r"(?:bill|बिल|देयक)\w*\s*(?:no\.?|number|क्र\.?|नंबर)?\s*(\d{1,2})\b(?![/.\-]\d)", t)
        o = next((ORDER[x] for x in re.findall(r"[^\W_]+(?:[\u0900-\u097f]+)*", t) if x in ORDER), None) if "bill" in Q else None; flat = {re.sub(r"[^\w]", "", x) for x in I}; kinds = set().union(*(KINDS[x] for x in Q if x in KINDS), set()); want = list(dict.fromkeys(n for x in Q if x in VALUES for n in VALUES[x])); low = set(re.findall(r"[^\W_]+(?:[\u0900-\u097f]+)*", t))
        if "number" in Q and kinds:                           # "the invoice number"
            want = [NUMBER[k] for k in NUMBER if k in kinds] + want
        if PER.search(t) and "rate" not in Q and not I:       # "what does the bill charge per Sqm"
            want = ["rate"] + [n for n in want if n != "quantity"]; Q["rate"] += 1; w = [*w, "rate"]
        if MEASURED.search(t) and not set(want) - {"number"}: # "what was measured for the tiles"
            want = ["limited", "total", "quantity"]; kinds |= {K.MEASUREMENT_BOOK}
        if "amount" in Q and not low & {"quantity", "qty", "मात्रा", "परिमाण"}:      # "कुल रकम कितनी है": how much money, not how many
            want = [n for n in want if n not in VALUES["quantity"] or n in VALUES["amount"]]
        if COST.search(t) and "rate" not in Q and not {"amount", "quantity"} & set(want[:1]):      # "what does it cost": money, never so many square metres
            Q["amount"] += 1; want = ["amount", "net_payable", *(n for n in want if n not in ("amount", "net_payable", "quantity", "qty_this_bill", "qty_upto_date"))]
        if "amount" in Q and "total" in want:                 # money, and only then a total that is not a quantity
            want = [n for n in want if n != "total"] + ["total"]
        if low & {"until", "till", "valid", "expire", "expires", "validity"}:
            want = [n for n in want if n != "date"]
        bare = q
        for x in I if len(I) == 1 else ():
            for y in q.split():
                if x in {re.sub(r"[^\w]", "", a).lower() for a in (y, *W.ids(y))}:
                    bare = " ".join(a for a in bare.split() if a != y)
        return cls(q, Q, I, norm_item(m[1]) if m else None, int(b[1]) if b else o, kinds, want, [x for x in w if x not in flat and x not in KINDS and x not in PLACE and x not in ("pipe", "item", "number") and not re.search(r"\d", x)],
                   bool(want or low & {"many", "much", "percent", "percentage", "numbers", "number", "long", "thick", "when", "कितना", "कितनी", "कितने", "किती", "प्रतिशत", "टक्के", "kitna", "kitni", "kitne", "kiti"}), _english([x for x in w if len(I) != 1 or not re.search(r"\d", x)]) if not q.isascii() or low & set(W.ONE) - set(W.SAME) else "", bool(low & WHO), bare)


def _english(w: list[str]) -> str:
    """The known words of a question as a question a model that thinks in English can read: tile floor rate -> What is the rate of tile floor?"""
    v = next((x for x in w if x in VALUES), None); rest = " ".join(x for x in w if x != v); return f"What is the {v} of {rest}?" if v and rest else " ".join(w)


class Index:
    """All pieces of a file. BM25; the words around a piece count half."""

    def __init__(self, P: list[Passage], papers: list[Paper]):
        self.P = P; self.vectors = None; self.tf = [Counter(W.tokens(p.text)) for p in P]; self.ctx = [set(W.tokens(p.around)) for p in P]; df = Counter(w for a, b in zip(self.tf, self.ctx) for w in set(a) | b); n = len(P); self.idf = {w: math.log(1 + (n - c + .5) / (c + .5)) for w, c in df.items()}; self.none = math.log(1 + (n + .5) / .5); self.len = [sum(t.values()) for t in self.tf]; self.mean = sum(self.len) / max(1, n)
        self.ids = [{re.sub(r"[^\w]", "", x).lower() for f in p.figures.values() if f.text for x in (f.text, W.figure(f.text), *W.ids(f.text))} | set(W.ids(p.text)) | {w for w in t if re.search(r"\d{2}", w)} for p, t in zip(P, self.tf)]; self.all = set().union(*self.ids, set())
        self.names: dict[str, tuple[str, set[str], set[str]]] = {}      # item -> how its number is written, the words that say what it is, and all the words said about it
        for p in papers:
            if p.kind in (K.AGREEMENT, K.RUNNING_BILL):
                for r in p.rows:
                    if r.item_no and r.description:
                        t = [w for w in W.content(r.description) if not re.search(r"\d", w)]; n = self.names.setdefault(norm_item(r.item_no), (r.item_no, set(), set()))
                        for of, w in ((n[1], t[:9]), (n[2], t)):
                            of.update(w); of.update(a + b for a, b in zip(w, w[1:]))      # "black boards" is also a blackboard
        self.own: dict[str, set[str]] = {}                    # a paper's own number -> the paper
        for p in papers:
            for f in [p.fields[n].text for n in OWN if n in p.fields and p.fields[n].text] + ([p.number] if p.number else []):
                for x in dict.fromkeys((re.sub(r"[^\w]", "", f).lower(), *W.ids(f))):
                    self.own.setdefault(x, set()).add(p.id)
        self.bills = {int(m[1]): p.id for p in papers if p.kind in (K.RUNNING_BILL, K.LAST_BILL) for m in [re.search(r"(\d{1,2})\D*$", p.number or p.title)] if m}

    def knows(self, name: str) -> bool:
        """Is this name in the file, also when it is spelled a little differently?"""
        return name in self.idf or bool(difflib.get_close_matches(name, self.idf, 1, .75))

    def score(self, i: int, Q: Counter, k: float = 1.4, b: float = .6) -> float:
        s = 0.
        for w in Q:
            f = self.tf[i].get(w, 0)
            if f:
                s += self.idf[w] * f * (k + 1) / (f + k * (1 - b + b * self.len[i] / self.mean))
            elif w in self.ctx[i]:
                s += .5 * self.idf[w]
        return s

    def cover(self, i: int, Q: Counter) -> float:
        """Share of the question, by weight of its words, that this piece and its surroundings hold."""
        a = sum(self.idf.get(w, self.none) for w in Q); return sum(self.idf.get(w, 0.) for w in Q if w in self.tf[i] or w in self.ctx[i]) / a if a else 0.


def _result(p: Passage) -> str:
    """What a row of a test report found: the value with its unit, not the method and not the limit."""
    return " ".join(v for h, v in p.labels if re.search(r"(?i)result|value|unit|obtain|observ|found|actual|average", h) and not re.search(r"(?i)requir|limit|specif|method|code", h))


def asked_of(X: Index, p: Passage, A: Asked) -> list[tuple[str, str]]:
    """Of a row in a printed table: the values under the headings that share the most with the question. Not the words that only name the row."""
    S = []; own = p.labels[0][1] if len(p.labels) > 2 else ""
    if own and set(W.tokens(own)) and set(W.tokens(own)) <= set(A.words) and (r := _result(p)):      # the row carries the whole name asked for ("Soundness")
        return [(own, r)]
    for h, v in p.labels:
        w = set(W.tokens(h)) & set(A.words) - set(W.tokens(v)); s = sum(X.idf.get(x, 0.) for x in sorted(w))
        if s and (not A.figure or re.search(r"\d", v)):
            S.append((s, h, v))
    if S:
        top = max(s for s, *_ in S); return [(h, v) for s, h, v in S if s >= .9 * top][:3]
    name = next((v for h, v in p.labels if len(set(W.tokens(v)) & set(A.words)) > 1), None)      # the row carries the name asked for ("Initial setting time"), so its result is the answer
    return [(name, " ".join(v for _, v in R))] if name and (R := [(h, v) for h, v in p.labels if re.search(r"(?i)result|value|unit|obtain|observ|found|actual", h) and not re.search(r"(?i)requir|limit|specif", h)]) and any(re.search(r"\d", v) for _, v in R) else []


def _counted(f) -> bool:
    """This figure is so many Sqm or Nos, not money."""
    return bool(f.unit) and norm_unit(f.unit) not in ("rs", "inr")


@dataclass
class Hit:
    i: int
    score: float
    fits: float                                               # how well it answers, 0 to about 4
    value: str | None = None
    has: list[str] = field(default_factory=list)


class Search:
    def __init__(self, helpers: str = "", rerank: bool = True):
        self.done: OrderedDict[int, Index] = OrderedDict(); self.lock = threading.Lock(); self.meaning = None; self.second = rerank
        if helpers:
            from .meaning import Meaning
            self.meaning = Meaning(helpers)

    def index(self, papers: list[Paper], reads: list[PageReads]) -> Index:
        k = hash(tuple((p.id, p.title, p.party, tuple(f.text for r in p.rows for f in r.figures.values()), tuple(f.text for f in p.fields.values())) for p in papers))
        with self.lock:
            if k in self.done:
                self.done.move_to_end(k); return self.done[k]
        x = Index(passages(papers, reads), papers)
        with self.lock:
            self.done[k] = x
            while len(self.done) > 16:
                self.done.popitem(last=False)
        return x

    def rank(self, X: Index, A: Asked) -> list[Hit]:
        """Best pieces first."""
        thing = [w for w in dict.fromkeys(A.rest) if w not in FORM and w not in VALUES]
        if A.want and A.want[0] in ("rate", "quantity", "amount") and not A.item and not A.ids and thing:      # "the rate for windows": the items that are windows, not every row that mentions one
            A.about = {i: n[0] for i, n in X.names.items() if all(x in n[1] for x in thing)} or {i: n[0] for i, n in X.names.items() if all(x in n[2] for x in thing)}
        n = len(X.P); on = set(range(n)); near = None
        for x in A.ids:                                       # where the number stands, and the whole paper it belongs to
            h = {i for i in on if x in X.ids[i] or (X.P[i].paper and X.P[i].paper.id in X.own.get(x, ()))}; on = h or on
            A.steps.append(Step(name="Same number", text=f"{x.upper()} stands on {len(h)} of {n} pieces of these papers" if h else f"{x.upper()} stands nowhere"))
        if A.bill in X.bills:
            on = {i for i in on if X.P[i].paper and X.P[i].paper.id == X.bills[A.bill]} or on
        w = {i: X.score(i, A.words) + 6 * sum(x in X.ids[i] for x in A.ids) for i in on}; best = sorted((i for i in on if w[i] > 0), key=lambda i: (-w[i], i))[:FIRST]
        if self.meaning:
            try:
                near = self.meaning.near(X, A.text); near = (near + self.meaning.near(X, A.plain)) / 2 if A.plain else near; best = list(dict.fromkeys(best + sorted(on, key=lambda i: -near[i])[:FIRST]))
            except OSError:                                   # the helper is away: words alone still work
                near = None
        held = sum(v > 0 for v in w.values()); A.steps.append(Step(name="Same words", text=f"{held} of {len(on)} pieces share words with the question, the best {min(held, FIRST)} go on"))
        if near is not None:
            A.steps.append(Step(name="Same meaning", text=f"{len(best) - min(held, FIRST)} more pieces mean something alike, in any language"))
        fits = [4 * X.cover(i, A.words) for i in best]
        if near is not None:
            fits = [float(near[i]) for i in best]
            if self.second:
                T = [X.P[i].told() for i in best]; fits = self.meaning.rerank(A.bare if A.rest else A.text, T)
                if A.plain:                                   # the trade's own words in English, as a second way to ask
                    fits = [max(a, b) for a, b in zip(fits, self.meaning.rerank(A.plain, T))]
        if near is not None and self.second:
            A.steps.append(Step(name="Read with the question", text=f"A second model reads the question with each of the {len(best)} pieces and says how well it answers"))
        out = []
        for i, z in zip(best, fits):
            p = X.P[i]; h = Hit(i, z, z, next((n for n in A.want if n in p.figures and p.figures[n].text and not ("amount" in A.words and n == "total" and _counted(p.figures[n]))), None), [x for x in A.ids if x in X.ids[i]])
            k = p.paper.kind if p.paper else None
            h.score += .5 * (h.value is not None or bool(p.labels) and bool(asked_of(X, p, A))) + .6 * (A.want[:1] == ["limited"] and h.value in ("limited", "total")) - .8 * bool(re.search(r"\.{4,}|_{4,}", p.text)) + (.5 * bool(NAMED.search(p.text)) - .8 * bool(p.labels and not re.search(r"[A-Za-z\u0900-\u097f]{3}", p.labels[-1][1]))) * A.who + 1. * ("number" in A.words and h.value in NUMBER.values()) + (.5 * len(h.has) if not A.rest else 0) + (.3 if re.search(r"\d", p.text) else -.7) * A.figure + .4 * ("rate" in A.words and not A.kinds and k in (K.AGREEMENT, K.RATE_CONTRACT)) - .4 * (k == K.LAST_BILL and A.bill is None and "last" not in A.words) + ((.8 if norm_item(p.row.item_no or "") in A.about or k not in (K.AGREEMENT, K.RUNNING_BILL, K.MEASUREMENT_BOOK, K.LAST_BILL) and set(A.rest) - FORM - set(VALUES) <= set(W.tokens(p.row.description or "")) else -.6) - .5 * (p.row.basis == "deduction" and "deducted" not in A.words) - .4 * (p.row.kind == "measurement" and norm_item(p.row.item_no or "") in A.about) if A.about and p.row else 0) + .4 * bool(p.paper and p.paper.kind in A.kinds) + .8 * bool(A.item and p.row and norm_item(p.row.item_no) == A.item) - 1.5 * bool(p.row is not None and p.row.kind == "struck_out") + .02 * w[i] - .3 * (p.kind == "beside") + (NEAR * float(near[i]) if near is not None else 0.); out.append(h)
        return sorted(out, key=lambda h: (-h.score, h.i))

    def ask(self, papers: list[Paper], reads: list[PageReads], question: str) -> Answer:
        X = self.index(papers, reads); A = Asked.of(question); best = needed = None; no = lambda t, F=(): Answer(question=question, found=[f.model_copy(update={"why": "closest page, not an answer"}) for f in F], not_found=True, text=t, steps=A.steps, best=best, needed=needed)
        if not X.P:
            return no("Nothing could be read on the papers of this file yet, so there is nothing to search.")
        lost = [x for x in W.names(question) if not X.knows(x)] or [x for x in A.ids if x not in X.all and x not in X.own] or [x for x in W.codes(question) if not any(x in t for t in X.tf)]
        if lost:
            near = self._near(X, lost[0]); A.steps.append(Step(name="Same number" if re.search(r"\d", lost[0]) else "Same name", text=f"{self._said(question, lost[0])} stands on none of the {len(X.P)} pieces of these papers, so nothing else was searched")); return no(f"{self._said(question, lost[0])} is not on any paper in this file." + (f" The closest is {near[0]}." if near else ""))
        lost = [x for x in A.words if x in W.SAME and x not in FORM and x not in X.idf]
        if lost:
            A.steps.append(Step(name="Same words", text=f"None of the {len(X.P)} pieces of these papers has a word for {lost[0]}, in any language")); return no(f"No paper in this file speaks of {lost[0]}.")
        if A.bill and X.bills and A.bill not in X.bills:
            A.steps.append(Step(name="Same paper", text=f"Bill {A.bill} is not among the {len(X.bills)} bills of this file")); return no(f"There is no bill {A.bill} in this file. It has " + " and ".join(f"bill {b}" for b in sorted(X.bills)) + ".")
        P = worked.plan(tongues.plain(question) if tongues.other(question) else question, papers); a = worked.carry_out(P, papers, question) if P else None
        if a is not None:                                     # the answer stands on no page: it is worked out from the checked figures
            on = {f.page_id for f in a.found}; return worked.other_money(a, " ".join(str(d.get("text") or "") for r in reads if r.page_id in on for d in r.reads if d.get("kind") == "page"))
        R = self.rank(X, A)
        if A.ids and A.kinds and R:                           # the number is here, but not on the kind of paper asked for
            on = {X.P[i].paper.kind for i in range(len(X.P)) if X.P[i].paper and all(x in X.ids[i] or X.P[i].paper.id in X.own.get(x, ()) for x in A.ids)}
            if on and not on & A.kinds:
                H = [h for h in R if h.has] or R; return no(f"{self._said(question, A.ids[0])} is on no {' or '.join(sorted(k.value.replace('_', ' ') for k in A.kinds))} in this file. It stands on {', '.join(dict.fromkeys(X.P[h.i].paper.title for h in H[:8] if X.P[h.i].paper))}.", self._found(X, H[:3], .5))
        needed = IN_SCOPE if A.ids or A.bill else OTHER if A.plain or self.meaning is None else ENOUGH
        thing = [w for w in dict.fromkeys(A.rest) if w not in FORM and w not in VALUES]
        if self.meaning and A.want and thing and not A.ids and not A.item and all(w.isascii() for w in thing) and not any(X.knows(w) if len(w) > 5 else w in X.idf for w in thing):      # no paper has the English word for the thing asked about: only a piece that surely means the same will do
            needed = max(needed, ENOUGH) + .5
        strange = [w for w in thing if len(w) > 2 and w not in worked.PLAIN and w not in worked.EMPTY and w not in X.idf and not difflib.get_close_matches(w, X.idf, 1, .8)] if A.want and not A.ids and not A.item else []
        if strange and (self.meaning is None or A.want[0] in ("amount", "total") and len(thing) > 1):      # a figure was asked for a thing the file has no word for. Without the model for meanings, words are all there is to go by; with it, half a match ("machine" of "coffee machine") still needs a piece that surely fits
            if self.meaning is None: A.steps.append(Step(name="Same words", text=f"No piece of these papers has the word {strange[0]}")); return no(f"No paper in this file speaks of {strange[0]}." + (" The closest pages are shown." if R else ""), self._found(X, R[:3], .3))
            needed = max(needed, ENOUGH) + .5
        needed = round(needed, 2); best = round(max((h.fits for h in R[:5]), default=0.), 2)
        if not R or (best < needed and not (A.ids and not A.rest)):
            return no("Not found in this file." + (" The closest pages are shown." if R else ""), self._found(X, R[:3], .3))
        top = R[0]; F = self._found(X, [h for h in R[:8] if h.score >= top.score - .8], .95 if top.has else min(.95, .35 + .2 * max(0., top.fits))); more, path = self._linked(X, X.P[top.i], papers)
        return Answer(question=question, found=F + [m for m in more if m.page_id not in {f.page_id for f in F}], not_found=False, text=self._say(X, A, X.P[top.i], top, R) + self._differs(X, top, R[1:12]) + self._also(X, A, X.P[top.i], top, papers), linked=path, steps=A.steps, best=best, needed=needed)

    @staticmethod
    def _said(question: str, x: str) -> str:
        """The number as it was asked for."""
        return next((w.strip("?.,") for w in question.split() if x in [re.sub(r"[^\w]", "", y).lower() for y in (w, *W.ids(w))]), x.upper())

    @staticmethod
    def _near(X: Index, x: str) -> list[str]:
        """Numbers of the same length that differ in one digit: a slip of the pen, or of the person asking."""
        return sorted(y for y in X.all if len(y) == len(x) and sum(a != b for a, b in zip(x, y)) == 1)[:3] if len(x) >= 4 and not x.startswith("day") else []

    @staticmethod
    def _found(X: Index, R: list[Hit], p: float) -> list[Found]:
        out = []; seen = set()
        for h in R:
            q = X.P[h.i]; f = q.figures.get(h.value) if h.value else next((g for g in q.figures.values() if g.text and re.sub(r"[^\w]", "", W.figure(g.text)).lower() in h.has), None); box = (f.box if f and f.box else None) or q.box
            if (q.page_id, q.text) in seen:
                continue
            seen.add((q.page_id, q.text)); out.append(Found(page_id=q.page_id, paper_id=q.paper.id if q.paper else "", box=box, quote=q.text[:300], p=round(max(.05, p - .1 * (R[0].score - h.score)), 3), why="same number" if h.has else name_of(h.value) if h.value else "answers the question"))
        return out

    @staticmethod
    def _also(X: Index, A: Asked, p: Passage, top: Hit, papers: list[Paper]) -> str:
        """More than one item fits the words of the question: the others are named with their figures, so that nobody takes the first for the only one."""
        if len(A.about) < 2 or p.row is None or norm_item(p.row.item_no or "") not in A.about or not top.value:
            return ""
        first = {"rate": (K.AGREEMENT, K.RUNNING_BILL), "quantity": (K.RUNNING_BILL, K.AGREEMENT), "amount": (K.RUNNING_BILL,)}[A.want[0]]; names = {"rate": ("rate", "agreed_rate"), "quantity": ("qty_this_bill", "quantity", "qty_agreement"), "amount": ("amount", "agreed_amount")}[A.want[0]]; out = []
        for i, no in A.about.items():
            f = next((f for k in first for q in papers if q.kind == k for r in q.rows if r.item_no and norm_item(r.item_no) == i for n in names if (f := r.figures.get(n)) is not None and f.text), None)
            if i != norm_item(p.row.item_no) and f is not None:
                out.append(f"item {no}: {shown(f)}{'' if sure(f) else ' (not proved yet)'}")
        return f" {len(out)} more {'item fits' if len(out) == 1 else 'items fit'} the question: {'; '.join(out[:6])}{' and others' if len(out) > 6 else ''}." if out else ""

    @staticmethod
    def _say(X: Index, A: Asked, p: Passage, h: Hit, R: list[Hit] = []) -> str:
        if p.kind == "unread":
            return f"{name_of(next(iter(p.figures))).capitalize()} stands on {p.paper.title}, written by hand. It is not read for certain yet; the question is waiting under Questions."
        where = (p.paper.title if p.paper else "a page") + (f", item {p.row.item_no}" if p.row and p.row.item_no else ""); f = p.figures.get(h.value) if h.value else None
        if f is not None:
            return f"{name_of(h.value).capitalize()}: {shown(f)} ({where})." + ("" if sure(f) else " This figure is not proved yet; please look at it.")
        rows = [q for q in dict.fromkeys(x.i for x in R[:4] if x.score >= h.score - .5) if X.P[q].page_id == p.page_id and X.P[q].head == p.head and [a for a, _ in X.P[q].labels] == [a for a, _ in p.labels]] if len(p.labels) > 2 and set(A.words) & {"test", "result"} and not set(W.tokens(p.labels[0][1])) <= set(A.words) else []
        if len(rows) > 1 and (S := [f"{X.P[q].labels[0][1]}: {v}" for q in rows if (v := _result(X.P[q]))]):      # "the result of the cement test" is all its rows
            return f"{'; '.join(S)} ({where}{', ' + p.head.capitalize() if p.head else ''})."
        if (L := asked_of(X, p, A)):
            return f"{'; '.join(f'{a}: {b}' for a, b in L)} ({where})."
        return f'"{p.text[:300]}" ({where}).'

    @staticmethod
    def _differs(X: Index, top: Hit, R: list[Hit]) -> str:
        """The same rate on another paper with another figure: the reader must know."""
        p = X.P[top.i]
        if top.value != "rate" or p.row is None:
            return ""
        same = lambda r: norm_item(r.item_no) == norm_item(p.row.item_no) if p.paper.kind == K.AGREEMENT or p.paper.kind == K.RUNNING_BILL else bool(p.row.figures.get("to")) and bool(r.figures.get("to")) and W.tokens(r.figures["to"].text or "") == W.tokens(p.row.figures["to"].text or "")
        for h in R:
            q = X.P[h.i]
            if q.row is not None and q.paper and q.paper.id != p.paper.id and "rate" in q.figures and q.paper.kind in (K.AGREEMENT, K.RATE_CONTRACT, K.RUNNING_BILL, K.FREIGHT_BILL) and same(q.row) and W.figure(q.figures["rate"].text or "") != W.figure(p.figures["rate"].text or ""):
                return f" {q.paper.title} has another rate: {shown(q.figures['rate'])}."
        return ""

    @staticmethod
    def _linked(X: Index, p: Passage, papers: list[Paper]) -> tuple[list[Found], list[str]]:
        """Other papers that carry the same pipe, invoice, receipt or agreement number."""
        out: list[Found] = []; path = [p.paper.id] if p.paper else []
        for n in LINKS:
            f = p.figures.get(n) or (p.paper.fields.get(n) if p.paper and p.kind == "field" else None)
            if f is None or not f.text or len(re.findall(r"\d", f.text)) < 3:
                continue
            key = re.sub(r"[^\w]", "", f.text).lower()
            for i, q in enumerate(X.P):
                if q.paper and q.paper.id not in path and any(re.sub(r"[^\w]", "", g.text or "").lower() == key for m, g in q.figures.items() if m in LINKS):
                    path.append(q.paper.id); g = next(g for m, g in q.figures.items() if m in LINKS and re.sub(r"[^\w]", "", g.text or "").lower() == key); out.append(Found(page_id=q.page_id, paper_id=q.paper.id, box=g.box or q.box, quote=q.text[:300], p=.9 if sure(g) and sure(f) else .6, why=f"same {name_of(n)} as on {p.paper.title}" if p.paper else f"same {name_of(n)}"))
        return out[:8], path
