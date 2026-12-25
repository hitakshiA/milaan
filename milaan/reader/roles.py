"""What a printed heading means. English, Marathi and Hindi; the words are the ones found on real site and transport papers."""
from __future__ import annotations
import re, unicodedata
from difflib import SequenceMatcher
from functools import lru_cache

NUMBERS = {"number", "length", "breadth_1", "breadth_2", "breadth", "depth", "quantity", "qty_upto_date", "qty_last_bill", "qty_this_bill", "qty_agreement", "rate", "amount", "weight", "pipe_no", "load", "upto_amount", "previous_amount", "agreed_rate", "agreed_amount", "previous_rate", "upto_rate", "strength", "yield_strength", "tensile_strength", "elongation", "average", "total", "slump"}

ALONE = r"(?!\.?\s?[a-ln-z]\b)"                            # "L", "D (m)" and "B mtr" are sizes; "T.F", "L.S" and "D.I" are short for something else

HEADINGS: list[tuple[str, str]] = [                           # first match wins, so the narrow ones come first
    (r"reference.{0,12}(last|first|prev|measure)", "reference"),
    (r"(amount|amt|value|रक्कम|राशि).*(up ?to ?date|आजपर्यंत|अब तक)", "upto_amount"), (r"(amount|amt|value|रक्कम|राशि).*(last bill|previous|मागील|पिछल)", "previous_amount"),
    (r"amount|\bamt|\bvalue\b|^freight|रक्कम|राशि", "amount"),
    (r"up ?to ?date|cumulative|आजपर्यंत|अब तक", "qty_upto_date"),
    (r"(last|previous|prev\.?) bill|previous|मागील|पिछल", "qty_last_bill"),
    (r"this bill|since last|या देयक|इस बिल", "qty_this_bill"),
    (r"pipe (no|number|sr)|पाईप क्र|पाइप सं", "pipe_no"),
    (r"(invoice|challan|bill|receipt).{0,6}\bdate|date of (invoice|supply)", "date"), (r"invoice|challan|बीजक", "invoice_no"),
    (r"\bl\.? ?r\.?\b|lorry receipt|g\.? ?r\.? no|consignment|पावती|बिल्टी", "lr_no"),
    (r"vehicle|lorry no|truck|वाहन|गाडी", "vehicle_no"),
    (r"(date|day) of test|test(ed|ing)? (on|date)|tested|चाचणी दिनांक|परीक्षण", "test_date"),
    (r"cast|date|दिनांक|तारीख|तिथि", "date"),
    (r"yield", "yield_strength"), (r"tensile|ultimate", "tensile_strength"), (r"strength|n/mm|mpa|ताकद|सामर्थ्य", "strength"),
    (r"load|kn\b|भार", "load"),
    (r"slump", "slump"),
    (r"\brate|price|per tonne|दर\b|भाव", "rate"),
    (r"weight|tonn?e|\bm\.? ?t\.?\b|वजन", "weight"),
    (rf"^(l|length|लां|लांबी|लंबाई|लं)\b{ALONE}|length|लांबी|लंबाई", "length"),
    (rf"^(b|w|br)\b{ALONE}|breadth|width|रुंदी|चौड़ाई|^रुं|^चौ\b", "breadth"),
    (rf"^(d|h|t)\b{ALONE}|depth|height|thick|खोली|उंची|गहराई|ऊंचाई|ऊँचाई", "depth"),
    (r"content|quantity|\bqty|परिमाण|मात्रा", "quantity"),
    (r"^unit|\bunit\b|एकक|इकाई", "unit"),
    (r"^number|^no'?s?\b\.?$|^nos?\b\.? ?(of)?|number of|packages|pieces|नग|संख्या", "number"),
    (r"^(item|sr|s|sl|serial|अ|क्र|अनु|बाब|मद)\b|item no|^s\.? ?no|^sr\.? ?no|^#", "item_no"),
    (r"m\.? ?b\.? ?(page|no)|^page", "book_page"), (r"average|mean", "average"), (r"elongation", "elongation"),
    (r"^place|particular|description|details|location|name of|material|goods|route|identification|mark|तपशील|विवरण|वर्णन|माल", "description"),
    (r"^from\b|पासून|कहां से", "from"), (r"^to\b|destination|पर्यंत|कहां तक", "to"),
    (r"remark|शेरा|टिप्पणी|initial|sign", "remark"),
]
FIELDS: list[tuple[str, str]] = [                             # labels beside a single value, outside the tables
    (r"agreement|contract no|work order|करार ?(नामा)? ?क्र|करारनामा|अनुबंध", "agreement_no"),
    (r"invoice no|invoice number", "invoice_no"),
    (r"(r\.?a\.?|running)? ?bill no|देयक क्र|बिल (क्र|सं)", "bill_no"),
    (r"report no|test report no|certificate no", "report_no"),
    (r"(^|\b)(l\.? ?r\.?|g\.? ?r\.?|consignment|lorry receipt) ?(no|number)", "lr_no"),
    (r"vehicle|lorry no|truck no|वाहन", "vehicle_no"),
    (r"(m\.? ?b\.?|measurement book|book) ?no|पुस्तक क्र|पुस्तिका (क्र|सं)|मोजमाप पुस्तक क्र|माप पुस्तिका", "book_no"),
    (r"page no|^page\b|पान क्र|पृष्ठ", "page_no"),
    (r"date|दिनांक|तारीख|तिथि", "date"),
    (r"^from\b|loaded at|पासून|कहां से", "from"), (r"^to\b|deliver|पर्यंत|कहां तक", "to"),
    (r"^consignor|^sender", "consignor"), (r"^consignee|^receiver", "consignee"),
    (r"goods|contents|material|said to contain|माल", "goods"),
    (r"packages|^nos?\b|number of|pieces|नग", "number"),
    (r"weight|वजन", "weight"),
]
TOTAL = re.compile(r"\b(grand |sub ?|page )?total\b|\btot\b|एकूण|कुल|योग", re.I)
BROUGHT = re.compile(r"\bb\.? ?/? ?f\b|brought|b/f|मागील पाना?|मागून|पिछले पृष्ठ|पिछला योग", re.I)
CARRIED = re.compile(r"\bc\.? ?/? ?f\b|carried|c/f|c/o\b|पुढील पाना?|पुढे नेले|आगे ले", re.I)


