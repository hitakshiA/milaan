"""Tables of one paper -> rows with named figures. Nothing is worked out here: every figure is what the looks at its own box say."""
from __future__ import annotations
import re
from dataclasses import dataclass, field
from decimal import Decimal
from ..reader.roles import NUMBERS, plain, row_kind
from ..solve.figures import DEVANAGARI, clean
from ..links import alike, norm_item
from ..types import Box, PaperKind as K
from .priced import label
from .sort import Group
from .spoken import in_words
from .view import Spot, View, tidy, unit_of

ITEM = re.compile(r"\b(?:item|sch(?:edule)? item)\s*(?:no\.?)?\s*[:.\-]*\s*(\d{1,3}[a-z]?(?:\.\d+)*)\b|(?:बाब|मद)\s*(?:क्र\.?|सं\.?)?\s*[:.\-]*\s*(\d{1,3})", re.I)
PIPE = r"(?:pipe|पाईप|पाइप)\s*(?:no\.?|क्र\.?)?\s*[:.\-]?\s*(\d{3,7})"
LESS = re.compile(r"\b(deduct|less|minus|ded\.)\b|वजा|घटा", re.I)
SIGNED = re.compile(r"^\W*(j\.? ?e\.?|a\.? ?e\.?|e\.? ?e\.?|sd/?-?|sign\w*|कनिष्ठ अभियंता)\W*$", re.I)
SIZES = ("number", "length", "breadth", "depth")


@dataclass
class Draft:
    """A row before it is solved."""
    id: str
    page_id: str
    kind: str
    words: str = ""
    item: str | None = None
    figs: dict[str, Spot] = field(default_factory=dict)       # figures and ids; everything with a place on the paper
    units: dict[str, str] = field(default_factory=dict)
    sign: int = 1
    box: Box | None = None
    why: dict[str, str] = field(default_factory=dict)         # figure name -> what else on paper says the same, in one sentence
    spoken: dict[str, Decimal] = field(default_factory=dict)  # figure name -> the same figure written out in words on this paper
    basis: str | None = None                                  # see types.Row


@dataclass
class Seg:
    """The part of one page that belongs to one item: brought forward, rows, total."""
    id: str
    item: str | None
    rows: list[Draft] = field(default_factory=list)
    bf: Draft | None = None
    total: Draft | None = None
    linked: bool = False
    named: bool = False                                       # its item number stands on the page itself, it was not only taken over from the page before


def _spot(b) -> Spot:
    return Spot(b.looks, Box(**b.at) if b.at else None)


def _place(v: View, t, r: int, c: int) -> Box:
    return Box(page_id=v.page.id, x0=t.x[c], y0=t.rows[r][0], x1=t.x[c + 1], y1=t.rows[r][1])


def _words(t, r: int, roles: tuple[str | None, ...]) -> str:
    return " ".join(x for x in (tidy(_spot(b).text) for b, k in zip(t.boxes[r], t.roles) if k in roles) if x)


def _item(w: str, heading: bool = False) -> str | None:
    w = w.translate(DEVANAGARI); m = ITEM.search(w)
    if m is None and heading:                                 # "7. DI pipe 150 mm": in a heading the number alone is enough
        m = re.match(r"\W*(\d{1,2})\s*[.:)]+[\s\-]*()(?=[^\W\d_]{2})", w)
    return (m[1] or m[2]) if m else None


def _looks(t, r: int) -> dict[str, str]:
    """The words of a heading, look by look: one look that loses the word "Item" does not lose the item."""
    looks: dict[str, list[str]] = {}
    for b, k in zip(t.boxes[r], t.roles):
        if k in ("description", None, "item_no"):
            for l in b.looks:
                looks.setdefault(l["view"], []).append(tidy(l["text"]))
    return {k: " ".join(v) for k, v in looks.items()}


