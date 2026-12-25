"""A file of papers -> pieces that can be found: every row, every labelled value, every line of text.

A row alone says little ("2 x 45.00 x 0.15 = 13.50"). So each piece carries what a person sees around it: which paper, which page, which item and its heading, and the names of its columns.
"""
from __future__ import annotations
import re
from collections import defaultdict
from dataclasses import dataclass, field
from ..build.view import tidy
from ..engine import PageReads
from ..links import norm_item
from ..reader.led import spread
from ..types import Box, Figure, Paper, Row, State

NAMES = {"qty_upto_date": "quantity up to date", "qty_last_bill": "quantity up to last bill", "qty_this_bill": "quantity this bill", "qty_agreement": "quantity agreed", "agreed_rate": "rate agreed", "agreed_amount": "amount agreed", "previous_rate": "rate up to last bill", "previous_amount": "amount up to last bill", "upto_rate": "rate up to date", "upto_amount": "amount up to date", "grand_total": "grand total", "lr_no": "receipt number", "invoice_no": "invoice number", "pipe_no": "pipe number", "from": "from", "to": "to", "agreement_no": "agreement number", "bill_no": "bill number", "report_no": "report number", "contract_no": "contract number", "vehicle_no": "lorry number", "test_date": "date of test", "number": "number", "cgst": "CGST tax", "sgst": "SGST tax", "igst": "IGST tax", "pipe_from_no": "pipe numbers from", "pipe_to_no": "pipe numbers to"}


@dataclass
class Passage:
    page_id: str
    paper: Paper | None
    text: str                                                 # what stands on the paper
    around: str                                               # paper, page, item: what a person sees around it
    box: Box | None = None
    figures: dict[str, Figure] = field(default_factory=dict)
    row: Row | None = None
    head: str = ""                                            # the item and its name
    kind: str = "line"                                        # row, field, party, line, beside
    labels: list[tuple[str, str]] = field(default_factory=list)   # a row of a printed table: the heading over each value

    def told(self) -> str:
        """The piece as one line for the search models: which paper, which item, then what stands there."""
        t = f"{self.paper.title} ({self.paper.kind.value.replace('_', ' ')})" if self.paper else "Page"; return f"{t}{'. ' + self.head if self.head else ''}. {self.text}"


def name_of(field: str) -> str:
    return NAMES.get(field, field.replace("_", " "))


def shown(f: Figure) -> str:
    return (f.text or "") + (f" {f.unit}" if f.unit and f.unit.lower() not in (f.text or "").lower() else "")


MONEY = ("income_tax", "labour_cess", "welfare_fund", "royalty", "security_deposit", "retention", "penalty")


def _whole(x: PageReads) -> str:
    """The longest reading of the whole page that came to its end."""
    return max((r["text"] for r in x.reads if r["kind"] == "page" and r.get("finish") != "length"), key=len, default="")


def _all(boxes: list[Box]) -> Box | None:
    return Box(page_id=boxes[0].page_id, x0=min(b.x0 for b in boxes), y0=min(b.y0 for b in boxes), x1=max(b.x1 for b in boxes), y1=max(b.y1 for b in boxes)) if boxes else None


