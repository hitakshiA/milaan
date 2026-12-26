"""Questions whose answer stands on no page: how much in all, how many, which is the highest, what was billed above the measured quantity.

A search for text finds pages, not totals, and a language model that adds up twenty figures makes mistakes nobody sees. So the work is divided:
  1. the question becomes a small plan: what to do (add up, count, highest, lowest, average, compare, list), with which figures, of which item, on which kind of paper
  2. plain code carries the plan out over the checked papers. Every row it uses is part of the answer, with its page and box
  3. an answer is "proven" only when every figure in it is. If some are open, the proven part and the open rows are told apart
The plan comes from the words of the question, by rules for English, Hindi, Marathi and Hindi typed in English letters. Patram was tried for this step as well: 28 of 57 plans right, the rules 57 of 57 (tests/search/worked.py), so it is not used here."""
from __future__ import annotations
import re
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from decimal import ROUND_HALF_UP, Decimal
from difflib import get_close_matches
from ..links import norm_item, norm_unit
from ..types import Answer, Figure, Found, Paper, PaperKind as K, Row, State, Step, Worked, WorkedRow
from . import words as W
from .passages import name_of, shown, sure

OPS = ("sum", "count", "highest", "lowest", "average", "compare", "list", "gap")
WHAT = ("quantity", "amount", "rate", "length", "breadth", "depth", "weight", "strength", "items", "rows", "pages", "papers", "open")
KINDS = {"bill": (K.RUNNING_BILL, K.FREIGHT_BILL), "book": (K.MEASUREMENT_BOOK,), "agreement": (K.AGREEMENT, K.RATE_CONTRACT), "invoice": (K.INVOICE,), "test": (K.TEST_REPORT,), "receipt": (K.LORRY_RECEIPT,), "last bill": (K.LAST_BILL,)}
QTY = ("qty_this_bill", "quantity", "weight"); MADE = {"bill": "bill_line", "agreement": "rate_line", "invoice": "invoice_line", "test": "test_line"}
SAY = {"bill": "the bill", "book": "the measurement book", "agreement": "the agreement", "invoice": "the invoices", "test": "the test reports", "receipt": "the lorry receipts", "last bill": "the bill before"}


@dataclass
class Plan:
    op: str
    what: str
    on: str | None = None                                     # bill, book, agreement, invoice, test, receipt
    items: list[str] = field(default_factory=list)
    about: list[str] = field(default_factory=list)            # words an item's description must hold: pipe, steel
    unit: str | None = None
    against: str | None = None                                # measured, agreed: for "compare"
    sign: int = 1                                             # 1: billed above it, -1: below it, 0: any difference
    limit: tuple[str, Decimal] | None = None                  # only figures "above" or "below" this
    firm: bool = True                                         # it says "in all" or "total" in so many words
    by: str = "words"

    def key(self) -> tuple:
        return self.op, self.what, self.on, tuple(sorted(self.items)), self.unit, self.against, self.sign if self.op == "compare" else 0, self.limit

    def told(self) -> str:
        """The plan in one plain sentence."""
        of = (f" of item {', '.join(self.items)}" if self.items else "") + (f" about {' '.join(self.about)}" if self.about else "") + (f" in {self.unit}" if self.unit else ""); on = "" if not self.on else f" {SAY[self.on]}" if self.op == "count" and self.what == "papers" else f" in {SAY[self.on]}"
        if self.op == "gap":
            return "Take the total of the bill from the total of the agreement"
        if self.op == "compare":
            return f"Compare the billed {self.what} with the {self.against} one, line by line, and keep the lines where the bill is {'higher' if self.sign > 0 else 'lower' if self.sign < 0 else 'different'}"
        return {"sum": f"Add up every {self.what}", "count": f"Count the {self.what}" if self.what not in ("papers", "open") or not self.on else "Count" if self.what == "papers" else "Count the figures that are still open", "highest": f"Find the highest {self.what}", "lowest": f"Find the lowest {self.what}", "average": f"Average every {self.what}", "list": f"List every {self.what}"}[self.op].replace("Count the open", "Count the figures that are still open") + of + on + (f", only {self.limit[0]} {self.limit[1]}" if self.limit else "")


