"""Which pages belong together, and what kind of paper they are."""
from __future__ import annotations
import itertools, math, re
from collections import Counter
from difflib import SequenceMatcher
from dataclasses import dataclass, field
from decimal import Decimal
from ..reader.led import as_list, from_list, written_across
from ..solve.figures import DEVANAGARI, clean, value
from ..types import PaperKind as K
from .view import Spot, View, norm, tidy

SIGNS: dict[K, list[tuple[str, float]]] = {                   # words that name a paper, and how much they say
    K.MEASUREMENT_BOOK: [(r"measurement book|मोजमाप पुस्तक|माप पुस्तिका", 6), (r"form 23\b", 2)],
    K.INVOICE: [(r"tax invoice|proforma invoice|\binvoice no", 5), (r"^invoice\b|\binvoice\b.{0,30}page", 5), (r"packing list", 2), (r"\bcgst\b|\bsgst\b", 1.5)],
    K.TEST_REPORT: [(r"test (report|certificate)|certificate of (test|analysis)|चाचणी अहवाल|परीक्षण रिपोर्ट", 7), (r"laboratory|test house", 2)],
    K.RUNNING_BILL: [(r"running account bill|abstract of (running|cost)|\br\.? ?a\.? ?bill|on account bill|चालू देयक|देयकाचा गोषवारा|चालू बिल|चल देयक", 6), (r"this bill", 2), (r"contract certificate|memorandum of payment|(?:\d(?:st|nd|rd|th)|first)\s*(?:&|and)\s*final bill|present measurement", 7)],
    K.RATE_CONTRACT: [(r"(freight|transport|carriage).{0,12}(rate|contract)|rate per (mt|tonne|trip)|वाहतूक दर", 6)],
    K.AGREEMENT: [(r"agreement for|this agreement|schedule .{0,4}b\b|schedule of rates|rate list|work order|करारनामा|दरपत्रक|अनुबंध|दर सूची", 5), (r"agreement no", 1)],
    K.LORRY_RECEIPT: [(r"lorry receipt|consignment note|goods receipt|लॉरी पावती|बिल्टी", 7), (r"\bl\.? ?r\.? no", 1), (r"booking clerk|at owner.?s risk", 2)],
    K.FREIGHT_BILL: [(r"freight bill|transport(er|ation|er.s)? bill", 7), (r"lorry receipts attached", 3)],
}
TITLES = {K.AGREEMENT: "Agreement with rate list", K.MEASUREMENT_BOOK: "Measurement book", K.INVOICE: "Invoice", K.TEST_REPORT: "Test report", K.LAST_BILL: "Running bill", K.RUNNING_BILL: "Running bill", K.RATE_CONTRACT: "Freight rate contract", K.LORRY_RECEIPT: "Lorry receipt", K.FREIGHT_BILL: "Transporter's bill", K.OTHER: "Paper"}
NUMBER = {K.AGREEMENT: "agreement_no", K.INVOICE: "invoice_no", K.TEST_REPORT: "report_no", K.LORRY_RECEIPT: "lr_no", K.MEASUREMENT_BOOK: "book_no", K.FREIGHT_BILL: "bill_no", K.RUNNING_BILL: "bill_no", K.RATE_CONTRACT: "contract_no"}
RA = re.compile(r"\b(?:r\.? ?a\.?|running account)\s*bill\s*(?:no\.?)?\s*[:\-]?\s*(\d{1,3})\b|(?:देयक|बिल)\s*(?:क्र|सं)\S*\s*[:\-]?\s*(\d{1,3})\b", re.I)


@dataclass
class Group:
    kind: K
    views: list[View]
    fields: dict[str, Spot] = field(default_factory=dict)     # label -> value
    labels: dict[str, str] = field(default_factory=dict)      # label as written ("CGST 9%")
    where: dict[str, View] = field(default_factory=dict)
    number: str | None = None
    party: str | None = None
    title: str = ""
    pages: list[str | None] = field(default_factory=list)      # the number on each page of a book, next to views
    again: "Group | None" = None                              # the paper this one is a second picture of

    def get(self, name: str) -> str | None:
        return self.fields[name].text if name in self.fields else None