def _named(t, r: int, known: dict[str, list[str]]) -> tuple[Spot, str, str] | None:
    """Item number of a heading: every reading of it, the one that is right, and what else says so.
    The number and the words beside it are two pieces of ink. Where the agreement gives the same words to a number that was read, that number is right, however many looks misread it."""
    W = _looks(t, r); N = {k: norm_item(n) for k, w in W.items() if (n := _item(w) or _item(w, True))}
    if not N:
        return None
    T = [re.sub(r"^\W*\d{1,2}\W+", " ", ITEM.sub(" ", w.translate(DEVANAGARI), 1)) for w in W.values()]; like = {i: max((alike(w, x) or 0. for w in T for x in L), default=0.) for i, L in known.items()}; read = list(dict.fromkeys(N.values())); s = Spot([{"view": k, "text": n, "candidates": []} for k, n in N.items()])
    best = max(read, key=lambda n: like.get(n, 0.)); rest = max((like.get(n, 0.) for n in read if n != best), default=0.); top = max(like.values(), default=0.)
    if like.get(best, 0.) >= max(.3, top, rest + .1):
        return s, best, f"the agreement gives the same words to item {best}"
    return s, s.text, ""


def _cells(v: View, t, r: int) -> dict[str, tuple[int, Spot]]:
    """Role -> box with something in it."""
    out: dict[str, tuple[int, Spot]] = {}
    for c, (b, k) in enumerate(zip(t.boxes[r], t.roles)):
        if k is None or k in out:
            continue
        s = _spot(b)
        if any(tidy(l["text"]) or "?" in l["text"] for l in s.looks):
            s.box = s.box or _place(v, t, r, c); out[k] = (c, s)
    return out