@lru_cache(100_000)
def plain(t: str) -> str:
    """Tags, stars and line ends dropped, spaces single, lower case."""
    t = unicodedata.normalize("NFC", re.sub(r"<[^>]*>|[*#`$\\]", " ", t or "")); return re.sub(r"\s+", " ", t).strip(" .:|-_").lower()


def role_of(heading: str) -> str | None:
    h = plain(heading); return next((r for p, r in HEADINGS if re.search(p, h)), None) if h else None


NEAR = {"date": "date दिनांक तारीख", "description": "description particulars तपशील विवरण कामाचा", "number": "number नग संख्या", "length": "length लांबी लंबाई", "breadth": "breadth width रुंदी चौड़ाई", "depth": "depth height खोली उंची गहराई ऊंचाई", "quantity": "quantity contents परिमाण मात्रा", "rate": "rate दर भाव", "amount": "amount रक्कम राशि", "unit": "unit एकक इकाई", "remark": "remarks शेरा टिप्पणी"}


def roles_of(headings: list[str]) -> list[str | None]:
    """The meaning of every heading of one table. A heading read with a wrong letter ("संदी" for "रुंदी") goes to the word most like it, when no other column has that meaning already."""
    out = [role_of(h) for h in headings]; ask = []
    for i, h in enumerate(headings):
        w = plain(h)
        if out[i] is None and 2 < len(w) < 24 and not re.search(r"\d", w):
            S = sorted(((max(SequenceMatcher(None, part, x).ratio() for part in w.split() for x in words.split()), r) for r, words in NEAR.items() if r not in out), reverse=True)
            if S and S[0][0] >= .62 and (len(S) < 2 or S[0][0] - S[1][0] > .08):
                ask.append((S[0][0], i, S[0][1]))
    for _, i, r in sorted(ask, reverse=True):
        if r not in out:
            out[i] = r
    return out


def field_of_label(label: str) -> str | None:
    h = plain(label); return next((r for p, r in FIELDS if re.search(p, h)), None) if h else None


def row_kind(words: str) -> str | None:
    """Total, brought forward or carried forward, from the words of a row."""
    w = plain(words); return "brought_forward" if BROUGHT.search(w) else "carried_forward" if CARRIED.search(w) else "total" if TOTAL.search(w) else None
