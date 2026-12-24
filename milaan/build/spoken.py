"""Money written out in words: "Rupees One Hundred Eighty Two and Thirty Two Paisas Only" -> 182.32.
On an agreement the rate stands twice, once in figures and once in words. They are two separate pieces of writing, so when both say the same, the rate is proved by the paper itself."""
from __future__ import annotations
import re
from decimal import Decimal
from difflib import get_close_matches

ONES = {w: i for i, w in enumerate("zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split())}
TENS = {w: 10 * i for i, w in enumerate("twenty thirty forty fifty sixty seventy eighty ninety".split(), 2)} | {"fourty": 40, "ninty": 90}
BIG = {"hundred": 100, "thousand": 1000, "lakh": 100000, "lakhs": 100000, "lac": 100000, "crore": 10 ** 7, "crores": 10 ** 7}
ALL = [*ONES, *TENS, *BIG]
MONEY = re.compile(r"\b(rupees?|paisas?|paise)\b", re.I)


def _count(t: str) -> int | None:
    total = part = 0; any_ = False
    for w in re.findall(r"[a-z]+", t.lower()):
        if w in ("and", "only", "rupees", "rupee", "rs", "of"):
            continue
        if w not in ALL:
            m = get_close_matches(w, ALL, 1, .84)
            if not m:
                return None                                   # a word we do not know: better no figure than a wrong one
            w = m[0]
        any_ = True
        if w in ONES or w in TENS:
            part += ONES.get(w, TENS.get(w, 0))
        elif w == "hundred":
            part = max(1, part) * 100
        else:
            total += max(1, part) * BIG[w]; part = 0
    return total + part if any_ else None


def in_words(t: str | None) -> Decimal | None:
    t = re.sub(r"(?<=[a-z])(?=[A-Z][a-z])", " ", re.sub(r"<[^>]*>|\s+", " ", t or "")).strip()
    if re.search(r"\d", t):
        return None
    if not MONEY.search(t):                                   # "Five Thousand Seven Hundred Eighty": the heading has the word rupees already
        return Decimal(n) if len(t.split()) > 1 and (n := _count(t)) is not None else None
    m = re.fullmatch(r"(?:rupees?\s+)?(.+?)\s+(?:and\s+)?(?:paisas?|paise|paisa)\s+(?!only)([a-z]+(?:\s+[a-z]+)?)(?:\s+only)?\W*", t, re.I)
    if m and (b := _count(m[2])) is not None and b < 100:     # "Six Paise Sixty Eight" is how some offices write 6.68
        a = _count(m[1]); return Decimal(a) + Decimal(b) / 100 if a is not None else None
    m = re.search(r"^(.*?)\b(?:and\s+)?((?:[a-z]+\s+){1,3})(?:paisas?|paise)\b", t, re.I)
    if m:                                                     # the paise are the last one or two number words before "paisas"
        W = m[2].split(); cut = next((i for i, w in enumerate(W) if w.lower() in ("and", "rupees", "rupee")), -1); tail = W[cut + 1:]; tail = tail[-2:] if len(tail) > 1 and tail[-2].lower() in TENS else tail[-1:]; a, b = _count(t[:m.start(2)] + " ".join(W[: len(W) - len(tail)])), _count(" ".join(tail)); return Decimal(a) + Decimal(b) / 100 if a is not None and b is not None and b < 100 else None
    n = _count(t); return Decimal(n) if n is not None else None
