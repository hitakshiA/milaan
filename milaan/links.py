"""Typed links between papers: item number, pipe or batch number, invoice number, bill number, receipt number, and page to page (carried -> brought forward).

A link says which figures it rests on. `certain` is True only when every one of them is proved. An unproved link may be shown and asked about;
no rule may treat it as a fact.
"""
from __future__ import annotations
import re
from dataclasses import dataclass, field
from decimal import Decimal
from functools import lru_cache
from difflib import SequenceMatcher
from .glossary import DIGITS, UNITS, english
from .types import Figure, Paper, PaperKind, ProofKind, Row, State

# ---------------------------------------------------------------- names of figures

ALIASES = {
    "number": "nos no number_of qty_nos",
    "length": "l len",
    "breadth": "b width",
    "depth": "d height thickness d_h",
    "unit_weight": "weight_per_metre weight_per_m kg_per_m unit_wt coefficient",
    "quantity": "qty qty_this_bill contents this_quantity this_bill_quantity quantity_this_bill since_last_quantity quantity_since_last",
    "previous_quantity": "previous qty_last_bill prev_quantity upto_last_quantity up_to_last_quantity up_to_last_bill upto_last_bill last_bill_quantity "
                         "quantity_upto_last_bill quantity_up_to_last_bill previous_bill_quantity previous_qty",
    "upto_quantity": "up_to_date_quantity qty_upto_date upto_date_quantity quantity_upto_date quantity_up_to_date cumulative_quantity up_to_date upto_date total_quantity upto_qty",
    "rate": "agreed_rate unit_rate",
    "amount": "this_amount this_bill_amount amount_this_bill",
    "previous_amount": "amount_upto_last_bill upto_last_amount up_to_last_amount previous_bill_amount previously_paid",
    "upto_amount": "up_to_date_amount upto_date_amount amount_upto_date cumulative_amount",
    "total": "page_total grand_total gross gross_amount total_amount bill_total this_bill_total",
    "carried_forward": "c_o c_f co cf carried_over carry_forward",
    "brought_forward": "b_f bf brought_over",
    "quantity_limit": "limit max_quantity",
    "quantity_limit_percent": "limit_percent deviation_percent deviation_limit_percent",
    "pipe_no": "pipe pipe_number pipe_nos pipe_numbers",
    "batch_no": "batch batch_number batch_nos heat_no heat_number lot_no lot",
    "invoice_no": "invoice invoice_number invoice_nos bill_of_supply_no",
    "bill_no": "ra_bill_no ra_bill bill_number",
    "lr_no": "lr lr_number receipt_no lorry_receipt_no gr_no consignment_no",
    "location": "place chainage street reach",
    "date": "cast_date casting_date date_of_casting measured_on date_of_measurement",
    "origin": "from from_place source",
    "destination": "to to_place",
    "weight": "charged_weight actual_weight gross_weight weight_mt weight_kg billed_weight",
    "minimum_weight": "min_weight guaranteed_weight",
    "net_payable": "net net_amount",
    "strength": "average_strength cube_strength",
    "required_strength": "specified_strength minimum_strength",
    "advance_given": "mobilisation_advance mobilization_advance advance",
    "advance_recovered": "advance_recovery recovery_of_advance advance_recovered_this_bill mobilisation_advance_recovery mobilization_advance_recovery",
    "advance_recovered_upto": "advance_recovered_to_date advance_recovered_up_to_date",
    "advance_balance": "advance_outstanding balance_advance",
    "advance_recovery_percent": "advance_recovery_rate",
    "security_deposit": "retention retention_money sd",
    "security_deposit_percent": "retention_percent sd_percent",
    "unit": "uom",
    "item_no": "item item_number",
    "test_type": "type test_name",
}
_CANON = {a: k for k, names in ALIASES.items() for a in names.split()} | {k: k for k in ALIASES}