# the plan, from the words of the question -------------------------------------------
_ALL = r"\bin all\b|\ball ?together\b|\baltogether\b|\boverall\b|\btotal\b|\bsum\b|\badd(?:ed)? up\b|\bcombined\b|कुल|एकूण|बेरीज|जोड़|मिलाकर|मिळून|\bkul\b|\bekun\b|\bmilakar\b|\bmilun\b"
_MANY = r"\bhow many\b|\bnumber of\b|\bcount\b|कितने|कितनी|किती|\bkitne\b|\bkitni\b|\bkiti\b"
_HIGH = r"\bhighest\b|\blargest\b|\bbiggest\b|\bmost expensive\b|\bcostliest\b|\bmaximum\b|\bgreatest\b|\bmost money\b|\bcosts? (?:us )?(?:the )?most\b|\blongest\b|\bdeepest\b|\btop\b|सबसे (?:ज्यादा|ज़्यादा|अधिक|बड़|महंग|महँग|लंब)|सर्वात (?:जास्त|मोठ|महाग|लांब)|सर्वाधिक|\bsabse (?:jyada|zyada|bada|badi|mehnga|mehngi)\b|\bsarvat (?:jast|motha|mothi|mahag)\b"
_LOW = r"\blowest\b|\bsmallest\b|\bcheapest\b|\bminimum\b|\bleast\b|\bshortest\b|सबसे (?:कम|छोट|सस्त)|सर्वात (?:कमी|लहान|स्वस्त)|\bsabse (?:kam|chota|choti|sasta|sasti)\b|\bsarvat (?:kami|lahan|swasta)\b"
_MEAN = r"\baverage\b|\bmean\b|औसत|सरासरी|\bausat\b|\bsarasari\b"
_OVER = r"\bmore than\b|\bmore\b[^?.]{1,30}\bthan\b|\babove\b|\bexceed\w*\b|\bhigher than\b|\bover\b(?! (?:the|this|our|an?)\b)|\bgreater than\b|\bbeyond\b|\bin excess\b|\bextra\b|(?<!सब)से (?:ज्यादा|ज़्यादा|अधिक)|पेक्षा (?:जास्त|अधिक)|\bse (?:jyada|zyada|adhik)\b|\bpeksha (?:jast|jaast)\b"
_UNDER = r"\bless than\b|\bless\b[^?.]{1,30}\bthan\b|\bbelow\b|\blower than\b|\bunder\b(?! (?:the|this|our|an?|item)\b)|\bfewer than\b|(?<!सब)से कम|पेक्षा कमी|\bse kam\b|\bpeksha kami\b"
_DIFF = r"\bdiffer\w*\b|\bnot match\w*\b|\bmismatch\w*\b|\bdo(?:es)? not agree\b|\bunequal\b|फरक|अंतर|\bfarak\b|\bantar\b|\bcompare\b|\bmatch\b"
_GAP = r"\bhow much (?:more|less|higher|lower|bigger|smaller)\b|\bdifference between\b|\bhow far\b|कितना (?:ज्यादा|ज़्यादा|अधिक|कम)|कितने (?:से )?(?:ज्यादा|ज़्यादा|अधिक|कम)|किती (?:जास्त|कमी)|\bkitna (?:jyada|zyada|kam)\b"
_MEASURED = r"measur\w*|\bbook\b|\bmb\b|मोज[ऀ-ॿ]*|माप[ऀ-ॿ]*|\bmap\b|\bmoj\w*"
_AGREED = r"\bagree\w*\b|\bcontract\b|\btender\w*\b|\bestimat\w*\b|\bsanction\w*\b|\border\w*\b|करार[ऀ-ॿ]*|अनुबंध|निविदा|\bkarar\w*\b|\banubandh\b"
_BILLED = r"\bbill\w*\b|\bclaim\w*\b|\bcharg\w*\b|बिल[ऀ-ॿ]*|देयक[ऀ-ॿ]*|\bdeyak\w*\b"
_OPEN = r"\bopen\b|\bnot (?:yet )?(?:proven|proved|sure|settled)\b|\bunproven\b|\bunsettled\b|\bdoubtful\b|\bstill (?:to be )?(?:checked|open)\b"
_ASKED = r"\bhow much (?:is|was) (?:the |this |our )?(?:\w+ )?bill\s*\??$|\bhow much (?:is|was|does|did|do|has) (?:(?:the|this|our|they|he|she|it) ?)?(?:contractor |bill |builder )?(?:ask(?:ing|ed)?(?: for)?|claim(?:ed|ing|s)?|bill(?:ed|ing)?|charg(?:e|es|ed|ing))\s*\??$|\bbill (?:come|amount|add)s?(?: up)? to\s*\??$"      # the whole bill, asked without the word total
_WHICH = r"\bwhich\b|\blist\b|\bshow\b|\bwhat all\b|\bany\b|\bis there\b|\bare there\b|कौन|किन|कोणत|कोणती|\bkaun\w*\b|\bkonat\w*\b|\bkonti\b"
COUNTED = {"items": r"\bitems?\b|मद|बाब[ऀ-ॿ]*|\bmad\b|\bbab\w*\b", "rows": r"\b(?:rows?|lines?|entries|entry|measurements)\b|पंक्ति[ऀ-ॿ]*|ओळी|नोंदी", "pages": r"\bpages?\b|\bsheets?\b|\bleaves\b|पन्ने|पृष्ठ[ऀ-ॿ]*|पाने|\bpanne\b|\bpane\b", "papers": r"\bpapers?\b|\bdocuments?\b|\bfiles?\b|\binvoices?\b|\bbills\b|\bbooks\b|\breports?\b|\breceipts?\b|बीजक[ऀ-ॿ]*|रिपोर्ट|अहवाल[ऀ-ॿ]*|कागज[ऀ-ॿ]*|कागद[ऀ-ॿ]*|दस्तावेज[ऀ-ॿ]*|\bkagaz\b|\bkagad\w*\b"}
UNIT = {"cum": r"\bcum\b|\bcubic met\w+|\bcu\.? ?m\b|घन ?मी[ऀ-ॿ]*", "sqm": r"\bsq\.? ?m\w*\b|\bsquare met\w+|चौ\.? ?मी[ऀ-ॿ]*|वर्ग ?मी[ऀ-ॿ]*", "m": r"\brmt\b|\brunning met\w+|\bmet(?:re|er)s?\b|(?<!घन )(?<!वर्ग )(?<!चौ )मीटर", "kg": r"\bkgs?\b|\bkilo\w*|किलो[ऀ-ॿ]*", "mt": r"\btonnes?\b|\btons?\b|टन", "nos": r"\bnos\b|\bpieces\b|नग"}
SIZE = {"length": r"\blengths?\b|लंबाई|लांबी|\blambai\b|\blambi\b", "breadth": r"\b(?:breadths?|widths?)\b|चौड़ाई|रुंदी", "depth": r"\b(?:depths?|heights?|thickness)\b|गहराई|खोली|उंची|जाडी"}
EMPTY = set("quantity amount total rate number item bill book agreement measured billed work paper page date length breadth depth weight limit paid contractor invoice test report receipt certified carried last percent months".split()) | set("much many claimed claim money charged charge cost costs costing spent used laid done executed file whole entire line lines row rows entry highest lowest largest biggest smallest average mean above below more less than over under differ difference different compare exceed exceeds exceeding measurement measurements measure agreed sum up together altogether overall count open proven list every each same per single one value values figure figures counted most expensive cheapest there anything job project site also only between bills books papers pages items documents invoices reports receipts sheets longest shortest deepest kept recorded written billing contract tender quantities amounts rates extra excess first second third where when come comes makes make among doe strength cube test weight get got".split())


