"""Words of questions and papers in one form: English, Hindi, Marathi, Hindi or Marathi typed in English letters, and the trade's own words in eleven more languages (tongues.py). No model.

A paper in English must answer "सीमेंट का भाव क्या है" as well as "cement ka rate kya hai". The words of this trade are few, so they are listed.
"""
from __future__ import annotations
import re
from .. import tongues
from ..glossary import DIGITS, ONE, SAME, SUFFIX

STOP = set("""a an and any are as at be been by did do does for from had has have how i in is it its me much many of on or our say says show tell that the their there this to under was were what where which who whose why will with written give find please list all was
का की के को से में मे है हैं था थी क्या कौन कौनसा कौनसे किस किसका किसने कहाँ कहां पर और या यह वह इस उस ने हुआ गया लिखा बताओ बताइए चा ची चे च्या ला ने मध्ये आहे आहेत होता होती काय कोण कोणता कोणते कोणत्या कोणाचा कुठे आणि किंवा हा ही हे या त्या वर साठी झाला झाली दिला सांगा
ka ki ke ko se mein me hai hain tha thi kya kaun kaunsa kis kahan aur ya cha chi che la madhe aahe ahe kay kon konta konte kuthe ani sathi""".split()) | tongues.STOP | {"how much", "how many", "who", "which", "more than", "less than", "highest", "lowest", "average"}      # the last ones: what a question word of another language is turned into


DATE = re.compile(r"\b(\d{1,2})\s?[-/.]\s?(\d{1,2})\s?[-/.]\s?(20\d\d|\d\d)\b"); MONTH = {m: i + 1 for i, m in enumerate("jan feb mar apr may jun jul aug sep oct nov dec".split())}; SPOKEN = re.compile(r"\b(\d{1,2})(?:st|nd|rd|th)?\s+(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.?,?\s*(20\d\d|\d\d)?\b", re.I)


def days(t: str) -> str:
    """14-11-2026, 14/11/26 and 14 Nov 2026 -> one word."""
    t = SPOKEN.sub(lambda m: f"{m[1]}-{MONTH[m[2].lower()]}-{m[3] or '26'}", t); return DATE.sub(lambda m: f" day{int(m[1]):02d}{int(m[2]):02d}{m[3][-2:]} " if int(m[1]) < 32 and int(m[2]) < 13 else m[0], t)


def tokens(t: str) -> list[str]:
    """Plain words and figures. "1,23,456.00" is one figure; "VDP/26-27/0417" stays whole and also gives its parts."""
    t = tongues.clean(t or "").lower(); t = days(t); out = []
    for w in re.findall(r"\d[\d,]*(?:\.\d+)?(?![\w/])|[^\W_]+(?:[/\-.][^\W_]+)+|[^\W_]+(?:[\u0900-\u0d7f\u064b-\u0655\u0670]+[^\W_]*)*", re.sub(r"(?<=[\u0900-\u097f])\s*्\s*", "्", t)):
        if re.fullmatch(r"\d[\d,]*(\.\d+)?", w):
            out.append(figure(w)); continue
        if re.search(r"[/\-.]", w):
            out.append(re.sub(r"[^\w]", "", w)); out += [figure(p) if p.isdecimal() else ONE.get(p, p) for p in re.split(r"[/\-.]", w) if p]; continue
        w = ONE.get(w) or tongues.english(w) or ONE.get(SUFFIX.sub("", w)) or (ONE.get(w[:-1]) if w.endswith("s") else None) or (w[:-1] if len(w) > 3 and w.endswith("s") and w.isascii() else w); out.append(w)
    return out


def figure(w: str) -> str:
    w = w.replace(",", ""); return (w.rstrip("0").rstrip(".") if "." in w else w)


def content(t: str) -> list[str]:
    return [w for w in tokens(t) if w not in STOP]


def ids(t: str) -> list[str]:
    """Numbers and codes a person would only write to mean exactly this one: 6891, VDP/26-27/0417, 1,46,080."""
    return list(dict.fromkeys(re.sub(r"[^\w]", "", x).lower() if re.search(r"[A-Za-z/]", x) else figure(x) for x in re.findall(r"[A-Za-z]{1,6}[/\-]?[\w/\-]*\d[\w/\-]*|\d[\d,]*(?:\.\d+)?(?:[/\-][\w/\-]+)?", days((t or "").translate(DIGITS))) if len(re.findall(r"\d", x)) >= 3))


def codes(t: str) -> list[str]:
    """Grades and classes: M30, Fe500, K9. If the file has no such word, it has no answer."""
    return [w for w in tokens(t) if re.fullmatch(r"[a-z]{1,2}\d{1,3}", w)]


def names(t: str) -> list[str]:
    """Names of people and places in an English question: a capital inside the sentence."""
    return [ONE.get(x.lower(), x.lower()) for x in re.findall(r"(?<=[a-z,] )[A-Z][a-z]{2,}\b", t or "") if x.lower() not in ONE and x.lower() not in STOP and not re.fullmatch(r"(?i)(january|february|march|april|may|june|july|august|september|october|november|december|jan|feb|mar|apr|jun|jul|aug|sep|oct|nov|dec)", x)]
