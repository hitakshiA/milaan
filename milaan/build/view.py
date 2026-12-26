"""One page as the later steps see it."""
from __future__ import annotations
import hashlib, pickle, re, threading
from collections import Counter, OrderedDict
from dataclasses import dataclass, field
from ..reader.measured import SIZES, filled, measured, size
from ..reader.printed import all_lists, serial, sheet
from ..reader.roles import FIELDS, NUMBERS, plain
from ..reader.sheet import TableSheet, sheets
from ..solve.figures import DEVANAGARI, clean
from ..types import Box, Page

NOTHING = re.compile(r"^\W*(empty|unreadable)?\W*$", re.I)
PICTURE = re.compile(r"<img[^>]*>|!\[[^\]]*\]\([^)]*\)")


def tidy(t: str | None) -> str:
    """A read-out as people would write it: no tags, no picture descriptions, single spaces."""
    if t and "<img" in t and len(t) < 900 and "<t" not in t:      # nothing was written there, so Patram described what it saw
        return ""
    t = re.sub(r"<[^>]*>", " ", PICTURE.sub(" ", t or "")); t = re.sub(r"\*\*|^#+\s*|\\\(|\\\)|\$", " ", t); t = re.sub(r"\s+", " ", t).strip(" |"); return "" if NOTHING.match(t) else t


@dataclass
class Spot:
    """Something written at one place, with every look at it."""
    looks: list[dict]                                         # {"view", "text", "candidates"}
    box: Box | None = None

    @property
    def text(self) -> str:
        """The reading most looks agree on; between equals the closest look wins."""
        T = [tidy(l["text"]) for l in self.looks]; T = [t for t in T if t]
        if not T:
            return ""
        C = Counter(norm(t) for t in T); m = max(C.values()); return next(t for t in T if C[norm(t)] == m)

    @property
    def agree(self) -> float:
        """Share of looks that give the chosen reading. For ranking work, not a proof."""
        T = [norm(tidy(l["text"])) for l in self.looks if tidy(l["text"])]; return max(Counter(T).values()) / len(T) if T else 0.

    def part(self, pattern: str) -> "Spot":
        """The same looks, only the part that fits the pattern (its first group)."""
        L = []
        for l in self.looks:
            m = re.search(pattern, tidy(l["text"]).translate(DEVANAGARI), re.I)
            if m:
                L.append({"view": l["view"], "text": m[1], "candidates": []})
        return Spot(L, self.box)


def norm(t: str) -> str:
    return re.sub(r"[^\w]", "", plain(t).translate(DEVANAGARI))


@dataclass
class Line:
    spot: Spot
    x0: float
    y0: float
    x1: float
    y1: float

    @property
    def text(self) -> str:
        return self.spot.text


LABELS = [                                                    # sums and shares that stand below a table
    (r"^total taxable|taxable (value|amount)|^sub ?total|करपात्र", "taxable"), (r"\bcgst\b", "cgst"), (r"\bsgst\b", "sgst"), (r"\bigst\b", "igst"),
    (r"security deposit|retention|सुरक्षा (ठेव|जमा|राशि|रक्कम)|अनामत", "security_deposit"), (r"income tax|\btds\b|आयकर", "income_tax"), (r"labour (welfare )?cess|\bcess\b|उपकर", "labour_cess"),
    (r"net (payable|amount)|amount payable|निव्वळ|देय रक्कम|शुद्ध देय", "net_payable"), (r"^(grand |bill )?total\b|^total of|^एकूण|^कुल|^योग", "total"),
]


def cut_off(v: "View") -> bool:
    """The photo of an open book: left of this page's own first column stands the end of the page before it, with a heading "Contents" of its own. Rows are on that part too, but their words and numbers lie outside the picture."""
    for s in v.sheets:
        if s.led is not None and "description" in s.roles:
            x = s.x[s.roles.index("description")]
            if any(r["kind"] == "line" and r.get("box") and r["box"]["x1"] < x and re.fullmatch(r"\W*(?:contents?|quantity)\W*7?\W*", r["text"], re.I) for r in v.reads):
                return True
    return False


_SEEN: OrderedDict[str, bytes] = OrderedDict()                # pages already laid out: their readings don't change when a person answers
_LOCK = threading.Lock()