@lru_cache(4096)
def canon(name: str) -> str:
    n = re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_")
    if n in _CANON:
        return _CANON[n]
    m = re.fullmatch(r"(.+?)_(\d+)", n)          # pipe_no_12 is one of many pipe_no
    if m and m[1] in _CANON:
        return f"{_CANON[m[1]]}#{m[2]}"
    return n


def figs(holder: Row | Paper) -> dict[str, Figure]:
    """Figures by their standard name. An exact name wins over an alias."""
    raw = holder.figures if isinstance(holder, Row) else holder.fields
    out: dict[str, Figure] = {}
    for k in sorted(raw, key=lambda k: (canon(k) != k, k)):
        out.setdefault(canon(k), raw[k])
    if "quantity" in raw and "qty_this_bill" in raw:      # a bill with a column of its own for "this bill": the other quantity is the one of the agreement
        out["quantity"] = raw["qty_this_bill"]
    return out


def fig(holder: Row | Paper | None, *names: str) -> Figure | None:
    if holder is None:
        return None
    f = figs(holder)
    return next((f[n] for n in names if n in f), None)


def many(holder: Row | Paper, name: str) -> list[Figure]:
    """All figures of one kind: pipe_no, pipe_no_1, pipe_no_2 ..."""
    raw = holder.figures if isinstance(holder, Row) else holder.fields
    return [raw[k] for k in sorted(raw) if canon(k).split("#")[0] == name]


def everywhere(paper: Paper, name: str) -> list[Figure]:
    return many(paper, name) + [f for r in ordered_rows(paper) for f in many(r, name)]


def proved(f: Figure | None) -> bool:
    """Accepted AND carrying a named proof. "The model was sure" is not a proof, and neither is "every look read the same": such a figure is shown and searched, and money never rests on it."""
    return f is not None and f.state == State.ACCEPT and any(p.kind != ProofKind.ALIKE for p in f.proofs) and (f.value is not None or bool(f.text))


def only_alike(f: Figure | None) -> bool:
    """Accepted because the looks agree and for no other reason (build/alike.py)."""
    return f is not None and f.state == State.ACCEPT and bool(f.proofs) and not proved(f)


# ---------------------------------------------------------------- normal forms

def norm_id(text: str | None) -> str:
    return re.sub(r"[^A-Z0-9]", "", (text or "").translate(DIGITS).upper())


def id_set(text: str | None) -> frozenset[str]:
    """One box may hold a list: "6891, 6892" or "6891 to 6930"."""
    out: set[str] = set()
    for part in re.split(r"[,;\n]+", (text or "").translate(DIGITS)):
        m = re.fullmatch(r"\s*(\d+)\s*(?:to|-|–)\s*(\d+)\s*", part)
        if m and len(m[1]) == len(m[2]) and 0 < int(m[2]) - int(m[1]) <= 500:
            out |= {str(n).zfill(len(m[1])) for n in range(int(m[1]), int(m[2]) + 1)}
        elif norm_id(part):
            out.add(norm_id(part))
    return frozenset(out)


def norm_item(text: str | None) -> str:
    t = re.sub(r"^\s*(item|sl|s)?\s*\.?\s*(no|number)?\s*\.?\s*(?=\d)", "", re.sub(r"^\s*(बाब|मद)\s*(क्र\.?|सं\.?)?\s*", "", (text or "").translate(DIGITS)), flags=re.I)
    t = re.sub(r"[()\s]", "", t).upper().rstrip(".")
    return ".".join(p.lstrip("0") or "0" if p.isdecimal() else p for p in t.split(".")) if t else ""


_UNITS = {
    "cum": "cum cu.m cu.mt m3 m³ cubicmetre cubicmeter cmt", "sqm": "sqm sq.m sq.mt m2 m² squaremetre squaremeter smt",
    "m": "m rmt rm r.m r.mt mtr metre meter runningmetre runningmeter rmtr mt.", "kg": "kg kgs kilogram", "mt": "mt tonne ton tonnes tons t metricton",
    "nos": "nos no no. each number nos. pcs piece pieces", "bag": "bag bags", "trip": "trip trips", "ls": "ls lumpsum job",
}
_UNIT = {re.sub(r"[^a-z0-9³²]", "", a): k for k, v in _UNITS.items() for a in v.split() if a != "mt."}