def passages(papers: list[Paper], reads: list[PageReads]) -> list[Passage]:
    out: list[Passage] = []; of = {i: p for p in papers for i in p.page_ids}; items: dict[str, str] = {}
    for p in papers:                                          # the agreement tells what an item is about
        if p.kind in ("agreement", "running_bill"):
            for r in p.rows:
                if r.item_no and r.description:
                    items.setdefault(norm_item(r.item_no), r.description)
    printed: dict[str, set[str]] = defaultdict(set); about = {x.page_id: _title(_blocks(_whole(x))) for x in reads}
    for p in papers:
        head = f"{p.kind.value.replace('_', ' ')} {p.title} {p.number or ''} {p.party or ''}"; H: dict[str, str] = {}
        for n, f in p.fields.items():
            if f.text and f.box:
                out.append(Passage(f.box.page_id, p, f"{re.sub(r' [2-9]$', '', name_of(n))}: {shown(f)}", head, f.box, {n: f}, head=about.get(f.box.page_id, "") if len(p.page_ids) > 1 else "", kind="field")); printed[f.box.page_id].add(re.sub(r"\W", "", f.text.lower()))
            elif n in MONEY and p.page_ids:                   # written by hand, and nobody has seen it at one exact place: the search says where, not what
                out.append(Passage(p.page_ids[0], p, f"{name_of(n)}, deducted from the bill: written by hand, not read for certain yet", head, None, {n: f}, kind="unread"))
        for r in p.rows:
            k = norm_item(r.item_no)
            if r.kind in ("note", "heading") and k and r.description:
                H[k] = r.description
            t = " ".join(x for x in [r.description] + [f"{name_of(n)} {shown(f)}" for n, f in r.figures.items() if f.text] if x)
            if t:
                b = _all([f.box for f in r.figures.values() if f.box]); out.append(Passage(r.page_id, p, t, f"{head} {f'item {r.item_no}' if r.item_no else ''} {H.get(k, '')} {items.get(k, '')}", b, r.figures, r, f"item {r.item_no} {H.get(k, '') or items.get(k, '')}".strip() if r.item_no and r.description not in (H.get(k), items.get(k)) else f"item {r.item_no}" if r.item_no else "", "row"))
    for p in papers:                                          # who the paper is from: a label and a name that stand apart on the paper
        if p.party and p.page_ids:
            out.append(Passage(p.page_ids[0], p, f"{ROLE.get(p.kind.value, 'party')}: {p.party}", f"{p.kind.value.replace('_', ' ')} {p.title} {p.number or ''}", _where(p.party, _lines(next((x for x in reads if x.page_id == p.page_ids[0]), None))), kind="party"))
    done: dict[str, list[set[str]]] = defaultdict(list)
    for q in out:
        done[q.page_id].append(set(re.findall(r"\w+", q.text.lower())))
    for x in reads:
        p = of.get(x.page_id); head = f"{p.kind.value.replace('_', ' ')} {p.title} {p.number or ''}" if p else ""; L = _lines(x); B = _blocks(_whole(x)); had: set[str] = set()
        top = _title(B)
        for t, V in B:
            w = set(re.findall(r"\w+", (" ".join(v for _, v in V) or t).lower())); had |= set(re.findall(r"\w+", t.lower()))
            if len(re.findall(r"[^\W\d_]", t)) < 4 or t.startswith("Sample paper, all names") or any(len(w & d) >= .75 * len(w) and sum(len(a) for a in w & d if a.isdecimal()) >= .9 * sum(len(a) for a in w if a.isdecimal()) for d in done[x.page_id]):
                continue                                      # the same row is there already, with its figures proved or not
            out.append(Passage(x.page_id, p, t, head, _where(" ".join(v for _, v in V) or t, L), head=top if V else "", kind="line", labels=V))
        for t, b in L:                                        # writing beside the print that the whole-page reading left out
            w = re.findall(r"\w+", t.lower())
            if len(re.findall(r"[^\W\d_]", t)) > 3 and re.search(r"\d", t) and sum(a not in had for a in w) > .5 * len(w):
                out.append(Passage(x.page_id, p, t, head, Box(**b), kind="beside"))
    return out


ROLE = {"agreement": "contractor", "rate_contract": "transporter", "running_bill": "contractor, bill from", "last_bill": "contractor, bill from", "invoice": "supplier, seller, invoice from", "test_report": "tested by, laboratory", "freight_bill": "transporter, bill from", "lorry_receipt": "transporter"}


def _lines(x: PageReads | None) -> list[tuple[str, dict]]:
    L: dict[int, dict] = {}
    for r in x.reads if x else []:
        if r["kind"] == "line":
            L.setdefault(r["line"], r)
    return [(tidy(r["text"]), r["box"]) for r in sorted(L.values(), key=lambda r: (round(r["box"]["y0"], 2), r["box"]["x0"])) if tidy(r["text"])]