def kind_of(v: View) -> tuple[K, float]:
    """The kind whose words weigh most. The top of the page counts double: that is where a paper says what it is."""
    if v.page.said_kind:
        return v.page.said_kind, 99.
    head = " \n ".join(v.title()).lower(); top = tidy(v.whole)[:260].lower(); text = v.text.lower(); W = {k: sum(w * ((2 if re.search(p, head) or re.search(p, top) else 1) if re.search(p, text) else 0) for p, w in S) for k, S in SIGNS.items()}; roles = {r for t in v.sheets for r in t.roles}
    if {"length", "quantity"} <= roles and roles & {"breadth", "depth", "number"}:
        W[K.MEASUREMENT_BOOK] += 6 if roles & {"rate", "amount"} else 20      # sizes and no price: a sheet of measurements, even where "1st & Final Bill" is printed over it
    if {"lr_no", "rate", "amount"} <= roles:
        W[K.FREIGHT_BILL] += 6
    if {"qty_this_bill", "rate"} <= roles:
        W[K.RUNNING_BILL] += 6
    if {"quantity", "rate", "amount", "unit"} <= roles and len(re.findall(r"rupees\s+[a-z ]{6,90}only", text)) >= 3:
        W[K.AGREEMENT] += 6                                   # a rate list writes every rate out in words
    if {"quantity", "rate", "rate_words"} <= roles and not roles & {"qty_this_bill", "qty_upto_date"}:
        W[K.AGREEMENT] += 4
    if {"from", "to", "rate"} <= roles:
        W[K.RATE_CONTRACT] += 4
    if re.search(r"completion (report|certificate)", head) or re.search(r"completion (report|certificate)", top):
        return K.OTHER, 9.
    k = max(W, key=W.get); return (k, W[k]) if W[k] >= 4 else (K.OTHER, 0.)


def _name(v: View, kind: K) -> dict[str, tuple[str, Spot]]:
    F = v.labelled(); t = v.text
    if kind == K.RUNNING_BILL and (m := RA.search(t)):
        looks = [{"view": "words", "text": f"RA Bill {(m[1] or m[2]).translate(DEVANAGARI)}", "candidates": []}]; where = next((l.spot.box for l in v.lines if RA.search(l.text)), None); F["bill_no"] = ("Bill", Spot(looks, where))
    elif kind == K.RUNNING_BILL:
        F.pop("bill_no", None); m = FINAL.search(t)
        if m:                                                 # "1st & Final Bill" is how works departments number the only bill of a small job
            F["bill_no"] = ("Bill", Spot([{"view": "words", "text": f"{m[1]} & Final Bill", "candidates": []}], next((l.spot.box for l in v.lines if FINAL.search(l.text)), None)))
    if kind == K.RATE_CONTRACT and "agreement_no" in F:
        F["contract_no"] = F.pop("agreement_no")
    if kind == K.INVOICE and "invoice_no" not in F and (m := re.search(r"invoice\s*(?:no\.?)?\s*[:\-]?\s*([A-Z]{2,}[\w/\-]*\d[\w/\-]*)", t, re.I)):
        F["invoice_no"] = ("Invoice", Spot([{"view": "words", "text": m[1], "candidates": []}], next((l.spot.box for l in v.lines if m[1] in l.text), None)))
    n = NUMBER.get(kind, "")                                   # a number without a digit is a heading ("AGREEMENT FOR WORK"): look for the label with its number
    if kind in (K.AGREEMENT, K.RATE_CONTRACT, K.TEST_REPORT) and not (n in F and re.search(r"\d", F[n][1].text) and len(F[n][1].text.split()) < 3):
        F.pop(n, None); m = re.search(r"(?:agreement|contract|report|certificate)\s*(?:no|number)\b\.?\s*[:\-]*\s*([A-Z\d][\w/\-]*\d[\w/\-]*)", tidy(v.whole), re.I)
        if m:
            F[n] = ("Number", Spot([{"view": "page", "text": m[1], "candidates": []}], next((l.spot.box for l in v.lines if m[1] in l.text), None)))
    if kind in (K.AGREEMENT, K.RUNNING_BILL) and (m := ORDER.search(tidy(v.whole))):      # the number a works department gives its order: EE(BTM)/JE/e-Proc/WO/177/2017-18
        F["agreement_no"] = ("Work order", Spot([{"view": "page", "text": m[0], "candidates": []}], next((l.spot.box for l in v.lines if norm(m[0]) in norm(l.text)), None)))
    if kind == K.MEASUREMENT_BOOK:
        if "book_no" not in F and (m := re.search(r"book\s*no\.?\s*(\d+)", t, re.I)):
            F["book_no"] = ("Book No.", Spot([{"view": "page", "text": m[1], "candidates": []}]))
        if "page_no" not in F:                                # a bare number in the top corner is the page number
            top = [l for l in v.lines if l.y0 < .14 and re.fullmatch(r"\W*\d{1,3}\W*", l.text)]
            if top:
                F["page_no"] = ("Page", max(top, key=lambda l: l.y1 - l.y0).spot)
            elif m := re.search(r"(?:^|\n)\W*(\d{1,3})\W*(?=\n|$)", re.sub(r"<[^>]*>", "", re.split(r"<table", v.whole)[0])):
                F["page_no"] = ("Page", Spot([{"view": "page", "text": m[1], "candidates": []}]))
    return F