def norm_unit(text: str | None) -> str | None:
    if (d := re.sub(r"[^\u0900-\u097f]", "", re.sub(r"^\s*प्रति\s*", "", text or ""))) in UNITS:
        return UNITS[d]
    t = re.sub(r"^(per|/)", "", re.sub(r"[^a-z0-9³²/]", "", (text or "").lower()))
    return _UNIT.get(t, t) or None


_STOP = set("of in and the for with to a an per as by on all complete including".split())


_SAME = {"earthwork": "excavation", "excavating": "excavation", "excavate": "excavation", "formwork": "shuttering", "centering": "shuttering", "tmt": "steel", "rebar": "steel", "reinforcement": "steel",
         "backfilling": "refilling", "filling": "refilling", "supplying": "supply", "providing": "supply", "laid": "laying", "jointed": "jointing", "rmt": "m"}


@lru_cache(8192)
def words(text: str) -> frozenset[str]:
    t = re.sub(r"\b(?:[a-z]\.){2,}[a-z]?\b\.?", lambda m: m[0].replace(".", ""), (text or "").translate(DIGITS).lower())      # P.C.C. -> pcc
    t = t.replace("reinforced cement concrete", "rcc").replace("plain cement concrete", "pcc").replace("ductile iron", "di").replace("earth work", "earthwork")
    out = (w[:-1] if len(w) > 3 and w.endswith("s") else w for w in re.findall(r"[a-z]+|\d+(?:\.\d+)?|[\u0900-\u0963\u0970-\u097f]+", t) if w not in _STOP and w != "mm")
    return frozenset(_SAME.get(w) or (english(w) if not w.isascii() else None) or w for w in out)


@lru_cache(200_000)
def _same_word(w: str, o: str) -> bool:
    """Two long words that differ by a misread letter or two. The cheap tests come first: they rule out almost every pair."""
    if 2 * min(len(w), len(o)) < .8 * (len(w) + len(o)):
        return False
    m = SequenceMatcher(None, w, o); return m.quick_ratio() >= .8 and m.ratio() >= .8


@lru_cache(400_000)
def _hit(w: str, other: frozenset[str]) -> bool:
    """A misread letter in a long word still counts."""
    return w in other or (len(w) > 4 and w.isalpha() and any(_same_word(w, o) for o in other if len(o) > 4))


@lru_cache(65536)
def alike(a: str, b: str) -> float | None:
    """0 to 1. None when either side has no words: a missing value is never a mismatch."""
    A, B = words(a), words(b)
    if not A or not B:
        return None
    both = sum(_hit(w, B) for w in A) + sum(_hit(w, A) for w in B)
    share = both / (len(A) + len(B))
    small, big = (A, B) if len(A) <= len(B) else (B, A)  # a short name inside a long contract description
    inside = sum(_hit(w, big) for w in small) / len(small) if len(small) >= 2 else 0
    return max(share, .9 * inside)


# ---------------------------------------------------------------- order

def page_index(paper: Paper, page_id: str) -> tuple[int, str]:
    return (paper.page_ids.index(page_id), "") if page_id in paper.page_ids else (len(paper.page_ids), page_id)


def ordered_rows(paper: Paper) -> list[Row]:
    place = {x: page_index(paper, x) for x in {r.page_id for r in paper.rows}}
    return sorted(paper.rows, key=lambda r: (place[r.page_id], r.order, r.id))


def ordered_papers(papers: list[Paper]) -> list[Paper]:
    """Every rule walks papers in this order, so the order of upload can't change a result."""
    return sorted(papers, key=lambda p: (p.kind, serial(p) or 0, p.id))