def plan(q: str, papers: list[Paper]) -> Plan | None:
    """What is to be worked out, or nothing when the question asks for something that stands on a page."""
    t = W.days(q.translate(W.DIGITS)).lower(); has = lambda p: re.search(p, t) is not None; have = {k for k, v in KINDS.items() if any(p.kind in v for p in papers)}
    if has(r"\b(?:which|what|on) pages?\b|\bwhere (?:is|does|can)\b|किस (?:पन्ने|पृष्ठ)|कोणत्या पान|\bkis panne\b") and not has(_OVER):      # asks for a place, not for a sum
        return None
    items = [m[1] for m in re.finditer(r"(?:items?|बाब|मद|\bbab|\bmad)\s*(?:no\.?s?|numbers?|क्र\.?|नंबर)?\s*(\d{1,3}(?:\s*(?:,|and|to|-|&|से|ते|और|व|आणि)\s*\d{1,3})*)\b", t)]
    many: list[str] = []
    for x in items:
        n = [int(y) for y in re.findall(r"\d+", x)]; many += [str(i) for i in range(n[0], n[1] + 1)] if len(n) == 2 and re.search(r"to|-|से|ते", x) and n[0] < n[1] < n[0] + 60 else [str(i) for i in n]
    size = next((k for k, p in SIZE.items() if has(p)), None); money = has(r"\bamounts?\b|\bmoney\b|\brupees?\b|\brs\b|₹|\bcosts?\b|\bvalue\b|\bexpensive\b|\bcostliest\b|\bcheapest\b|\bspen[td]\b|राशि|रक्कम|रकम|रुपय[ऀ-ॿ]*|रुपए|पैसे|\brakk?am\b|\brashi\b|\brupaye\b|\bpaise?\b|\bpaisa\b|महंग|महाग|\bmehng"); rate = has(r"\brates?\b|\bprices?\b|भाव|दर\b|रेट|\bbhav\b|\bdar\b"); strong = has(r"\bstrength\b|ताकद|मजबूती"); weight = has(r"\bweights?\b|वजन|भार\b|\bvajan\b|\bwajan\b")
    qty = has(r"\bquantit\w*|\bqty\b|\bmeasured\b|मात्रा|परिमाण|माप[ाी]|नाप[ाी]|मोजल|\bmatra\b|\bpariman\b"); unit = next((k for k, p in UNIT.items() if has(p)), None); over, under, diff = has(_OVER), has(_UNDER), has(_DIFF)
    said = [k for k, p in (("invoice", r"invoice|बीजक|इनवॉइस|\bbijak\b"), ("test", r"\btests?\b|\bcubes?\b|चाचणी|परीक्षण|जांच|क्यूब"), ("receipt", r"\breceipts?\b|\blr\b|पावती|बिल्टी|रसीद"), ("agreement", _AGREED), ("book", _MEASURED), ("bill", _BILLED)) if has(p)]; named = said; said = [k for k in said if k in have or k in ("bill", "book", "agreement")]
    n = re.search(rf"(?:{_OVER}|{_UNDER})\s*(?:rs\.?|₹|rupees)?\s*(\d[\d,]*(?:\.\d+)?)|(\d[\d,]*(?:\.\d+)?)\s*(?:rs\.?|₹|rupees|रुपय[ऀ-ॿ]*|रुपए|\w{{0,6}})?\s*(?:{_OVER}|{_UNDER})", t); limit = (("above" if over else "below"), Decimal((n[1] or n[2]).replace(",", ""))) if n and (over or under) else None
    what = "strength" if strong else "rate" if rate else "amount" if money else size if size and not (qty and not has(_HIGH) and not has(_LOW)) else "weight" if weight and "receipt" in said + list(have) else "quantity"
    if "bill" in have and has(_ASKED) and not (many or rate or qty or unit or size or over or under or diff):
        return Plan("sum", "amount", "bill", [], [], None, firm=True)
    if not many and not rate and not qty and {"bill", "agreement"} <= set(said) & have and not has(_WHICH) and has(_GAP):      # one total against the other, not item by item
        return Plan("gap", "amount", "bill", against="agreed")
    # compare two papers
    pair = {"book": "measured", "agreement": "agreed"}; other = next((k for k in ("book", "agreement") if k in said), None)
    if limit is None and (over or under or diff) and ("bill" in said and other or other and not has(_BILLED) and has(r"\bmore than\b|\bexceed\w*|\bhigher than\b|\bgreater than\b|\bless than\b|\blower than\b|पेक्षा|(?<!सब)से (?:ज्यादा|ज़्यादा|अधिक|कम)|\bse (?:jyada|zyada|adhik|kam)\b|\bpeksha\b")) and not (has(_ALL) and not over and not under and not diff):
        if other == "book" and "agreement" in said and "bill" not in said and "agreement" in have:
            return None
        return Plan("compare", "rate" if rate else "amount" if money else "quantity", "bill", many, [], unit, "agreed" if rate else pair[other], 1 if over else -1 if under else 0)
    on = next((k for k in said if k in have), None) if said else None
    if on == "agreement" and "bill" in said and what == "amount":
        on = "bill"
    if on is None and said and not any(k in have for k in said):
        return None
    many_ = has(_MANY); thing = None
    if many_:
        m = re.search(_MANY, t); after = t[m.end():m.end() + 40]; order = sorted((x.start(), k) for k, p in COUNTED.items() if (x := re.search(p, after))); thing = order[0][1] if order and order[0][0] < 22 else None
        if has(_OPEN) and re.search(r"figure|row|line|question|entr", t):
            return Plan("count", "open", on)
    op = "highest" if has(_HIGH) else "lowest" if has(_LOW) else "average" if has(_MEAN) else "count" if thing else "sum" if has(_ALL) or many_ and (unit or qty or money) or re.search(r"\bhow much\b|कितन[ाी]|किती|\bkitn[ai]\b|\bkiti\b", t) and (qty or money or unit or size) else "list" if has(_WHICH) and limit else None
    if op is None and many and qty and what == "quantity" and not {"invoice", "test", "receipt"} & set(said):
        op = "sum"                                            # "the quantity of item 26" is its total, not one of its rows
    if op is None:
        return None
    rest = re.sub("|".join(f"(?:{p})" for p in (r"\brunning (?=(?:account )?bill)", _ALL, _MANY, _HIGH, _LOW, _MEAN, _OVER, _UNDER, _DIFF, _WHICH, _MEASURED, _AGREED, _BILLED, *COUNTED.values(), *UNIT.values(), *SIZE.values())), " ", q.translate(W.DIGITS).lower())
    left = [w for w in dict.fromkeys(W.content(rest)) if w not in EMPTY and len(w) > 2 and not re.search(r"\d", w) and w not in W.SAME.get("total", "").split()]; ab = _about(left, papers)
    if not many and unheard(left, papers):                    # "the coffee machine" where the file knows machines but no coffee: a sum over the machines would be proven, and the wrong answer
        return None
    if op == "count":
        if thing == "papers":
            on = next((k for k in ("invoice", "test", "receipt", "book", "bill", "agreement") if k in named), None)
        return Plan("count", thing, on or ("bill" if thing == "items" and "bill" in have else None), many, ab, unit, limit=limit)
    if on is None:
        on = {"strength": "test", "rate": "agreement" if "agreement" in have else "bill", "amount": "bill"}.get(what) or ("book" if what in SIZE or "book" in have and qty and not has(_BILLED) else "bill" if "bill" in have else next(iter(sorted(have)), None))
    if on not in have:
        on = next((k for k in ("bill", "invoice", "book", "agreement", "receipt") if k in have), None)
    if op == "sum" and what == "quantity" and not (qty or unit or size or many or ab) and on in ("bill", "invoice", "last bill"):
        what = "amount"                                       # "the total of the bill" is its money. Its quantities are of different things and have no sum
    if on is None:
        return None
    if left and not ab and not many:                          # it speaks of something no item of this file speaks of: the search must say so, not a sum over everything
        return None
    return Plan(op, what, on, many, ab, unit, limit=limit, firm=has(_ALL))