TABLE = re.compile(r"(?is)(<table.*?(?:</table>|$))"); SPAN = re.compile(r"(?i)</?su[bp][^>]*>"); BOLD = re.compile(r"(?i)(<t[dh][^>]*>)\s*(?:<b>|<strong>|\*\*)")


def _blocks(t: str) -> list[tuple[str, list[tuple[str, str]]]]:
    """The whole-page reading as pieces: one table row with the heading over each value, or one line of text."""
    out: list[tuple[str, list[tuple[str, str]]]] = []
    for q in TABLE.split(re.sub(r"<img[^>]*>[^\n<]*|!\[[^\]]*\]\([^)]*\)", "\n", t or "")):
        if q[:6].lower() == "<table":
            out += _table(q)
        else:
            out += [(tidy(l), []) for l in q.split("\n")]
    return [(re.sub(r"\s+:\s*", ": ", t), L) for t, L in out if t]


def _title(B: list[tuple[str, list[tuple[str, str]]]]) -> str:
    """What a page with a printed table is about: the last short line of words over its first table ("TEST ON CEMENT")."""
    n = next((i for i, (_, V) in enumerate(B) if V), 0); return next((t for t, _ in reversed(B[:n]) if 8 <= len(t) <= 90 and len(re.findall(r"[^\W\d_]", t)) > .7 * len(t.replace(" ", "")) and " | " not in t and ":" not in t), "")


def _table(tb: str) -> list[tuple[str, list[tuple[str, str]]]]:
    """A printed table row by row. Cells that reach over several rows or columns count for each of them, and headings that stand in two storeys are joined ("Grading requirement ZONE-I")."""
    S = [(h, r) for h, r in spread(BOLD.sub(lambda m: m[1] + "\x01", SPAN.sub("", tb)), True) if any(tidy(c) for c in r)]
    if not S:
        return []
    n = max(len(r) for _, r in S); strong = [all(c.lstrip().startswith("\x01") for c in r if tidy(c)) for _, r in S]; S = [(h, [tidy(c.replace("\x01", "")) for c in r] + [""] * (n - len(r))) for h, r in S]; k = 0
    while k < min(4, len(S) - 1) and n > 2 and (S[k][0] or strong[k] or k == 0 and len({c for c in S[0][1] if c}) > 2) and not any(re.fullmatch(r"[\d.,/%\s-]+", c) for c in S[k][1]):
        k += 1
    H = [" ".join(dict.fromkeys(r[c] for _, r in S[:k] if r[c])) for c in range(n)]; out = [(" | ".join(dict.fromkeys(h for h in H if h)), [])] if k else []
    for _, r in S[k:]:
        c = [(H[i], x) for i, x in enumerate(r) if x and x != ":" and not (i and r[i - 1] == x and H[i] == H[i - 1])]
        if len(c) == 3 and not any(h for h, _ in c) and re.fullmatch(r"\W*\w{1,2}\W*", c[0][1]):
            c = c[1:]                                         # the number of the line
        if len(c) == 2 and not any(h for h, _ in c):          # a form: what it is on the left, the value on the right
            c = [(c[0][1].rstrip(" :"), c[1][1])]
        out.append(("; ".join(f"{h}: {x}" if h else x for h, x in c), [(h, x) for h, x in c if h]))
    return out


def _where(t: str, L: list[tuple[str, dict]]) -> Box | None:
    """Where these words stand: the printed lines that share them."""
    W = set(re.findall(r"\w+", t.lower())); S = []
    for i, (l, b) in enumerate(L):
        w = re.findall(r"\w+", l.lower()); n = sum(len(a) for a in w if a in W)
        if w and n >= .6 * sum(len(a) for a in w) and (n > 3 or n >= .5 * len(t)):
            S.append((n, i))
    if not S:
        return None
    top = max(S)[1]; return _all([Box(**L[i][1]) for n, i in S if abs(L[i][1]["y0"] - L[top][1]["y0"]) < .05])


def sure(f: Figure) -> bool:
    return f.state == State.ACCEPT