def serial(paper: Paper) -> int | None:
    """3 for "RA Bill 3"."""
    f = fig(paper, "bill_no")
    for t in (paper.number, f.text if f else None, paper.title):      # "1st & Final Bill"
        if m := re.match(r"\s*(\d{1,2})\s?(?:st|nd|rd|th)\b.{0,14}\bbill", t or "", re.I):
            return int(m[1])
        if re.match(r"\s*first\b.{0,14}\bbill", t or "", re.I):
            return 1
    for t in (paper.number, f.text if f else None, paper.title):
        m = re.search(r"(?:bill|ra|r\.a\.)\D{0,12}(\d{1,3})(?!\d)", t or "", re.I) or re.fullmatch(r"\s*(\d{1,3})\s*", t or "")
        if m:
            return int(m[1])
    return None


# ---------------------------------------------------------------- items: all lines matched together

@dataclass(frozen=True)
class ItemMatch:
    left: str                      # row id
    right: str
    certain: bool
    why: str
    figures: tuple[str, ...] = ()  # item number figures that are still open


def _assign(score: list[list[int]]) -> list[int]:
    """Best one-to-one matching of rows to columns (Hungarian method). Returns the column of each row; needs rows <= columns."""
    n, m, big = len(score), len(score[0]), 10 ** 12
    u, v, p, way = [0] * (n + 1), [0] * (m + 1), [0] * (m + 1), [0] * (m + 1)
    for i in range(1, n + 1):
        p[0], j0 = i, 0
        low, used = [big] * (m + 1), [False] * (m + 1)
        while True:
            used[j0], i0, delta, j1 = True, p[j0], big, 0
            for j in range(1, m + 1):
                if not used[j]:
                    cur = -score[i0 - 1][j - 1] - u[i0] - v[j]
                    if cur < low[j]:
                        low[j], way[j] = cur, j0
                    if low[j] < delta:
                        delta, j1 = low[j], j
            for j in range(m + 1):
                if used[j]:
                    u[p[j]] += delta
                    v[j] -= delta
                else:
                    low[j] -= delta
            j0 = j1
            if p[j0] == 0:
                break
        while j0:
            p[j0], j0 = p[way[j0]], way[j0]
    out = [-1] * n
    for j in range(1, m + 1):
        if p[j]:
            out[p[j] - 1] = j - 1
    return out


def unit_of(row: Row) -> str | None:
    f = figs(row)
    t = f["unit"].text if "unit" in f else None
    return norm_unit(t or next((f[k].unit for k in ("quantity", "upto_quantity", "quantity_limit", "previous_quantity", "weight") if k in f and f[k].unit), None)
                     or (re.split(r"\bper\b|/", f["rate"].unit)[-1] if "rate" in f and f["rate"].unit else None))


NUMBER, WORDS, UNIT, RATE, ENOUGH = 600, 700, 150, 120, 350


def _rate(row: Row) -> Decimal | None:
    f = fig(row, "rate", "agreed_rate"); return f.value if f else None


def _score(a: Row, b: Row, numbers: bool = True) -> int:
    na, nb, sim, ua, ub, ra, rb = norm_item(a.item_no), norm_item(b.item_no), alike(a.description, b.description), unit_of(a), unit_of(b), _rate(a), _rate(b)
    s = NUMBER if numbers and na and na == nb else 0
    if sim is not None:
        s += round(WORDS * sim) - (300 if sim < .1 else 0)
    if ua and ub:
        s += UNIT if ua == ub else -UNIT
    return s + (RATE if ra and ra == rb and (s or sim is not None) else 0)      # the same price speaks for a pair; another price never speaks against it, because that is what the rate check is there to find


def _numbering(left: list[Row], right: list[Row]) -> bool | None:
    """Do the two papers number their items alike? Told from the lines that share a number: same words or the same price speak for it, other words with another price against it. None: too few lines to say.
    A bill that leaves out one item of the agreement and counts on is one off from there to its end, and every price would look wrong."""
    by: dict[str, list[Row]] = {}
    for b in right:
        by.setdefault(norm_item(b.item_no), []).append(b)
    good = bad = 0
    for a in left:
        B = by.get(norm_item(a.item_no), []) if norm_item(a.item_no) else []
        if not B:
            continue
        ra = _rate(a); S = [(alike(a.description, b.description), _rate(b)) for b in B]
        if any(sim is not None and sim >= .8 or ra and ra == rb and (sim is None or sim >= .3) for sim, rb in S):
            good += 1
        elif all((sim is None or sim < .6) and ra and rb and ra != rb for sim, rb in S):
            bad += 1
    return True if good >= 3 and good >= 4 * bad else False if bad >= 2 and bad > good else None