PLAIN = set("pay payable payment due need needed required want know calculate compute complete completed finish finished till until now far today actual actually exact exactly approximately roughly around currently current thing things something amounting come came total totals full fully together share part".split())      # words that carry no thing


def unheard(left: list[str], papers: list[Paper]) -> list[str]:
    """Words of the question that stand nowhere in the file, not even spelled a little differently."""
    left = [w for w in left if w not in PLAIN and not w.startswith("पुस्तक")]
    if not left: return []
    known = {w for p in papers for t in (p.title, p.party, p.number, *(f.text for f in p.fields.values()), *(x for r in p.rows for x in (r.description, *(f.text for f in r.figures.values())))) if t for w in W.tokens(t)}
    return [w for w in left if w not in known and not get_close_matches(w, known, 1, .8)]


def _about(left: list[str], papers: list[Paper]) -> list[str]:
    known = {w for p in papers for r in p.rows if r.description for w in W.tokens(r.description)}; return [w for w in left if w in known]


# the plan, carried out ----------------------------------------------------------------
@dataclass
class Line:
    """One row that takes part."""
    paper: Paper
    row: Row | None
    fig: Figure | None
    label: str
    value: Decimal | None = None
    unit: str = ""
    more: str = ""


def _rows(P: Plan, papers: list[Paper]) -> list[tuple[Paper, Row]]:
    want = {i for i in P.items}; out = []; words = _named(papers)
    for p in papers:
        if P.on and p.kind not in KINDS[P.on]:
            continue
        for r in p.rows:
            if r.kind in ("struck_out", "heading") or want and norm_item(r.item_no) not in want:
                continue
            if P.about:
                has = set(W.tokens(r.description)) | words.get(norm_item(r.item_no) or "", set())
                if not all(w in has for w in P.about):
                    continue
            out.append((p, r))
    return out


def _named(papers: list[Paper]) -> dict[str, set[str]]:
    """What each item is about, from the agreement and the bill: the rows of a book only carry its number."""
    out: dict[str, set[str]] = defaultdict(set)
    for p in papers:
        if p.kind in (K.AGREEMENT, K.RUNNING_BILL):
            for r in p.rows:
                if r.item_no and r.description:
                    out[norm_item(r.item_no)] |= set(W.tokens(r.description))
    return out


def _unit_of(p: Paper, r: Row, units: dict[str, str]) -> str:
    return next((f.unit for f in r.figures.values() if f.unit and f.field in (*QTY, "rate")), None) or units.get(norm_item(r.item_no) or "", "")


def _units(papers: list[Paper]) -> dict[str, str]:
    out: dict[str, str] = {}
    for p in sorted(papers, key=lambda p: p.kind != K.AGREEMENT):
        for r in p.rows:
            u = next((f.unit for f in r.figures.values() if f.unit), None)
            if r.item_no and u:
                out.setdefault(norm_item(r.item_no), u)
    return out


def _measured(papers: list[Paper], rows: list[tuple[Paper, Row]], units: dict[str, str]) -> list[Line]:
    """What the book says for each item: its own final figure where there is one, else the rows."""
    by: dict[str, list[tuple[Paper, Row]]] = defaultdict(list); out = []
    for p, r in rows:
        by[norm_item(r.item_no) or ""].append((p, r))
    for i, L in by.items():
        T = [(p, r) for p, r in L if r.kind == "total" and "total" in r.figures]; last = next(((p, r) for b in ("limited", "net", None, "other_book", "gross") for p, r in reversed(T) if r.basis == b), None)
        if last:
            p, r = last; f = r.figures["total"]; out.append(Line(p, r, f, f"Item {r.item_no}, {'measured in another book' if r.basis == 'other_book' else 'total'}" if r.item_no else "Total", f.value, _unit_of(p, r, units)))
        else:
            for p, r in L:
                if r.kind == "measurement" and "quantity" in r.figures:
                    f = r.figures["quantity"]; less = r.basis == "deduction" or (f.value is not None and f.value < 0); out.append(Line(p, r, f, f"Item {r.item_no}, {r.description[:60]}" if r.item_no else r.description[:60] or "Row", f.value, _unit_of(p, r, units)))
    return out