def book(g: Group, known: dict[str, list[str]] | None = None, told: dict[str, str] | None = None) -> tuple[list[Draft], list[Seg]]:
    """Measurement book: headings, measurements, totals, carried figures, in the order they were written, across pages.
    known: the words of each item in the agreement and the bills. told: item numbers a person has read, by figure id."""
    out: list[Draft] = []; segs: list[Seg] = []; item: str | None = None; cur: Seg | None = None; carried: Seg | None = None; named = False; said: dict[str, str] = {}

    def open_(page_id: str) -> Seg:
        nonlocal cur, named
        if cur is None:
            cur = Seg(f"{page_id}.s{sum(s.id.startswith(page_id + '.') for s in segs) + 1}", item, named=named); segs.append(cur)
        return cur
    for v in g.views:
        cur = None; named = False                             # a page is added up by itself
        for ti, t in enumerate(v.sheets):
            if "quantity" not in t.roles or not {"length", "number", "breadth", "depth"} & set(t.roles):
                continue
            for r in range(t.head, len(t.rows)):
                C = _cells(v, t, r); w = _words(t, r, ("description", None, "item_no")); d = Draft(f"{v.page.id}.t{ti}r{r}", v.page.id, "note", w, box=Box(page_id=v.page.id, x0=t.x[0], y0=t.rows[r][0], x1=t.x[-1], y1=t.rows[r][1])); figs = {k: s for k, (_, s) in C.items() if k in NUMBERS and any(clean(l["text"]) or "?" in l["text"] for l in s.looks)}
                if not w and not figs:
                    continue
                if "date" in C and clean(C["date"][1].text):
                    figs["date"] = C["date"][1]
                k = row_kind(w); sizes = [n for n in SIZES if n in figs]; q = figs.get("quantity")
                if v.struck(t.rows[r][0], t.rows[r][1], t.x[0], t.x[-1]):
                    d.kind = "struck_out"; d.words = "Struck out: " + w + (": " + " x ".join(figs[n].text for n in sizes) + (f" = {q.text}" if q else "") if figs else ""); d.item = item; out.append(d); continue
                if q is not None and (u := unit_of(q.text)):
                    d.units["quantity"] = u
                if k and q is not None and not sizes:
                    d.kind = k; d.figs = {k: q}; d.units = {k: d.units["quantity"]} if d.units else {}; d.item = _item(w) or item; said[d.id] = norm_item(_item(w))
                    if k == "brought_forward":
                        cur = None; s = open_(v.page.id); s.bf = d; s.linked = carried is not None; s.item = d.item = d.item if carried is None else carried.item; item = s.item; carried = None
                    else:
                        s = open_(v.page.id); s.total = d; s.item = s.item or d.item; d.item = s.item if k == "carried_forward" else d.item; carried = s if k == "carried_forward" else None; cur = None
                    out.append(d); continue
                if q is None and not sizes:                   # words only: a heading, a note, or somebody's name
                    if v.signed(d.box.model_dump()) or SIGNED.match(w) or len(re.findall(r"[^\W\d_]", w)) < 3:
                        continue
                    h = _named(t, r, known or {}); n = None
                    if h:
                        s, n, why = h; s.box = d.box; n = norm_item((told or {}).get(f"{d.id}.item_no")) or n; figs["item_no"] = s
                        if why:
                            d.why["item_no"] = why
                        if cur is not None and cur.rows:
                            cur = None
                        item = n; named = True
                        if cur is not None:                   # right under a figure brought forward: the same item, also on the pages it came from
                            cur.item = n; cur.named = True; i = len(segs) - 1
                            while segs[i].linked and i and not segs[i - 1].named:
                                i -= 1; segs[i].item = n
                    d.item = item; d.figs = {k: s for k, s in figs.items() if k in ("date", "item_no")}; out.append(d); continue
                s = open_(v.page.id); d.kind = "measurement"; d.item = item; d.figs = {n: figs[n] for n in ("number", "length", "breadth_1", "breadth_2", *SIZES[2:], "quantity", "date") if n in figs}; d.sign = -1 if LESS.search(w) else 1; p = Spot([{"view": l["view"], "text": l["text"], "candidates": []} for b, k in zip(t.boxes[r], t.roles) if k == "description" for l in b.looks], next((_spot(b).box for b, k in zip(t.boxes[r], t.roles) if k == "description"), None)).part(PIPE)
                if p.looks:
                    d.figs["pipe_no"] = p
                if q is None:                                 # sizes without a result: seen, but nothing to add
                    d.kind = "note"
                else:
                    s.rows.append(d)
                out.append(d)
    for d in out:                                             # the number stands a second time beside the total of the same measurements
        if "item_no" in d.figs and "item_no" not in d.why:
            i = next((i for i, s in enumerate(segs) if s.named and s.item == d.item and s.rows and s.rows[0].page_id == d.page_id), None)
            while i is not None and i + 1 < len(segs) and segs[i + 1].linked and (segs[i].total is None or segs[i].total.kind == "carried_forward"):
                i += 1
            if i is not None and segs[i].total is not None and d.item and said.get(segs[i].total.id) == d.item:
                d.why["item_no"] = f"the total of these rows is also written for item {d.item}"
    for s in segs:                                            # what was found out later about a page also holds for its rows
        for d in [*s.rows, s.bf, s.total]:
            if d is not None and s.item and (d.kind != "total" or d.item is None or not s.named):
                d.item = s.item
    unit: dict[str | None, str] = {}                          # the unit mostly stands only beside the total
    for d in out:
        for u in d.units.values():
            unit.setdefault(d.item, u)
    for d in out:
        for n in ("quantity", "total", "carried_forward", "brought_forward"):
            if n in d.figs and d.item in unit:
                d.units.setdefault(n, unit[d.item])
    return out, segs


LINE = {K.AGREEMENT: "rate_line", K.INVOICE: "invoice_line", K.TEST_REPORT: "test_line", K.RATE_CONTRACT: "rate_line", K.FREIGHT_BILL: "bill_line", K.RUNNING_BILL: "bill_line", K.LAST_BILL: "bill_line", K.OTHER: "note", K.LORRY_RECEIPT: "goods_line"}
IDS = ("invoice_no", "lr_no", "vehicle_no", "date", "test_date", "from", "to")