def whose_price(price: Decimal | None, item: str | None, agreed: list[Row]) -> str | None:
    """The one other item of the agreement that has exactly this price, when the item itself has another one. Short round prices (100, 250) are shared by chance and say nothing."""
    if price is None or len(str(abs(price)).replace(".", "").strip("0")) < 3:
        return None
    own = norm_item(item); L = {norm_item(o.item_no) for o in agreed if o.item_no and _rate(o) == price}
    return next(iter(L)) if len(L) == 1 and own and own not in L else None


def _sure(a: Row, b: Row, others: list[Row], alike_numbers: bool | None) -> str | None:
    """Why a pair with the same item number may still be two different items. None: it is the same one."""
    sim, ra, rb = alike(a.description, b.description), _rate(a), _rate(b)
    if sim is not None and sim < .1:
        return "but the words are different"
    if not ra or not rb or ra == rb or sim is not None and sim >= .8 and alike_numbers:
        return None
    far = max(ra, rb) > (3 if alike_numbers else 2) * min(ra, rb)
    if sim is None:
        return "but there are no words to compare and the prices are far apart" if far else None
    if sim < .5:
        return "but the words and the price are different"
    if not alike_numbers and any(_rate(o) == ra and (s := alike(a.description, o.description)) is not None and s >= sim - .1 for o in others):
        return "but another line with these words has exactly this price"
    return "but the words differ a little and the prices are far apart" if sim < .8 and far else None


def match_items(left: list[Row], right: list[Row]) -> dict[str, ItemMatch]:
    """Number first, then words, unit and price. All lines are placed together, so one wrong guess can't steal another line's partner.
    Only a certain match may hold money: whatever leaves room for another partner is asked."""
    left, right = (sorted(x, key=lambda r: (norm_item(r.item_no), r.id)) for x in (left, right))
    if not left or not right:
        return {}
    width = max(len(left), len(right)); same = _numbering(left, right)
    score = [[_score(a, b, same is not False) for b in right] + [0] * (width + len(left) - len(right)) for a in left]
    # One line of the table was missed, and words and figures slid apart by a row: then several rows in turn carry exactly the price of another item. One such row alone may be a wrong price, which is a finding.
    slid = {a.id: k for a in left if (k := whose_price(_rate(a), a.item_no, right))} if same is not False else {}; slid = slid if len(slid) > 1 else {}
    out: dict[str, ItemMatch] = {}
    for i, j in enumerate(_assign(score)):
        if j < 0 or j >= len(right) or score[i][j] < ENOUGH:
            continue
        a, b = left[i], right[j]
        same_no = same is not False and bool(norm_item(a.item_no)) and norm_item(a.item_no) == norm_item(b.item_no)
        sim, ra, rb = alike(a.description, b.description), _rate(a), _rate(b)
        rival = max((s for k, s in enumerate(score[i][:len(right)]) if k != j), default=0)
        open_no = tuple(f.id for r in (a, b) if (f := fig(r, "item_no")) and not proved(f))
        if same_no and (doubt := f"but its price is exactly that of item {slid[a.id]}" if a.id in slid else _sure(a, b, [r for k, r in enumerate(right) if k != j], same)):
            certain, why, open_no = False, f"item number {a.item_no}, {doubt}", ()
        elif same_no and rival < score[i][j]:
            certain, why = not open_no, f"item number {a.item_no}"
        elif sim is not None and sim >= .6 and rival + 100 <= score[i][j] and (not ra or not rb or ra == rb or sim >= .8 and max(ra, rb) <= 2 * min(ra, rb)):
            certain, why, open_no = True, "same words and unit; the item number differs or is missing", ()
        else:
            certain, why, open_no = False, "looks like the same item, not certain", open_no if same_no else ()
        out[a.id] = ItemMatch(a.id, b.id, certain, why, open_no)
    return out