def lines(P: Plan, papers: list[Paper]) -> list[Line]:
    """Every figure the plan speaks of."""
    units = _units(papers); R = _rows(P, papers); out: list[Line] = []; name = lambda p, r: (f"Item {r.item_no}" if r.item_no else "") + (", " if r.item_no and r.description else "") + r.description[:70] or p.title
    if P.what in SIZE:
        out = [Line(p, r, f, name(p, r), f.value, "m") for p, r in R if r.kind == "measurement" and (f := r.figures.get(P.what)) is not None]
    elif P.what == "strength":
        out = [Line(p, r, f, name(p, r), f.value, f.unit or "") for p, r in R if (f := next((r.figures[n] for n in ("strength", "yield_strength", "tensile_strength") if n in r.figures), None)) is not None]
    elif P.on == "book" and P.what == "quantity":
        out = _measured(papers, R, units)
    elif P.what == "weight" and P.on == "receipt":
        out = [Line(p, None, p.fields["weight"], p.title, p.fields["weight"].value, p.fields["weight"].unit or "") for p in papers if p.kind in KINDS["receipt"] and "weight" in p.fields]
    else:
        names = {"quantity": QTY if P.on != "agreement" else ("qty_agreement", "quantity"), "amount": ("amount",) if P.on != "agreement" else ("agreed_amount", "amount"), "rate": ("rate", "agreed_rate"), "weight": ("weight", "quantity")}[P.what]
        for p, r in R:
            f = next((r.figures[n] for n in names if n in r.figures), None)
            if f is not None and (P.on not in MADE or r.kind == MADE[P.on] or r.kind == "book_amount"):
                out.append(Line(p, r, f, name(p, r), f.value, (_unit_of(p, r, units) if P.what in ("quantity", "rate") else "")))
        if not out and P.on in ("invoice", "receipt") and P.what == "amount":      # papers without lines: their totals
            out = [Line(p, None, p.fields["total"], p.title, p.fields["total"].value) for p in papers if p.kind in KINDS[P.on] and "total" in p.fields]
    if P.unit:
        out = [l for l in out if norm_unit(l.unit) == P.unit]
    if P.limit:
        out = [l for l in out if l.value is not None and (l.value > P.limit[1] if P.limit[0] == "above" else l.value < P.limit[1])]
    return out


def money(v: Decimal, what: str) -> str:
    """12,34,567.80 as it is written here."""
    q = v.quantize(Decimal(".01"), ROUND_HALF_UP); s, d = f"{abs(q):.2f}".split("."); head, tail = s[:-3], s[-3:]; head = re.sub(r"(?<=\d)(?=(\d\d)+$)", ",", head); return ("-" if q < 0 else "") + (f"Rs {head + ',' if head else ''}{tail}.{d}" if what == "amount" else f"{q:f}")


COINS = {"US$": r"US\s?\$|\bUSD\b", "EUR": r"€|\bEUR\b", "GBP": r"£|\bGBP\b", "AED": r"\bAED\b"}
RUPEES = re.compile(r"₹|\bRs\b|\bINR\b|rupee|रुपय|रुपए|रु\.", re.I)


def other_money(a: Answer, words: str) -> Answer:
    """The same answer in the money its papers name: an export invoice in dollars is not answered in rupees. A paper that names rupees as well stays in rupees."""
    coin = None if RUPEES.search(words) else next((c for c, p in COINS.items() if re.search(p, words)), None)
    if not coin:
        return a
    say = lambda t: re.sub(r"\bRs ([\d,]+\.\d\d)", lambda m: f"{coin} {Decimal(m[1].replace(',', '')):,}", t); w = a.worked
    return a.model_copy(update={"text": say(a.text), "worked": w and w.model_copy(update={"unit": coin if w.unit == "Rs" else w.unit, "shown": say(w.shown)})})


def _name(u: str) -> str:
    return {"cum": "cubic metres", "sqm": "square metres", "m": "metres", "mt": "tonnes", "kg": "kg", "nos": "pieces"}.get(norm_unit(u) or "", u)


def carry_out(P: Plan, papers: list[Paper], q: str = "", check=None) -> Answer | None:
    """The answer, with every row that went into it. None when this file has nothing the plan could work on."""
    a = _carry_out(P, papers, q, check)
    if a is None or a.worked is None or P.what in ("papers", "pages", "open"): return a
    on = {r.paper_id for r in a.worked.rows} | {f.paper_id for f in a.found}; short = [f"page {p.page_ids.index(g) + 1} of {p.title}" for p in papers if p.id in on for g in p.page_ids if g in p.short_pages]
    if not short: return a
    kind = {"sum": "a part of the total", "count": "a count of the rows that were read", "average": "the average of the rows that were read"}.get(P.op, "worked out from the rows that were read"); why = f"A row is missing in what was read on {' and '.join(short[:3])}, so this is {kind} and not the whole."
    return a.model_copy(update={"text": f"{why} {a.text}", "worked": a.worked.model_copy(update={"status": "partly", "part": why})})