def view_of(page: Page, reads: list[dict]) -> "View":
    k = hashlib.sha256(pickle.dumps((page.id, page.marks, reads), 4)).hexdigest()
    with _LOCK:
        b = _SEEN.get(k)
        if b is not None:
            _SEEN.move_to_end(k)
    if b is None:
        v = View(page, reads); v.key = k; b = pickle.dumps(v, 4)
        with _LOCK:
            _SEEN[k] = b
            while len(_SEEN) > 1500:
                _SEEN.popitem(last=False)
    v = pickle.loads(b); v.page = page; return v


class View:
    key = ""
    sheaf = ""                                                # the file, or the pile of photos, this page belongs to (build/piles.py)
    nth = 1

    def __init__(self, page: Page, reads: list[dict]):
        self.page = page; self.reads = reads; self.sheets: list[TableSheet] = sheets(reads); lay = next((r for r in reads if r["kind"] == "layout"), {"marks": []}); self.marks = lay["marks"]; self.words = next((m["words"] for m in page.marks if m.get("kind") == "pdf_text"), [])
        self.lists = [] if any(s.led is not None for s in self.sheets) else all_lists(reads); self.follows = False      # the whole-page reading's own tables, for build/priced.py
        for t in self.sheets:
            if t.led is None and t.head < len(t.boxes):
                t.roles = serial([[b.best() for b in r] + [""] * (len(t.roles) - len(r)) for r in t.boxes[t.head:]], list(t.roles))
        self._measured()
        self.whole = next((r["text"] for r in reads if r["kind"] == "page"), ""); L: dict[int, list[dict]] = {}
        for r in reads:
            if r["kind"] == "line":
                L.setdefault(r["line"], []).append(r)
        self.lines = [Line(Spot([{"view": r.get("view", "words"), "text": r["text"], "candidates": r["candidates"]} for r in v], Box(**v[0]["box"])), *(v[0]["box"][k] for k in ("x0", "y0", "x1", "y1"))) for v in L.values()]
        for t in self.sheets:                                 # a form, not a list: its boxes hold labels and values
            if not self.is_list(t):
                for l in t.boxes:
                    for b in l:
                        if b.at and b.best():
                            self.lines.append(Line(Spot(b.looks, Box(**b.at)), *(b.at[k] for k in ("x0", "y0", "x1", "y1"))))
        self.lines = sorted((l for l in self.lines if l.text), key=lambda l: (round(l.y0, 3), l.x0))

    def _measured(self) -> None:
        """Tables of measurements that are not on the printed form. The reading of the whole page often has one complete where our own cutting mixed its columns up or found no lines: the one that says more is taken."""
        M = [l for l in self.lists if measured(l)]
        if not M:
            return
        said = lambda t: filled([{k: size(b.best()) for b, k in zip(r, t.roles) if k in (*SIZES, "quantity") and b.best()} for r in t.boxes[t.head:]]); have = sum(map(said, self.sheets)); mine = sum(filled([{k: size(c) for c, k in zip(r, l.roles) if k in (*SIZES, "quantity")} for r in l.rows]) for l in M)
        if mine > have:
            seen = {v for l in M for r in l.rows for c in r if (v := size(c)) is not None}; rest = [t for t in self.sheets if (F := {v for r in t.boxes[t.head:] for b in r if (v := size(b.best())) is not None}) and len(F & seen) < .5 * len(F)]; self.sheets = [*(sheet(l, self.reads) for l in M), *rest]

    def is_list(self, t: TableSheet) -> bool:
        return sum(r is not None for r in t.roles) >= 2 and len(t.rows) > t.head

    @property
    def text(self) -> str:
        """All words of the page, whichever way they were read."""
        return tidy(PICTURE.sub(" ", self.whole)) + " \n " + " \n ".join(l.text for l in self.lines)

    def title(self) -> list[str]:
        """Lines of the top of the page, tallest first."""
        top = [l for l in self.lines if l.y0 < .3 and len(re.findall(r"[^\W\d_]", l.text)) > 3]; return [l.text for l in sorted(top, key=lambda l: -(l.y1 - l.y0))]

    def struck(self, y0: float, y1: float, x0: float, x1: float) -> bool:
        """Did the finder see this row crossed out?"""
        s = sum(max(0., min(x1, m["box"]["x1"]) - max(x0, m["box"]["x0"])) for m in self.marks if m["kind"] == "struck_out" and m["p"] > .45 and y0 <= (m["box"]["y0"] + m["box"]["y1"]) / 2 <= y1); return s > .3 * (x1 - x0)

    def signed(self, b: dict) -> bool:
        cx, cy = (b["x0"] + b["x1"]) / 2, (b["y0"] + b["y1"]) / 2; return any(m["kind"] in ("signature", "stamp") and m["p"] > .4 and m["box"]["x0"] <= cx <= m["box"]["x1"] and m["box"]["y0"] <= cy <= m["box"]["y1"] for m in self.marks)

    def labelled(self) -> dict[str, tuple[str, Spot]]:
        """Label -> (label as written, value). The value stands behind the label on the same line, or in the next piece of writing to its right."""
        out: dict[str, tuple[str, Spot]] = {}; used: set[int] = set()
        for i, l in enumerate(self.lines):
            t = l.text; flat = plain(t)
            for p, name in LABELS + FIELDS:
                m = re.search(p, flat)
                if not m or m.start() > 14 or name in out:
                    continue
                k = t.find(":") if 0 < t.find(":") < 40 else None
                raw = t[k + 1:] if k is not None else self._after(t, p); value = raw.strip(" :.-|") if raw else ""
                if name in dict((n, 1) for _, n in LABELS) and not re.search(r"\d[\d,]*\.\d\d\b|\d{3,}", value):
                    value = ""                                # "CGST 9%" is a label with a share in it
                if name.endswith("_no") and not re.search(r"\d", value):
                    value = ""                                # a heading ("agreement and rate list") is not a number
                if value and len(value) < 60:
                    spot = Spot([{"view": x["view"], "text": (tidy(x["text"]).split(":", 1)[1] if k is not None and ":" in tidy(x["text"]) else self._after(tidy(x["text"]), p) or "").strip(" :.-|"), "candidates": []} for x in l.spot.looks], l.spot.box); out[name] = (t[: len(t) - len(raw)].strip(" :.-") if raw else t, spot); break
                R = [(o.x0 - l.x1, j) for j, o in enumerate(self.lines) if j != i and j not in used and o.x0 > l.x1 - .005 and min(l.y1, o.y1) - max(l.y0, o.y0) > .45 * min(l.y1 - l.y0, o.y1 - o.y0)]
                if R:
                    d, j = min(R); o = self.lines[j]
                    if d < .45 and not self._is_label(o.text) and (re.search(r"\d", o.text) or not name.endswith("_no")):
                        used.add(j); out[name] = (t, Spot([x | {"text": tidy(x["text"]).lstrip(" :.-")} for x in o.spot.looks], o.spot.box)); break
                break
        return out

    @staticmethod
    def _after(t: str, p: str) -> str | None:
        """What stands behind the label, when label and value were written as one."""
        m = re.search(p, t.lower())
        if not m:
            return None
        r = t[m.end():]; r = re.sub(r"^\s*(no|number|nos|of [a-z]+|to site)?\b\.?\s*[:\-.]*\s*", "", r, flags=re.I); return r

    @staticmethod
    def _is_label(t: str) -> bool:
        h = plain(t); return any((m := re.search(p, h)) and m.start() < 3 and len(h) < 26 and not re.search(r"\d{2}", h) for p, _ in FIELDS)

    def from_file(self, box: Box | None) -> str:
        """Computer text the file itself carries at this place."""
        if not self.words or box is None:
            return ""
        return " ".join(w[4] for w in self.words if box.x0 - .004 <= (w[0] + w[2]) / 2 <= box.x1 + .004 and box.y0 - .004 <= (w[1] + w[3]) / 2 <= box.y1 + .004)


def unit_of(t: str) -> str | None:
    """Unit written behind a figure or in the heading of its column: "148.36 cum", "Weight (MT)"."""
    from ..links import _UNIT, norm_unit
    t = tidy(t); m = re.search(r"\(([^)]*)\)", t); w = m[1] if m else re.sub(r"^[^A-Za-z\u0900-\u097f]*", "", t) if re.search(r"\d", t) else t; u = norm_unit(w); return w.strip(" .") if u in set(_UNIT.values()) and len(w) < 14 else None


def numeric(role: str | None) -> bool:
    return role in NUMBERS


def has_figure(looks: list[dict]) -> bool:
    return any(clean(l["text"]) for l in looks)