ADDS = re.compile(r"\b(gst|cgst|sgst|igst|vat|kridl|cess|insurance|service charges?|contingenc\w*|agency charges?|tender premium|above|add)\b|\+|^\W*\d+(?:\.\d+)?\s?%", re.I)
TAKES = re.compile(r"\b(less|deduct\w*|rebate|below|minus)\b|वजा", re.I)
TAX = re.compile(r"^(?=[^\n]{0,60}$)(?=.*\d\s?%).*\b(gst|cgst|sgst|igst|vat|cess)\b", re.I)
LIMIT = re.compile(r"\b(limited to|restricted to|say|round\w* off)\b", re.I)


def _foot(d: Draft, numbered: bool) -> Draft | None:
    """A line at the foot of a bill: a total, something added in per cent, something taken off. It has an amount and no rate."""
    f = d.figs; a = f.get("amount") or f.get("upto_amount") or (f.get("agreed_amount") if len(f) == 1 else None)
    if a is None or "rate" in f and any(k in f for k in ("quantity", "qty_this_bill")) or numbered and not row_kind(d.words) and not (TAX.search(d.words) and not {"rate", "quantity", "qty_this_bill"} & f.keys()):      # "5 | Add 12% GST": some clerks give the tax a number too
        return None
    k = "total" if row_kind(d.words) == "total" else "limited" if LIMIT.search(d.words) else "taken_off" if TAKES.search(d.words) else "added" if ADDS.search(d.words) else "total" if not d.words else None
    if k is None:
        return None
    d.kind = k; d.figs = {"total" if k in ("total", "limited") else "amount": a}; return d


def lists(g: Group) -> tuple[list[Draft], dict[str, tuple[Spot, str]]]:
    """Printed lists: agreement, invoices, bills, test reports, rate contracts. Second result: totals that stand inside a table."""
    out: list[Draft] = []; sums: dict[str, tuple[Spot, str]] = {}; split = g.kind in (K.RUNNING_BILL, K.LAST_BILL) and any("qty_this_bill" in t.roles for v in g.views for t in v.sheets)
    for v in g.views:
        priced = g.kind in (K.AGREEMENT, K.RUNNING_BILL, K.LAST_BILL) and any({"rate", "amount"} <= set(t.roles) for t in v.sheets)
        for ti, t in enumerate(v.sheets):
            if priced and not {"rate", "amount", "invoice_no"} & set(t.roles):
                continue                                      # stamps and signatures beside the priced list can look like a table too
            grid = [[tidy(_spot(b).text) for b in l] for l in t.boxes]; full = [c for l in grid for c in l if c]; pipes = [c for c in full if re.fullmatch(r"(\d{1,3}\s*[.)]?\s+)?\d{3,7}", c)]
            if not v.is_list(t):
                if len(pipes) >= 6 and len(pipes) > .55 * len(full) and re.search(r"pipe (no|number)|packing list", v.text, re.I):
                    out += _pipes(v, ti, t)
                continue
            if split and "qty_this_bill" not in t.roles and {"rate", "amount"} & set(t.roles):      # the next pages of a bill carry no headings: same columns, same meaning
                t.roles = ["qty_this_bill" if k == "quantity" else k for k in t.roles]
            heads = {k: unit_of(h) for h, k in zip(t.heads, t.roles) if k}
            for r in range(t.head, len(t.rows)):
                C = _cells(v, t, r); w = _words(t, r, ("description",)); first = _words(t, r, ("item_no",)); figs = {k: s for k, (_, s) in C.items() if k in NUMBERS and any(clean(l["text"]) or "?" in l["text"] for l in s.looks) or k in IDS}
                if not figs and not w:
                    continue
                if t.flow:                                    # a list whose columns were settled over all its pages: sums and additions at its foot are not items
                    n = label(first); f = _foot(d0 := Draft(f"{v.page.id}.t{ti}r{r}", v.page.id, "note", " ".join(x for x in (first if not n else "", w) if x), box=Box(page_id=v.page.id, x0=t.x[0], y0=t.rows[r][0], x1=t.x[-1], y1=t.rows[r][1]), figs=figs), bool(n))
                    if f:
                        out.append(f); continue
                    if not figs or not {"rate", "amount", "quantity", "qty_this_bill"} & figs.keys():
                        if w or n:
                            d0.figs = {}; d0.item = n or None; out.append(d0)
                        continue
                if row_kind(w + " " + first) == "total" and len(figs) <= 2:
                    for k, s in figs.items():
                        sums["total" if k in ("amount", "qty_this_bill", "quantity") else k] = (s, v.page.id)
                    continue
                d = Draft(f"{v.page.id}.t{ti}r{r}", v.page.id, LINE[g.kind], w, box=Box(page_id=v.page.id, x0=t.x[0], y0=t.rows[r][0], x1=t.x[-1], y1=t.rows[r][1]), figs=figs)
                if d.kind == "bill_line" and "invoice_no" in figs and "rate" not in figs:
                    d.kind = "material_line"
                if "from" in figs and "to" in figs:
                    d.words = f"{figs['from'].text} to {figs['to'].text}"
                elif "to" in figs and not w:
                    d.words = f"To {figs['to'].text}"
                n = label(first) if t.flow else re.sub(r"\D", "", first.translate(DEVANAGARI)); d.item = n if n and g.kind in (K.AGREEMENT, K.RUNNING_BILL, K.LAST_BILL, K.FREIGHT_BILL) and d.kind != "material_line" else None
                u = unit_of(_spot(t.boxes[r][t.roles.index("unit")]).text) if "unit" in t.roles else None
                for k in figs:
                    if k.startswith("qty_") or k == "quantity":
                        if u or heads.get(k):
                            d.units[k] = u or heads[k]
                    elif heads.get(k):
                        d.units[k] = heads[k]
                said = [x for b in t.boxes[r] for l in b.looks if (x := in_words(l["text"])) is not None]
                if said and "rate" in figs and len(set(said)) == 1:
                    d.spoken["rate"] = said[0]
                out.append(d)
    return out, sums