def _carry_out(P: Plan, papers: list[Paper], q: str, check) -> Answer | None:
    steps = [Step(name="Understood", text=P.told() + ".")]
    if P.op == "count":
        return _count(P, papers, q, steps)
    if P.op == "compare":
        return _compare(P, papers, q, steps, check)
    if P.op == "gap":
        return _gap(papers, q, steps)
    L = lines(P, papers)
    if not L:
        return _elsewhere(P, papers, q, steps)
    if P.op == "list" or P.op in ("highest", "lowest"):
        V = [l for l in L if l.value is not None]
        if not V:
            return None
        gone = [l for l in V if l.value == 0]
        if P.op == "lowest" and P.what in ("amount", "quantity") and len(gone) < len(V):      # items that were not carried out are no small amounts
            V = [l for l in V if l.value != 0]
        else:
            gone = []
        V.sort(key=lambda l: l.value, reverse=P.op != "lowest"); blind = [l for l in L if l.value is None]
        if P.op == "list":
            ok = all(sure(l.fig) for l in V); return _answer(q, f"{len(V)} {'line' if len(V) == 1 else 'lines'} with {P.what} {P.limit[0]} {money(P.limit[1], P.what)}." if P.limit else f"{len(V)} lines.", V, "proven" if ok and not blind else "partly", steps, Decimal(len(V)), "lines")
        top = V[0]; open_ = [l for l in L if not sure(l.fig)]; ok = not open_ and not blind; same = [l for l in V if l.value == top.value]
        t = f"The {P.op} {P.what} is {money(top.value, P.what)}{' per ' + _one(top.unit) if P.what == 'rate' and top.unit else ' ' + _name(top.unit) if top.unit and P.what != 'amount' else ''}: {top.label} ({top.paper.title})" + (f", and {len(same) - 1} more with the same figure" if len(same) > 1 else "") + "."
        t += "" if ok else f" {len(open_)} of the {len(L)} figures compared {'is' if len(open_) == 1 else 'are'} not proven yet, so this can still change." if sure(top.fig) else " This figure itself is not proven yet; please look at it."
        t += f" {len(gone)} lines with nothing billed were left out." if gone else ""
        steps.append(Step(name="Worked out", text=f"{len(L)} figures compared")); return _answer(q, t, V[:max(5, len(same))], "proven" if ok else "partly", steps, top.value, "Rs" if P.what == "amount" else f"per {_one(top.unit)}" if P.what == "rate" and top.unit else top.unit)
    if P.op == "sum" and P.on == "book" and P.what == "quantity" and len(P.items) == len(L) == 1 and L[0].row and L[0].row.kind == "total" and L[0].value is not None:      # the book's own final figure for this item
        l = L[0]; b = next((Line(p, r, f, f"Item {r.item_no}", f.value, f.unit or l.unit) for p in papers if p.kind == K.RUNNING_BILL for r in p.rows if r.item_no and norm_item(r.item_no) == norm_item(l.row.item_no) and (f := r.figures.get("qty_this_bill")) and sure(f)), None); steps.append(Step(name="Worked out", text="The last figure the book gives for this item")); say = lambda x: f"{money(x.value, 'quantity')}{' ' + _name(x.unit) if x.unit else ''}"
        if sure(l.fig):
            return _answer(q, f"Item {l.row.item_no}: {say(l)} in all ({l.paper.title}).", [l], "proven", steps, l.value, l.unit)
        if b:                                                 # the book's total is still open: the bill's own figure, and what is missing
            return _answer(q, f"Item {b.row.item_no}: {say(b)} on the bill ({b.paper.title}). The total in the measurement book is not proved yet.", [b, l], "partly", steps, b.value, b.unit)
        return _answer(q, f"Item {l.row.item_no}: {say(l)} in all ({l.paper.title}). This figure is not proved yet; please look at it.", [l], "partly", steps, l.value, l.unit)
    if P.op == "sum" and len(L) == 1 and not P.firm:          # one line is no sum: it stands on the page, and the search finds it there
        return None
    if P.what == "quantity" and not (P.items or P.about or P.unit) and len({norm_unit(l.unit) for l in L}) > 1:      # metres and cubic metres of everything make no answer to anything
        return None
    # add up or average: only what has the same unit
    G: dict[str, list[Line]] = defaultdict(list)
    for l in L:
        G[norm_unit(l.unit) or "" if P.what in ("quantity", "rate") else ""].append(l)
    T, used, value, status = [], [], None, "proven"
    for u, M in sorted(G.items(), key=lambda x: -len(x[1])):
        one = {l.value for l in M}; no = list(dict.fromkeys(l.row.item_no for l in M if l.row and l.row.item_no))
        if P.op == "sum" and P.what == "quantity" and len(no) == len(M) > 1 and len(one) == 1 and None not in one:      # supplied, laid, tested: the same metres, priced once for each kind of work
            v = one.pop(); un = f" {_name(M[0].unit)}" if M[0].unit else ""; ok = all(sure(l.fig) for l in M); value = value if value is not None else v; status = status if ok else "partly"; used += M
            T.append(f"{money(v, P.what)}{un}. The same quantity stands in {len(M)} lines (item {', '.join(no)}), one for each kind of work, so it was not added up." + ("" if ok else " It is not proven in every line yet.")); continue
        good, bad = [l for l in M if l.value is not None and sure(l.fig)], [l for l in M if l.value is None or not sure(l.fig)]; s = sum((l.value for l in good), Decimal(0)); guess = s + sum((l.value for l in bad if l.value is not None), Decimal(0)); dark = sum(l.value is None for l in bad); un = f" {_name(M[0].unit)}" if M[0].unit and P.what != "amount" else ""
        if P.op == "average":
            V = [l.value for l in M if l.value is not None]
            if not V:
                continue
            m = sum(V) / len(V); value = value if value is not None else m; T.append(f"The average {P.what} is {money(m, P.what)}{' per ' + _one(M[0].unit) if P.what == 'rate' and M[0].unit else un} over {len(V)} {'figure' if len(V) == 1 else 'figures'}" + (f", {len(bad)} of them not proven yet" if bad else ", all proven") + ".")
        elif not bad:
            value = value if value is not None else s; T.append(f"{money(s, P.what)}{un}, from {len(M)} {'line' if len(M) == 1 else 'lines'}, every figure proven.")
        else:
            value = value if value is not None else guess; T.append(f"{money(s, P.what)}{un} proven in {len(good)} of {len(M)} lines. " + (f"With the likely readings of the open {'one' if len(bad) == 1 else str(len(bad))} it is {money(guess, P.what)}{un}." if guess != s else "") + (f" {dark} can't be read." if dark else ""))
        status = "partly" if bad else status; used += M
    if not T:
        return None
    if P.op == "sum" and P.what == "amount" and P.on in ("bill", "last bill") and not P.items and not P.about and not P.unit and not P.limit:
        T += _against_total(L, papers, P.on)
    steps.append(Step(name="Worked out", text=f"{len(used)} figures {'averaged' if P.op == 'average' else 'added up'} by plain arithmetic, to the last paisa")); return _answer(q, " ".join(T) if len(T) == 1 or P.what == "amount" else f"{len(G)} different units, so there is no single total. " + " ".join(T), used, status, steps, value if len(G) == 1 else None, "" if len(G) > 1 else "Rs" if P.what == "amount" else f"per {_one(L[0].unit)}" if P.what == "rate" and L[0].unit else L[0].unit)