def by_price(rows: list[Row], papers: list[Paper]) -> dict[str, tuple[str, bool]]:
    """Bill lines whose number the book does not know, because the bill leaves it out ("Above 125 %") or counts in its own way -> the item of the book with the same price.
    True: the quantity or the amount is the same too, two figures of two papers. False: only the price fits, and only one item and one line have it. A person has to look before money hangs on that."""
    B: dict[str, dict[str, set]] = {}
    for p in papers:
        if p.kind == PaperKind.MEASUREMENT_BOOK:
            for r in p.rows:
                if r.item_no and r.kind in ("total", "part_total", "book_rate", "book_amount"):
                    S = B.setdefault(norm_item(r.item_no), {"rate": set(), "total": set(), "amount": set()})
                    for n, name in (("rate", "rate"), ("total", "total"), ("quantity", "total"), ("amount", "amount")):
                        if (f := fig(r, n)) and f.value:
                            S[name].add(f.value)
    long = lambda v: v is not None and len(str(abs(v)).replace(".", "").strip("0")) >= 3
    price = {r.id: _rate(r) for r in rows}; out: dict[str, tuple[str, bool]] = {}
    for r in rows:
        v, q, a = price[r.id], fig(r, "quantity"), fig(r, "amount"); n = norm_item(r.item_no)
        if not long(v) or n in B and (not B[n]["rate"] or v in B[n]["rate"]):
            continue
        C = [k for k in sorted(B) if v in B[k]["rate"]]; both = [k for k in C if q and long(q.value) and q.value in B[k]["total"] or a and long(a.value) and a.value in B[k]["amount"]]
        if len(both) == 1:
            out[r.id] = (both[0], True)
        elif len(C) == 1 and not n and sum(x == v for x in price.values()) == 1:
            out[r.id] = (C[0], False)
    return out


def item_keys(row: Row, known: set[str]) -> list[str]:
    """A row may be measured for two items at once: "7, 8"."""
    n = norm_item(row.item_no)
    if not n or n in known:
        return [n] if n else []
    parts = [norm_item(p) for p in re.split(r"[,&+/]|\band\b", row.item_no or "") if norm_item(p)]
    return parts if parts and all(p in known for p in parts) else [n]


# ---------------------------------------------------------------- the measurement book, page by page

@dataclass
class Segment:
    """What one page of the book holds for one item."""
    paper: Paper
    page_id: str
    item: str
    rows: list[Row] = field(default_factory=list)
    brought: Row | None = None
    totals: list[tuple[int, Row]] = field(default_factory=list)   # (rows seen before it, row)
    carried: Row | None = None
    heads: list[Row] = field(default_factory=list)                # headings that name the item, where the number is a figure of its own

    def foot(self) -> Row | None:
        """The figure that leaves this page."""
        return self.carried or (self.totals[-1][1] if self.totals else None)


SKIPPED = {"note", "struck_out", "heading", "part_total", "book_rate", "book_amount"}


def book_segments(paper: Paper, known: set[str]) -> tuple[list[Segment], list[Row]]:
    """Segments in page order, and the measurement rows that carry no item number.
    A total or a carried figure without a number belongs to the item written above it; a brought figure to the item below it."""
    segs: dict[tuple[str, str], Segment] = {}
    loose: list[Row] = []
    rows = [r for r in ordered_rows(paper) if r.kind not in SKIPPED]
    for i, r in enumerate(rows):
        keys = item_keys(r, known)
        if not keys:
            if r.kind == "measurement":
                loose.append(r)
                continue
            near = rows[i + 1:] if r.kind == "brought_forward" else rows[:i][::-1]
            keys = next((item_keys(n, known) for n in near if n.page_id == r.page_id and n.item_no), [])
        for k in keys:
            s = segs.setdefault((r.page_id, k), Segment(paper, r.page_id, k))
            if r.kind == "measurement":
                s.rows.append(r)
            elif r.kind == "brought_forward":
                s.brought = s.brought or r
            elif r.kind == "carried_forward":
                s.carried = r
            elif r.kind == "total":
                s.totals.append((len(s.rows), r))
    for r in ordered_rows(paper):
        if r.kind == "note" and fig(r, "item_no"):
            for k in item_keys(r, known):
                if s := segs.get((r.page_id, k)):
                    s.heads.append(r)
    return list(segs.values()), loose