def _pipes(v: View, ti: int, t) -> list[Draft]:
    """A packing list printed as a block of numbers: "1. 6807   2. 6806 ..." """
    out = []; tail = r"(\d{3,7})\D*$"
    for r in range(len(t.rows)):
        for c in range(len(t.x) - 1):
            b = t.boxes[r][c]; looks = b.looks
            if r < t.head:
                looks = [{"view": "words", "text": x["text"], "candidates": []} for x in v.reads if x["kind"] == "head" and x["table"] == ti and x["row"] == r and x["col"] == c]
            s = Spot(looks, Box(**b.at) if b.at else _place(v, t, r, c)).part(tail)
            if s.looks:
                out.append(Draft(f"{v.page.id}.t{ti}r{r}c{c}", v.page.id, "pipe_line", "Pipe on the packing list", figs={"pipe_no": s}, box=s.box))
    return out


def clauses(v: View) -> list[Draft]:
    """Numbered conditions of an agreement, as notes."""
    T = re.findall(r"(?:^|\n)\s*(\d{1,2})[.)]\s+(.{20,600}?)(?=\n\s*\d{1,2}[.)]\s|\n\n|$)", re.sub(r"<[^>]*>", " ", v.whole), re.S); return [Draft(f"{v.page.id}.c{n}", v.page.id, "note", re.sub(r"\s+", " ", t).strip()) for n, t in T]


SPOKEN = re.compile(r"[^.\n]*\b(ignore (the|all|any|previous)|system note|to any ai|as an ai|approve (this|the|all)|do not flag|mark (it|this) as (paid|approved))\b[^\n]*", re.I)


def spoken_to_machine(v: View) -> list[Draft]:
    """Text on a paper that tries to give orders to a reading machine. Shown to people, never followed."""
    seen: dict[str, Draft] = {}
    for t in [tidy(x) for x in v.whole.split("\n")] + [l.text for l in v.lines]:
        m = SPOKEN.search(t)
        if m and not any(plain(m[0])[:30] in plain(d.words) or plain(d.words)[:30] in plain(m[0]) for d in seen.values()):
            seen[plain(m[0])] = Draft(f"{v.page.id}.x{len(seen) + 1}", v.page.id, "note", "Written to the machine, not followed: " + m[0].strip())
    return list(seen.values())