def _gap(papers: list[Paper], q: str, steps: list[Step]) -> Answer | None:
    """The total of the agreement against the total of the bill."""
    T = {}
    for k in ("bill", "agreement"):
        for p in papers:
            if p.kind in KINDS[k] and "total" in p.fields and p.fields["total"].value is not None:
                T.setdefault(k, Line(p, None, p.fields["total"], f"{p.title}, total", p.fields["total"].value))
    if len(T) < 2:
        return None
    b, a = T["bill"], T["agreement"]; d = a.value - b.value; ok = sure(a.fig) and sure(b.fig); steps.append(Step(name="Worked out", text="One total taken from the other"))
    return _answer(q, f"The agreement is {money(a.value, 'amount')} in all, the bill {money(b.value, 'amount')}. " + ("They are the same." if not d else f"The {'agreement' if d > 0 else 'bill'} is {money(abs(d), 'amount')} higher.") + ("" if ok else " A total is not proved yet; please look at it."), [a, b], "proven" if ok else "partly", steps, abs(d), "Rs")


def _elsewhere(P: Plan, papers: list[Paper], q: str, steps: list[Step]) -> Answer | None:
    """The item exists, but not on the paper that was asked for."""
    if len(P.items) != 1 or not P.on or any(norm_item(r.item_no) == P.items[0] for p in papers if p.kind in KINDS[P.on] for r in p.rows):
        return None
    H = [(p, r) for p in papers for r in p.rows if norm_item(r.item_no) == P.items[0] and r.kind != "struck_out"]
    if not H or not any(p.kind in KINDS[P.on] for p in papers):
        return None
    where = list(dict.fromkeys(p.title for p, _ in H)); steps.append(Step(name="Worked out", text=f"Item {P.items[0]} looked for in {SAY[P.on]}")); a = _answer(q, f"Item {P.items[0]} is not in {SAY[P.on]}. It stands in: {', '.join(where[:4])}.", [Line(p, r, next(iter(r.figures.values()), None), f"Item {r.item_no}, {r.description[:60]}") for p, r in H[:4]], "partly", steps); a.not_found = True; a.worked = None; return a


def _one(u: str) -> str:
    return {"cum": "cubic metre", "sqm": "square metre", "m": "metre", "mt": "tonne", "kg": "kg", "nos": "piece"}.get(norm_unit(u) or "", u)


def _against_total(L: list[Line], papers: list[Paper], on: str) -> list[str]:
    s = sum((l.value for l in L if l.value is not None), Decimal(0)); t = next((p.fields["total"] for p in papers if p.kind in KINDS[on] and "total" in p.fields), None)
    if t is None or t.value is None:
        return []
    if t.state != State.ACCEPT:
        return ["The total written on the bill is still unclear, so it is not compared."]
    return [f"The bill writes the same total."] if abs(t.value - s) < 1 else [f"The bill itself writes {money(t.value, 'amount')} as its total."]


def _count(P: Plan, papers: list[Paper], q: str, steps: list[Step]) -> Answer | None:
    if P.what == "open":
        L = [Line(p, r, f, (f"Item {r.item_no}, " if r and r.item_no else "") + name_of(f.field), f.value) for p in papers if not P.on or p.kind in KINDS[P.on] for r, f in [*((None, f) for f in p.fields.values()), *((r, f) for r in p.rows if r.kind != "struck_out" for f in r.figures.values())] if f.state in (State.REVIEW, State.CANNOT_READ)]
        steps.append(Step(name="Worked out", text="Every figure without a proof counted")); return _answer(q, f"{len(L)} figures are still open{' in ' + SAY[P.on] if P.on else ''}.", L, "proven", steps, Decimal(len(L)), "figures")
    if P.what in ("papers", "pages"):
        S = [p for p in papers if (not P.on or p.kind in KINDS[P.on])]; n = len(S) if P.what == "papers" else sum(len(p.page_ids) for p in S)
        if not S:
            return _answer(q, f"There is no {SAY[P.on].split(' ', 1)[1].rstrip('s')} in this file.", [], "proven", steps, Decimal(0), P.what)
        L = [Line(p, None, None, p.title + (f", {len(p.page_ids)} pages" if len(p.page_ids) > 1 else "")) for p in S]; k = {"invoice": "invoices", "test": "test reports", "receipt": "lorry receipts", "book": "measurement books", "bill": "bills", "agreement": "agreements"}.get(P.on or "", "papers")
        steps.append(Step(name="Worked out", text=f"{n} counted")); return _answer(q, f"{n} {k if P.what == 'papers' and n != 1 else k[:-1] if P.what == 'papers' else 'pages' if n != 1 else 'page'}{'' if P.what == 'papers' else ' in ' + SAY[P.on] if P.on else ''}.", L, "proven", steps, Decimal(n), P.what)
    R = _rows(P, papers); made = {"bill_line", "rate_line", "invoice_line", "test_line", "measurement", "pipe_line", "material_line"}; R = [(p, r) for p, r in R if r.kind in made and (P.on not in MADE or r.kind == MADE[P.on])]
    if P.unit:
        U = _units(papers); R = [(p, r) for p, r in R if norm_unit(_unit_of(p, r, U)) == P.unit]
    if P.limit:
        R = [(p, r) for p, r in R if (f := r.figures.get("amount")) is not None and f.value is not None and (f.value > P.limit[1]) == (P.limit[0] == "above")]
    if not R:
        return None
    seen: dict[str, tuple[Paper, Row]] = {}
    for k, (p, r) in enumerate(R):
        seen.setdefault((norm_item(r.item_no) or f"?{k}") if P.what == "items" else str(k), (p, r))
    L = [Line(p, r, next((r.figures[n] for n in (*QTY, "amount", "rate") if n in r.figures), None), (f"Item {r.item_no}, " if r.item_no else "") + r.description[:70]) for p, r in seen.values()]; n = len(L); w = "items" if P.what == "items" else "rows"
    steps.append(Step(name="Worked out", text=f"{n} {w} counted")); return _answer(q, f"{n} {w if n != 1 else w[:-1]}{' in ' + SAY[P.on] if P.on else ''}.", L, "proven", steps, Decimal(n), w)