STEPS = {"gross", "deductions", "net"}


def own_total(segs: list[Segment], q) -> tuple[Segment, Row] | None:
    """A book can keep two totals under one number: "Up to 125 %: 300" and "Above 125 %: 3570.12". The total that is the quantity of the bill line belongs to it.
    A total less its deductions is no such pair: there the bill has to follow the net."""
    if q is None or not q:
        return None
    for s in segs:
        T = [r for r in ordered_rows(s.paper) if r.page_id == s.page_id and r.kind in ("total", "part_total") and norm_item(r.item_no) == s.item]
        if len(T) > 1 and not any(r.basis in STEPS for r in T) and (hit := next((r for r in T if (f := fig(r, "total", "quantity")) and f.value == q), None)):
            return s, hit
    return None


def also_there(segs: list[Segment], q) -> Row | None:
    """The quantity of the bill as a total somewhere else on the same pages of the book, or on the pages beside them. Then the book may well mean that one, and we took the wrong one."""
    if q is None or not q:
        return None
    for s in segs:
        k = s.paper.page_ids.index(s.page_id) if s.page_id in s.paper.page_ids else 0; near = set(s.paper.page_ids[max(0, k - 1):k + 2]) | {s.page_id}
        for r in ordered_rows(s.paper):
            mine = norm_item(r.item_no) == s.item
            if r.page_id in near and r.kind in ("total", "part_total") and not (mine and r.basis in STEPS) and (f := fig(r, "total", "quantity")) and (f.value == q or f.state == State.REVIEW and any(c.text.replace(",", "") == str(q) for c in f.candidates)):
                return r
    return None


def carry_pairs(segs: list[Segment]) -> list[tuple[Segment | None, Segment]]:
    """(page that carries, page that brings) for one item, over all its pages in order. None when the page before is not in the file."""
    out: list[tuple[Segment | None, Segment]] = []
    for i, s in enumerate(segs):
        if s.brought:
            out.append((segs[i - 1] if i else None, s))
    return out


# ---------------------------------------------------------------- number links

@dataclass(frozen=True)
class Link:
    kind: str                      # item, pipe, batch, invoice, bill, receipt, carry
    key: str
    left: str                      # row or paper id
    right: str
    left_paper: str
    right_paper: str
    certain: bool
    p: float                       # chance that both really say the same
    why: str
    figures: tuple[str, ...] = ()


def id_options(f: Figure) -> dict[str, float]:
    """Every likely reading of a number, with its chance. One box with a list gives each number chance 1 when proved."""
    if f.state in (State.BLANK, State.PAPER_MISSING):
        return {}
    if proved(f):
        return {k: 1.0 for k in id_set(f.text or str(f.value))}
    out: dict[str, float] = {}
    for c in f.candidates:
        for k in id_set(c.text):
            out[k] = min(1.0, out.get(k, 0.0) + c.p)
    if not out and f.text:
        out = {k: .5 for k in id_set(f.text)}
    return out


def _bills_named(paper: Paper) -> list[Figure]:
    return many(paper, "bill_no") if paper.kind not in (PaperKind.LAST_BILL, PaperKind.RUNNING_BILL) else []