FINAL = re.compile(r"\b(\d{1,2}\s?(?:st|nd|rd|th)|first)\s*(?:&|and)\s*final\s+bill", re.I)
ORDER = re.compile(r"\b[A-Z]{2,4}\s?\([A-Z. ]{2,12}\)\s?/[\w./\- ]{0,30}?W\.?\s?O\.?/\s?\d{1,4}/\s?\d{4}-\d{2}", re.I)


def _run(views: list[View]) -> tuple[list[list[int]], tuple[int, int, int, int] | None]:
    """The numbers printed on the pages, and the run most of them follow: how many do, the first number, the side it stands on, and the step."""
    N = [[int(x) for x in re.findall(r"(?<!\d)(\d{4,7})(?!\d)", re.sub(r"<[^>]*>", " ", re.split(r"<table", v.whole)[0]) + " " + " ".join(l.text for l in v.lines if l.y0 < .3))] for v in views]; best: tuple[int, int, int, int] = (0, 0, 0, 1)
    for step in (2, 1):                                       # a number on every second side, or on every side
        votes: dict[tuple[int, int], int] = {}
        for k, L in enumerate(N):
            for n in set(L):
                key = (k % step, n - k // step); votes[key] = votes.get(key, 0) + 1
        if votes:
            (p, b), c = max(votes.items(), key=lambda x: x[1]); best = max(best, (c, b, p, step), key=lambda x: x[0])
    return N, best if best[0] >= 3 and best[0] >= .3 * len([L for L in N if L]) else None


def in_place(views: list[View]) -> set[int]:
    """Pages whose own printed number stands exactly where the run of numbers wants it. No sum may move these."""
    N, best = _run(views)
    if best is None:
        return set()
    _, b, p, step = best; return {k for k, L in enumerate(N) if k % step == p and b + k // step in L}


def leaves(views: list[View]) -> list[str | None]:
    """Page names of a book with one number printed on every leaf: "121617" on the front, nothing on the back. The numbers that were read must run on; those that were not read follow from them."""
    _, best = _run(views)
    if best is None:
        return [None] * len(views)
    _, b, p, step = best; return [str(b + k // step) if k % step == p else f"{b + (k - 1) // step if k > p else b - 1} back" for k in range(len(views))]


def _file(page_id: str) -> str:
    return page_id.rsplit("-", 1)[0]


def _count(t: str | None) -> int | None:
    m = re.search(r"\d+", t or ""); return int(m[0]) if m else None


def party_of(g: Group) -> str | None:
    """Who the paper is from: the letterhead. On an agreement or a work bill: the contractor."""
    text = " \n ".join(l.text for v in g.views for l in v.lines); whole = " \n ".join(tidy(v.whole) for v in g.views)
    if g.kind in (K.AGREEMENT, K.RUNNING_BILL, K.LAST_BILL):
        for v in g.views:                                     # label and name side by side in the whole-page reading
            m = re.search(r"(?:^|\n|<t[dh][^>]*>|<b>)\s*(?:name of (?:the )?)?(?:contractor|ठेकेदार\S*|कंत्राटदार\S*)(?: का)?(?: नाव| नाम)?(?: and (?:full )?address)?\s*(?:</?[^>]+>|[:\s])+([^<\n,]{4,60})", v.whole, re.I)
            if m and not re.search(r"engineer|for the|signature|अभियंता", m[1], re.I):
                return m[1].strip(" :.-")
        for v in g.views:
            for i, l in enumerate(v.lines):
                if re.match(r"(name of )?contractor\b|ठेकेदार|कंत्राटदार", l.text, re.I):
                    rest = re.sub(r"^(name of )?(contractor|ठेकेदार\S*|कंत्राटदार\S*)( का)?( नाव| नाम)?\s*[:\-]*\s*", "", l.text, flags=re.I)
                    if len(rest) > 3:
                        return rest
                    R = [o for o in v.lines if o is not l and o.x0 > l.x1 - .005 and min(l.y1, o.y1) - max(l.y0, o.y0) > .4 * (l.y1 - l.y0)]
                    if R:
                        return min(R, key=lambda o: o.x0).text.lstrip(" :.-")
    if g.kind == K.AGREEMENT:                                 # a work order is a letter: "To, Sri ..."
        m = re.search(r"\bTo,?\s+((?:Sri|Shri|Smt|M/s)\b\.?[^\n,<]{3,50})", re.sub(r"<[^>]*>", "", g.views[0].whole))
        if m:
            return m[1].strip()
    letter = next((t for v in g.views[:1] for t in v.title() if not re.search(r"measurement book|invoice|report|certificate|receipt|bill|agreement|contract|rate|office|^(date|lorry|l\.? ?r)\b|\d", t, re.I) and not t[:1].islower()), None)
    if g.kind == K.RATE_CONTRACT:
        return next((m[1].strip() for m in re.finditer(r"\b[Ff]or ([A-Z][\w&.' ]{4,40})", text) if letter is None or norm(m[1]) != norm(letter)), letter)
    return letter


def _page_numbers(v: View) -> list[int]:
    """Every reading of the page's number: the line by itself, its other likely readings, and the reading of the whole page."""
    out = []; F = _name(v, K.MEASUREMENT_BOOK)
    if "page_no" in F:
        sp = F["page_no"][1]; out = [_count(sp.text), *(_count(x["text"]) for x in sp.looks), *(_count(c["text"]) for x in sp.looks for c in x["candidates"][:3])]
    top = re.sub(r"<[^>]*>", "", re.split(r"<table", v.whole)[0]); m = re.search(r"(?:page(?: no)?|पान क्र|पृष्ठ(?: क्र| सं)?)\W{0,4}(\d{1,3})\b", top, re.I) or re.search(r"(?:^|\n)\W*(\d{1,3})\W*(?=\n|$)", top)
    return list(dict.fromkeys(n for n in [*out, _count(m[1]) if m else None] if n is not None))


def number_pages(looks: list[list[int]]) -> list[int | None]:
    """Page numbers of one book, in the order the pages came; for each page all its readings, best first. When other readings of the same pages make one unbroken row (7, 8, "1 or 9"), that row is taken.
    A number far from all the others is a cut-off one ("5" for 52). Such pages, and pages without a number, take the numbers that are missing in the row, when there are as many of them and what was read fits."""
    read = [x[0] if x else None for x in looks]; row = lambda N: None not in N and sorted(N) == list(range(min(N), min(N) + len(N)))
    if not read or row(read):
        return read
    if all(looks) and math.prod(len(x) for x in looks) <= 5000 and (R := [N for N in itertools.product(*looks) if row(N)]):
        return list(max(R, key=lambda N: sum(a == b for a, b in zip(N, read))))
    known = sorted(n for n in read if n is not None)
    if not known:
        return read
    mid, far = known[len(known) // 2], len(read) + 3 if len(known) > 2 else 10 ** 9; out = [n if n is not None and abs(n - mid) <= far else None for n in read]; have = [n for n in out if n is not None]; none = [i for i, n in enumerate(out) if n is None]
    if not have or len(set(have)) < len(have) or not none:
        return read
    free = [n for n in range(min(have), max(have)) if n not in have]; free += [max(have) + 1 + j for j in range(len(none) - len(free) if len(known) > 2 else 0)]; part = lambda a, b: a is None or str(a) in str(b)
    if len(free) != len(none) or not all(part(read[i], n) for i, n in zip(none, free)):
        return read
    for i, n in zip(none, free):
        out[i] = n
    return out


def items_of(v: View) -> tuple[int, int] | None:
    """The first and the last item number in the lists of a page: 1 to 14."""
    from ..reader.led import spread
    N = [int(m[1]) for tb in re.findall(r"<table[^>]*>(.*?)(?:</table>|$)", v.whole, re.S) for _, r in spread(tb) if (m := next((m for c in r[:2] if (m := re.fullmatch(r"\W*(\d{1,3})\W*", c.translate(DEVANAGARI)))), None)) and len([c for c in r if c]) > 1]; best: list[int] = []
    for k in range(len(N)):                                   # the longest row of numbers that goes up in small steps: other figures in the first column are passed over
        run = [N[k]]
        for n in N[k + 1:]:
            if run[-1] < n <= run[-1] + 6:
                run.append(n)
        best = max(best, run, key=len)
    return (best[0], best[-1]) if best else None


LISTS = (K.RUNNING_BILL, K.LAST_BILL, K.AGREEMENT, K.INVOICE, K.FREIGHT_BILL)


def loose_sheets(out: list[Group], views: list[View]) -> list[Group]:
    """The pages of one paper often arrive as single photos. A sheet that starts with a list and names no paper belongs to the paper whose list it goes on with: item 14 there, item 15 here. The first sheet of a list belongs to the cover before it."""
    n: dict[str, int] = {}
    for v in views:
        f = _file(v.page.id); n[f] = n.get(f, 0) + 1
    at = {id(v): i for i, v in enumerate(views)}; single = lambda g: all(n[_file(v.page.id)] == 1 for v in g.views); roles = lambda v: {r for t in v.sheets for r in t.roles if r}
    bare = lambda g: single(g) and g.kind in (K.OTHER, *LISTS) and all(len(roles(v)) >= 4 and re.match(r"\W*<table", v.whole.strip()) for v in g.views)
    while True:
        best: tuple[float, Group, Group] | None = None
        for g in filter(bare, out):
            v = g.views[0]; mine = items_of(v)
            for h in out:
                if h is g or h.kind not in LISTS or not single(h) or g.kind not in (K.OTHER, h.kind) or mine is None:
                    continue
                L = [i for w in h.views if (i := items_of(w)) and len(roles(w)) >= 4]; near = min(at[id(w)] for w in g.views) - max(at[id(w)] for w in h.views); s = 0.
                if any(0 < mine[0] - z <= 2 for _, z in L) and not any(a <= mine[0] <= z for a, z in L):
                    s = 2. + max(len(roles(v) & roles(w)) / len(roles(v) | roles(w)) for w in h.views)
                elif not L and mine[0] <= 2 and 0 < near <= 2:
                    s = 1.5
                s -= .1 * min(5, abs(near - 1)) if s else 0.
                if s > (best[0] if best else 0.):
                    best = (s, g, h)
        if best is None:
            return out
        _, g, h = best; h.views += g.views; out = [o for o in out if o is not g]; h.views.sort(key=lambda v: (0, at[id(v)]) if len(roles(v)) < 4 or not (i := items_of(v)) else (1, i[0]))
        for k, spot in g.fields.items():
            if k not in h.fields:
                h.fields[k] = spot; h.labels[k] = g.labels[k]; h.where[k] = g.where[k]
        h.number = h.number or g.number


def _once(f):
    """Asked for every pair of pages, worked out once for each."""
    def g(v: View): k = f.__name__; return v.__dict__[k] if k in v.__dict__ else v.__dict__.setdefault(k, f(v))
    return g


@_once
def _told(v: View) -> tuple[list[str], list[str]]:
    """The longer figures and the words of a page, to see whether two pictures show the same sheet."""
    t = tidy(re.sub(r"<[^>]*>", " ", v.whole)).lower().translate(DEVANAGARI); return [x.replace(",", "") for x in re.findall(r"\d[\d,]*\.\d+|\d[\d,]{3,}", t)], re.findall(r"[^\W\d_]{3,}", t)


def same_sheet(v: View, w: View, leaf: bool = False) -> bool:
    """Two pictures of one sheet of paper. leaf: a page of a book, where only a sheet with the same number, or without one, can be the same."""
    (F, X), (H, Y) = _told(v), _told(w); A, B = set(F), set(H); few = min(len(A), len(B)); both = len(A & B)
    if leaf and (n := _sheet_no(v)) and (m := _sheet_no(w)):
        if not n & m:
            return False
        if max(map(len, n & m)) > 3 and few >= 6 and both >= .6 * few and max(len(A), len(B)) < 2.2 * few and SequenceMatcher(None, F, H, False).ratio() > .66:
            return True                                       # the number of the leaf and most of its figures
    if few >= (8 if leaf else 4) and both >= .75 * few and max(len(A), len(B)) < 2.2 * few:      # the same figures in the same order
        return not leaf or SequenceMatcher(None, F, H, False).ratio() > .66
    P, Q = Counter(X), Counter(Y); words = sum((P & Q).values()) / max(1, min(len(X), len(Y))); return not leaf and min(len(X), len(Y)) > 25 and few < 4 and words > (.8 if both and both >= .5 * few else .92 if not few else 2)      # covers with hardly a figure on them: the printed words are the same on every bill of an office, so the written ones have to agree as well


def _may_be(v: View, w: View) -> bool:
    """Nothing says that two pages with the same place in two copies of a book are different."""
    (F, _), (H, _) = _told(v), _told(w); A, B = set(F), set(H); few = min(len(A), len(B)); n, m = _sheet_no(v), _sheet_no(w); return not (n and m and not n & m) and (few < 5 or len(A & B) >= .4 * few)


@_once
def _sheet_no(v: View) -> set[str]:
    return set(re.findall(r"(?<!\d)\d{4,7}(?!\d)", re.sub(r"<[^>]*>", " ", re.split(r"<table", v.whole)[0]))) or {str(n) for n in _page_numbers(v)[:1]}


def twice(out: list[Group]) -> list[Group]:
    """The same paper is often scanned a second time, before and after the stamps. The fuller copy stays; the other one is kept in the file and named for what it is, so that nothing is counted twice."""
    extra: list[Group] = []; size = lambda g: (len(g.views), sum(len(v.whole) for v in g.views)); papers = sorted((g for g in out if g.kind in (*LISTS, K.OTHER)), key=size, reverse=True)
    for i, g in enumerate(papers):
        for h in papers[i + 1:]:
            if h in extra or g in extra or g is h or K.OTHER in (g.kind, h.kind) and g.kind != h.kind or g.views[0].sheaf == h.views[0].sheaf:
                continue
            if all(any(same_sheet(v, w) for v in g.views) for w in h.views):
                extra.append(h); h.kind = K.OTHER; h.again = g
    for g in out:
        if g.kind != K.MEASUREMENT_BOOK:
            continue
        gone: list[View] = []; by: dict[str, list[View]] = {}
        for v in g.views:
            by.setdefault(v.sheaf, []).append(v)
        for V in by.values():                                 # one file with the whole book in it twice
            pairs = [(v, w) for k, v in enumerate(V) for w in V[k + 1:] if same_sheet(v, w, True)]; steps = Counter(w.nth - v.nth for v, w in pairs).most_common(1)
            if steps and steps[0][1] > 1:
                at = {v.nth: v for v in V}; first = min(w.nth for v, w in pairs if w.nth - v.nth == steps[0][0]); gone += [w for w in V if any(w is y for _, y in pairs) or w.nth >= first and (v := at.get(w.nth - steps[0][0])) is not None and _may_be(v, w)]
        F = sorted(by.values(), key=lambda V: -sum(len(v.whole) for v in V)); left = lambda V: [v for v in V if not any(v is x for x in gone)]
        for i, V in enumerate(F):                             # copies of one book run side by side: page 3 here is page 3, or 7, there, and so for all others
            for W in F[i + 1:]:
                pairs = [(v, w) for v in left(V) for w in left(W) if same_sheet(v, w, True)]; steps = Counter(v.nth - w.nth for v, w in pairs).most_common(1)
                if steps and steps[0][1] > 1:
                    at = {v.nth: v for v in V}; pairs += [(v, w) for w in left(W) if (v := at.get(w.nth + steps[0][0])) is not None and not any(w is y for _, y in pairs) and _may_be(v, w)]
                gone += [w for _, w in pairs if not any(w is x for x in gone)]
        if gone:
            g.views = [v for v in g.views if not any(v is x for x in gone)]; h = Group(K.OTHER, gone); h.again = g; extra.append(h)
    return [g for g in out if g not in extra] + extra


def _figs(V: list[View]) -> set[Decimal]:
    """The longer figures of some pages: quantities, rates, amounts, numbers of leaves."""
    return {x for v in V for t in _told(v)[0] if len(t.replace(".", "").strip("0")) >= 3 and (x := value(t)) is not None}


def whole_books(out: list[Group]) -> list[Group]:
    """A page in the middle of a book that hardly anything could be read on does not cut the book in two."""
    B = [g for g in out if g.kind == K.MEASUREMENT_BOOK]; gone: list[Group] = []
    for i, g in enumerate(B):
        for h in B[i + 1:]:
            if g not in gone and h not in gone and {v.sheaf for v in g.views} & {v.sheaf for v in h.views}:
                g.views += h.views; gone.append(h)
    for g in [g for g in B if g not in gone]:
        F = Counter(v.sheaf for v in g.views)
        for h in out:
            if h.kind == K.OTHER and h.again is None and h not in gone and all(F[v.sheaf] > 2 and not v.lists and not any(t.rows for t in v.sheets) for v in h.views):
                g.views += h.views; gone.append(h)
        g.views.sort(key=lambda v: (list(F).index(v.sheaf), v.nth))
    return [g for g in out if g not in gone]


def works(out: list[Group], bill: Group | None, others: list[Group]) -> list[Group]:
    """One file can hold the papers of several works, each with a bill, a book and a rate list of its own. A book or a list goes with the bill it shares its figures with: the quantities, the amounts, the numbers of the leaves. Rates say nothing, a department pays the same rate on all its works. What belongs to another bill stays in the file, but proves nothing for this one."""
    if bill is None:
        return out
    F = {id(b): _figs(b.views) for b in (bill, *others)}; common = {x for x, n in Counter(x for f in F.values() for x in f).items() if n > 1} | {x for g in out if g.kind in (K.AGREEMENT, K.RUNNING_BILL) or g in others for v in g.views for t in v.sheets for c, r in enumerate(t.roles) if r in ("rate", "agreed_rate") for l in t.boxes[t.head:] if c < len(l) for k in l[c].looks if (x := value(clean(k["text"]))) is not None}; mine = lambda A, b: len((A & F[id(b)]) - common); extra: list[Group] = []

    def whose(A: set[Decimal]) -> str:
        a, b = mine(A, bill), max((mine(A, o) for o in others), default=0); return "this" if a > b else "other" if b > max(1, a) else "?"
    for g in [g for g in out if g.kind == K.MEASUREMENT_BOOK] if others else []:
        by: dict[str, list[View]] = {}
        for v in g.views:
            by.setdefault(v.sheaf, []).append(v)
        W = {f: whose(_figs(V)) for f, V in by.items()}; sure = "this" in W.values()
        for f, V in by.items():
            if W[f] == "other" or sure and W[f] == "?" and len(V) > 2:
                h = Group(K.OTHER, V); h.title = "Measurement book of another bill" if W[f] == "other" else "Measurement book of another work"; extra.append(h); g.views = [v for v in g.views if not any(v is x for x in V)]
    out = [g for g in out if g.views]; L = [g for g in out if g.kind == K.AGREEMENT]; span = {id(g): [i for v in g.views if (i := items_of(v))] for g in L}; same = lambda g: len(_figs(g.views) & F[id(bill)])
    for g in sorted(L, key=lambda g: -same(g))[1:]:           # rate lists that number their items over again: the one whose rates and quantities stand in the bill
        better = [h for h in L if h is not g and h.kind == K.AGREEMENT and same(h) > same(g) and any(a <= y and x <= b for a, b in span[id(g)] for x, y in span[id(h)])]
        if better:
            g.kind = K.OTHER; g.title = "Rate list of another work"
    return out + extra


def typed_apart(out: list[Group]) -> list[Group]:
    """A works department keeps the measurements twice: by hand in the ruled book, and typed out for the computer. The typed sheets come as a file of their own, and they are a table, not a ruled form: each is read by its own rules."""
    more: list[Group] = []
    for g in [g for g in out if g.kind == K.MEASUREMENT_BOOK]:
        by: dict[str, list[View]] = {}
        for v in g.views:
            by.setdefault(v.sheaf, []).append(v)
        ruled = {f for f, V in by.items() if any(t.led is not None for v in V for t in v.sheets)}; typed = [f for f, V in by.items() if f not in ruled and 2 * sum(any({"length", "quantity"} <= set(t.roles) for t in v.sheets) for v in V) > len([v for v in V if v.sheets] or [0])]
        if ruled and typed:
            h = Group(K.MEASUREMENT_BOOK, [v for f in typed for v in by[f]]); h.title = "Measurement sheets, typed"; more.append(h); g.views = [v for v in g.views if v.sheaf not in typed]
    return out + more


def lines_of(g: Group) -> int:
    """Priced lines of a bill."""
    return sum(any(clean(b.best()) for b in [r[t.roles.index("rate")]]) for v in g.views for t in v.sheets if "rate" in t.roles for r in t.boxes[t.head:])


def group(views: list[View]) -> list[Group]:
    """Pages of one file stay together until a page names another paper. Photos of one book are put back in page order, and loose sheets of a list go to the paper they belong to."""
    out: list[Group] = []; last: dict[str, Group] = {}
    for v in views:
        k, w = kind_of(v); f = v.sheaf; g = last.get(f); F = _name(v, k); no = F[NUMBER[k]][1].text if k in NUMBER and NUMBER[k] in F else None
        if g is not None and v.follows and g.kind in (*LISTS, K.OTHER) and k != K.MEASUREMENT_BOOK and not v.page.said_kind:
            k, F, no = g.kind if g.kind != K.OTHER else k, {n: x for n, x in F.items() if n != NUMBER.get(k)}, None; g.kind = k      # the next sheet of the same list
        elif g is None and k == K.MEASUREMENT_BOOK:
            g = next((o for o in out if o.kind == k and (no is None or o.number is None or norm(o.number) == norm(no))), None)
        elif g is not None and (k not in (g.kind, K.OTHER) or v.page.said_kind and k != g.kind):
            g = None
        elif g is not None and k == g.kind and no and g.number and norm(no) != norm(g.number) and k != K.TEST_REPORT:
            g = None
        if g is None:
            g = Group(k, []); out.append(g)
        g.views.append(v); g.number = g.number or no
        if k != K.MEASUREMENT_BOOK:
            last[f] = g
        for n, (label, spot) in F.items():
            if n not in g.fields and spot.text:
                g.fields[n] = spot; g.labels[n] = label; g.where[n] = v
    out = twice(whole_books(loose_sheets(out, views))); bills = [g for g in out if g.kind == K.RUNNING_BILL]; no = lambda g: _count(g.number) or 0; own = {v.sheaf for v in views if any(t.led is not None or {"length", "quantity"} <= set(t.roles) for t in v.sheets)}; apart = lambda g: not all(v.sheaf in own for v in g.views) or not any(v.sheaf not in own and lines_of(h) for h in bills for v in h.views); new = max(bills, key=lambda g: (any(v.page.said_kind == K.RUNNING_BILL for v in g.views), no(g) if lines_of(g) else 0, bool(lines_of(g)) and apart(g), lines_of(g)), default=None)      # the newest is the one being checked; between equals one that does not lie among the measurements (there it is the abstract of the book), then the one with the most lines
    for g in bills:
        if g is not new:
            g.kind = K.LAST_BILL if no(g) < no(new) else K.OTHER
    inside = [g for g in bills if new is not None and g is not new and apart(new) and not apart(g)]; out = works(out, new, [g for g in bills if g.kind == K.OTHER and g not in inside])
    for g in inside:                                          # priced lines between the measurements: the book adds up its own items there. That is no other bill
        g.kind = K.OTHER; g.title = "Abstract in the measurement book"
    out = typed_apart(out)
    for g in out:
        T = [t for v in g.views for t in v.sheets if t.led is not None]
        if g.kind == K.MEASUREMENT_BOOK and T and not written_across([t.led for t in T]):
            for t in T:
                as_list(t)
        if g.kind == K.MEASUREMENT_BOOK and sum(any(t.led is not None for t in v.sheets) for v in g.views) > .3 * len([v for v in g.views if v.sheets] or [0]):
            for v in g.views:                                 # pages of the same book on which the lines of the form were not found
                if not any(t.led is not None for t in v.sheets) and v.lists:
                    v.sheets = [from_list(l, v.page.id) for l in v.lists if l.rows]
        if g.kind == K.MEASUREMENT_BOOK and sum(any(t.led is not None for t in v.sheets) for v in g.views) > .5 * len(g.views):
            g.pages = [None] * len(g.views)                   # such a book has numbers on its leaves, not on its pages: form.in_order puts it in order
        elif g.kind == K.MEASUREMENT_BOOK:
            P = number_pages([_page_numbers(v) for v in g.views]); P = {id(v): n for v, n in zip(g.views, P)}
            at = {id(v): i for i, v in enumerate(views)}; last_no = 0.
            for v in sorted(g.views, key=lambda v: at[id(v)]):
                P[id(v)] = last_no = P[id(v)] if P[id(v)] is not None else last_no + .01
            g.views.sort(key=lambda v: (P[id(v)], at[id(v)])); g.pages = [str(P[id(v)]) if isinstance(P[id(v)], int) else None for v in g.views]
        g.party = party_of(g)
    for g in out:
        if not g.title or g.number and g.kind != K.OTHER:
            g.title = f"{TITLES[g.kind]} {g.number}" if g.number and g.kind in (K.MEASUREMENT_BOOK, K.LORRY_RECEIPT) else g.number if g.number and g.kind in (K.LAST_BILL, K.RUNNING_BILL) else TITLES[g.kind]
        if g.kind == K.OTHER and any(g is b for b in bills):
            g.title = f"Another bill{f' from {g.party}' if g.party else ''}"
        if g.again is not None:
            g.title = f"The same {TITLES[g.again.kind].lower()}, scanned a second time"
        if g.kind == K.OTHER and g.again is None and re.search(r"completion (report|certificate)", g.views[0].text, re.I):
            g.title = "Completion report"
        if g.kind in (K.TEST_REPORT, K.INVOICE):
            t = " ".join(v.text for v in g.views).lower(); many = [n for p, n in ((r"\bcube", "Cube"), (r"tests? on cement|cement mortar cube", "Cement"), (r"tests? on (fine|coarse) aggregate|aggregates?\b.{0,40}test", "Aggregate"), (r"tests? on (tmt|steel)", "Steel"), (r"tests? on (solid|concrete)? ?block", "Block")) if re.search(p, t)]; what = "" if g.kind == K.TEST_REPORT and len(g.views) > 2 and len(many) > 1 else next((n for p, n in ((r"\bcube", "Cube"), (r"\bpipe", "Pipe"), (r"steel|fe ?500", "Steel"), (r"cement", "Cement")) if re.search(p, t)), ""); g.title = f"{what} {TITLES[g.kind].lower()}".strip().capitalize()
    return out