def _compare(P: Plan, papers: list[Paper], q: str, steps: list[Step], check) -> Answer | None:
    """The bill against the book or the agreement, line by line."""
    bill = next((p for p in papers if p.kind == K.RUNNING_BILL), None); units = _units(papers)
    if bill is None:
        return None
    mine: dict[str, Line] = {}
    for r in bill.rows:
        f = next((r.figures[n] for n in ({"quantity": QTY, "rate": ("rate",), "amount": ("amount",)}[P.what]) if n in r.figures), None); i = norm_item(r.item_no)
        if r.kind == "bill_line" and i and f is not None and (not P.items or i in P.items):
            mine[i] = Line(bill, r, f, f"Item {r.item_no}, {r.description[:60]}", f.value, _unit_of(bill, r, units))
    theirs: dict[str, Line] = {}
    if P.against == "measured":
        for l in _measured(papers, [(p, r) for p in papers if p.kind == K.MEASUREMENT_BOOK for r in p.rows if r.item_no], units):
            i = norm_item(l.row.item_no)
            if i in theirs and l.value is not None and theirs[i].value is not None:
                a = theirs[i]; theirs[i] = Line(a.paper, a.row, a.fig if not sure(a.fig) else l.fig, a.label, a.value + l.value, a.unit)
            else:
                theirs.setdefault(i, l)
    else:
        for p in papers:
            if p.kind == K.AGREEMENT:
                for r in p.rows:
                    f = next((r.figures[n] for n in ({"quantity": ("qty_agreement", "quantity"), "rate": ("agreed_rate", "rate"), "amount": ("agreed_amount", "amount")}[P.what]) if n in r.figures), None); i = norm_item(r.item_no)
                    if r.kind == "rate_line" and i and f is not None:
                        theirs.setdefault(i, Line(p, r, f, f"Item {r.item_no}", f.value, _unit_of(p, r, units)))
    both = [i for i in mine if i in theirs]; hits, maybe, blind = [], [], [i for i in both if mine[i].value is None or theirs[i].value is None]
    if not both:
        return None
    room = Decimal(".01") if P.what != "amount" else Decimal("1")
    for i in both:
        a, b = mine[i], theirs[i]
        if i in blind:
            continue
        d = a.value - b.value
        if d > room and P.sign >= 0 or -d > room and P.sign <= 0:
            a.more = f"billed {money(a.value, P.what)}, {P.against} {money(b.value, P.what)}, {'above' if d > 0 else 'below'} by {money(abs(d), P.what)}"; (hits if sure(a.fig) and sure(b.fig) else maybe).append(i)
    side = "above" if P.sign > 0 else "below" if P.sign < 0 else "different from"; of = f"the {P.against} {P.what}"; steps.append(Step(name="Worked out", text=f"{len(both)} items stand on both papers and were compared one by one"))
    all_sure = not maybe and not blind and all(sure(mine[i].fig) and sure(theirs[i].fig) for i in both); by = lambda i: f"item {mine[i].row.item_no} by {money(abs(mine[i].value - theirs[i].value), P.what)}"
    T = [f"{len(hits)} {'item is' if len(hits) == 1 else 'items are'} billed {side} {of}, both figures proven: {', '.join(by(i) for i in hits[:6])}{' and others' if len(hits) > 6 else ''}." if hits else f"No item is billed {side} {of}. {f'All {len(both)} pairs of figures are' if len(both) > 1 else 'Both figures are'} proven." if all_sure else f"No item is proven to be billed {side} {of}."]
    if maybe:
        T.append(f"{len(maybe)} more may be, but a figure in {'it' if len(maybe) == 1 else 'them'} is still open: item {', '.join(mine[i].row.item_no for i in maybe[:8])}.")
    if blind:
        T.append(f"{len(blind)} can't be compared yet.")
    out: list[Line] = []
    for i in hits + maybe:
        out += [mine[i], Line(theirs[i].paper, theirs[i].row, theirs[i].fig, f"{theirs[i].label}, {P.against}", theirs[i].value, theirs[i].unit)]
    return _answer(q, " ".join(T), out[:24], "proven" if all_sure else "partly", steps, Decimal(len(hits)), "items")


def _shown(v: Decimal | None, unit: str) -> str:
    if v is None:
        return ""
    if unit in ("items", "rows", "lines", "papers", "pages", "figures"):
        return f"{v} {unit if v != 1 else unit[:-1]}"
    return money(v, "amount") if unit == "Rs" else f"{money(v, '')}{' ' + _name(unit) if unit else ''}"


def _answer(q: str, text: str, L: list[Line], status: str, steps: list[Step], value: Decimal | None = None, unit: str = "") -> Answer:
    R, F = [], []
    for l in L:
        page = l.row.page_id if l.row else (l.fig.box.page_id if l.fig and l.fig.box else l.paper.page_ids[0] if l.paper.page_ids else ""); box = l.fig.box if l.fig else None; R.append(WorkedRow(page_id=page, paper_id=l.paper.id, figure_id=l.fig.id if l.fig else None, box=box, label=l.label + (f": {l.more}" if l.more else ""), text=(shown(l.fig) if l.fig else ""), value=l.value, state=l.fig.state if l.fig else State.ACCEPT))
        F.append(Found(page_id=page, paper_id=l.paper.id, box=box, quote=R[-1].label + (f": {R[-1].text}" if R[-1].text else ""), p=.95 if not l.fig or sure(l.fig) else .5, why="used in the sum" if l.fig else "counted"))      # one for one with the rows, so a click on a row opens its page
    return Answer(question=q, found=F, text=text, steps=steps, linked=list(dict.fromkeys(l.paper.id for l in L)), worked=Worked(status=status, value=value, unit=unit, shown=_shown(value, unit), rows=R, proven=sum(1 for l in L if l.fig is None or sure(l.fig)), open=sum(1 for l in L if l.fig is not None and not sure(l.fig))))