def build_links(papers: list[Paper], least: float = .02) -> list[Link]:
    """All links in the file. Sorted, so the same file always gives the same list."""
    papers = ordered_papers(papers)
    out: list[Link] = []
    for kind, name in (("pipe", "pipe_no"), ("batch", "batch_no"), ("invoice", "invoice_no"), ("receipt", "lr_no")):
        seen: dict[str, list[tuple[float, bool, str, Paper, Figure]]] = {}
        for p in papers:
            holders = [(p.id, f) for f in many(p, name)] + [(r.id, f) for r in ordered_rows(p) for f in many(r, name)]
            for owner, f in holders:
                for key, chance in id_options(f).items():
                    seen.setdefault(key, []).append((chance, proved(f), owner, p, f))
        for key, hits in seen.items():
            for i, (pa, oka, a, papa, fa) in enumerate(hits):
                for pb, okb, b, papb, fb in hits[i + 1:]:
                    if a != b and pa * pb >= least:
                        sure = oka and okb
                        out.append(Link(kind, key, a, b, papa.id, papb.id, sure, pa * pb, f"same {kind} number {key}" + ("" if sure else ", not proved"), (fa.id, fb.id)))
    bills = [p for p in papers if p.kind in (PaperKind.LAST_BILL, PaperKind.RUNNING_BILL, PaperKind.FREIGHT_BILL)]
    agreed = [r for p in papers if p.kind == PaperKind.AGREEMENT for r in p.rows if r.kind == "rate_line"]
    owner = {r.id: p.id for p in papers for r in p.rows}
    for b in bills:
        lines = [r for r in b.rows if r.kind == "bill_line"]
        earlier = [r for o in bills if o is not b and (serial(o) or 0) < (serial(b) or 0) for r in o.rows if r.kind == "bill_line"]
        for others in (agreed, earlier):
            for m in match_items(lines, others).values():
                key = next(norm_item(r.item_no) for r in lines if r.id == m.left)
                out.append(Link("item", key, m.left, m.right, b.id, owner[m.right], m.certain, 1.0 if m.certain else .5, m.why, m.figures))
        for p in papers:
            for f in _bills_named(p):
                m = re.search(r"\d+", f.text or "")
                if m and serial(b) == int(m[0]):
                    out.append(Link("bill", m[0], p.id, b.id, p.id, b.id, proved(f), 1.0 if proved(f) else .5, f"names bill {m[0]}", (f.id,)))
    known = {norm_item(r.item_no) for b in bills for r in b.rows if r.item_no} | {norm_item(r.item_no) for r in agreed}
    for item, segs in book_items(papers, known)[0].items():
        for a, b in carry_pairs(segs):
            if a and (foot := a.foot()):
                fa, fb = fig(foot, "carried_forward", "total", "quantity"), fig(b.brought, "brought_forward", "quantity", "total")
                sure = proved(fa) and proved(fb)
                out.append(Link("carry", item, foot.id, b.brought.id, a.paper.id, b.paper.id, sure, 1.0 if sure else .5,
                                "carried forward to the next page of the same item", tuple(f.id for f in (fa, fb) if f)))
        for b in bills:
            for r in b.rows:
                if r.kind == "bill_line" and norm_item(r.item_no) == item:
                    for s in segs:
                        head = next((f for h in s.heads if (f := fig(h, "item_no"))), None)
                        for m in s.rows:
                            f = fig(m, "item_no") or head
                            sure = f is None or proved(f)
                            out.append(Link("item", item, r.id, m.id, b.id, s.paper.id, sure, 1.0 if sure else .5, f"item number {item}", (f.id,) if f else ()))
    return sorted(set(out), key=lambda l: (l.kind, l.key, l.left, l.right, l.figures))


def book_items(papers: list[Paper], known: set[str]) -> tuple[dict[str, list[Segment]], list[tuple[Paper, Row]]]:
    """All pages of all books, by item, in order."""
    items: dict[str, list[Segment]] = {}
    loose: list[tuple[Paper, Row]] = []
    for p in ordered_papers(papers):
        if p.kind == PaperKind.MEASUREMENT_BOOK:
            segs, lost = book_segments(p, known)
            loose += [(p, r) for r in lost]
            for s in segs:
                items.setdefault(s.item, []).append(s)
    return items, loose
