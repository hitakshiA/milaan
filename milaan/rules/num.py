"""Exact numbers. No floats anywhere: a figure is a Decimal or a Fraction, and rounding is done on whole numbers."""
from __future__ import annotations
import re
from datetime import date
from decimal import Decimal
from fractions import Fraction

Num = Decimal | Fraction | int
_UNIT_WORDS = r"(?:cu\.?\s?m|cum|sq\.?\s?m|sqm|m3|m2|m³|m²|rmt|rm|mtr|metres?|meters?|m|kgs?|mt|tonnes?|tons?|t|nos?|each|bags?|pipes?|%|percent|mpa|n/mm2)"


def half_up(x: Num, places: int = 2) -> Decimal:
    f = Fraction(x) * 10 ** places
    n = (abs(f) * 2 + 1).__floor__() // 2
    return Decimal(n if f >= 0 else -n).scaleb(-places)


def cut_off(x: Num, places: int = 2) -> Decimal:
    f = Fraction(x) * 10 ** places
    n = abs(f).__floor__()
    return Decimal(n if f >= 0 else -n).scaleb(-places)


def places(x: Decimal) -> int:
    return max(0, -x.as_tuple().exponent)


def rounds_to(exact: Num, written: Decimal, least: int = 0) -> bool:
    """Is the written figure the exact one, rounded half up or cut off, at the decimals it is written with?"""
    p = max(places(written), least)
    return written in (half_up(exact, p), cut_off(exact, p))


def parse(text: str | None) -> Fraction | None:
    """What a written figure is worth: "1,20,500.00", "1x4", "(0.55+0.65)/2". None when it isn't plainly a number."""
    if text is None:
        return None
    t = text.strip().lower().replace("×", "x").replace("*", "x").replace("−", "-").replace("–", "-")
    if t in ("nil", "zero"):
        return Fraction(0)
    t = re.sub(r"^(?:rs\.?|inr|₹)\s*", "", t)
    t = re.sub(r"\s*/-$", "", t)
    t = re.sub(rf"(?<=[\d.)])\s*{_UNIT_WORDS}\.?$", "", t)
    t = re.sub(r"(?<=\d),(?=\d)", "", t)
    if not re.fullmatch(r"[\d.+\-x/() ]+", t) or not re.search(r"\d", t):
        return None
    tokens = re.findall(r"\d+\.?\d*|\.\d+|[+\-x/()]", t)
    if re.search(r"\d\s+[\d.]", t):
        return None
    pos = 0

    def peek() -> str | None:
        return tokens[pos] if pos < len(tokens) else None

    def take() -> str:
        nonlocal pos
        pos += 1
        return tokens[pos - 1]

    def atom() -> Fraction:
        if peek() is None:
            raise ValueError
        k = take()
        if k == "(":
            v = total()
            if peek() != ")":
                raise ValueError
            take()
            return v
        if k == "-":
            return -atom()
        return Fraction(k)

    def term() -> Fraction:
        v = atom()
        while peek() in ("x", "/"):
            v = v * atom() if take() == "x" else v / atom()
        return v

    def total() -> Fraction:
        v = term()
        while peek() in ("+", "-"):
            v = v + term() if take() == "+" else v - term()
        return v

    try:
        v = total()
    except (ValueError, ZeroDivisionError):
        return None
    return v if pos == len(tokens) else None


def dec(x: Num) -> Decimal:
    """A Fraction as a Decimal, exact when it ends, else to 6 places."""
    if isinstance(x, Decimal):
        return x
    f = Fraction(x)
    d = f.denominator
    while d % 2 == 0:
        d //= 2
    while d % 5 == 0:
        d //= 5
    if d == 1:
        p = 0
        while (f * 10 ** p).denominator != 1:
            p += 1
        return Decimal((f * 10 ** p).numerator).scaleb(-p)
    return half_up(f, 6)


def show(x: Num | None) -> str:
    if x is None:
        return "?"
    d = dec(x)
    s = f"{d:f}"
    return s


def rupees(x: Num | None) -> str:
    """Rs 1,23,456.78"""
    if x is None:
        return "Rs ?"
    d = half_up(x, 2)
    whole, part = f"{abs(d):.2f}".split(".")
    head, tail = whole[:-3], whole[-3:]
    head = re.sub(r"(?<=\d)(?=(\d\d)+$)", ",", head)
    return ("-" if d < 0 else "") + "Rs " + (head + "," if head else "") + tail + ("" if part == "00" else "." + part)


_MONTHS = {m: i + 1 for i, m in enumerate("jan feb mar apr may jun jul aug sep oct nov dec".split())}


def parse_date(text: str | None) -> date | None:
    """Indian order: day, month, year."""
    t = (text or "").strip().lower()
    try:
        if m := re.fullmatch(r"(\d{4})-(\d{1,2})-(\d{1,2})(?:t.*)?", t):
            return date(int(m[1]), int(m[2]), int(m[3]))
        if m := re.fullmatch(r"(\d{1,2})\s*[./\-]\s*(\d{1,2})\s*[./\-]\s*(\d{4}|\d{2})", t):
            y = int(m[3])
            return date(y + 2000 if y < 100 else y, int(m[2]), int(m[1]))
        if m := re.fullmatch(r"(\d{1,2})(?:st|nd|rd|th)?[\s\-.]*([a-z]{3})[a-z]*[\s\-.,]*(\d{4}|\d{2})", t):
            y = int(m[3])
            return date(y + 2000 if y < 100 else y, _MONTHS[m[2]], int(m[1]))
    except (ValueError, KeyError):
        pass
    return None


def show_date(d: date) -> str:
    return f"{d.day} {d:%b %Y}"
