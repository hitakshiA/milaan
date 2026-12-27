"""Packs the saved readings of the city bills so that they may stand in the repository: the figures as they are, and no word that could name a person, a firm or a street.
usage: mask.py TO.tar.xz RUN [names=FILE] [words=FILE ...]      RUN/<job>/page.NNN.json from read.py. SALT must be set: what a word is replaced by can then not be worked out from the word
A word is kept only when it has three letters or fewer, stands in an English word list (words=, small letters, so that no name comes from there), in the code of Milaan (its trade words in all languages) or in MORE below,
or is one letter away from a long trade word (a misreading of it). Every other word becomes other letters of the same script, number and case, the same ones each time, so that two papers that say the same still say the same.
Telephone numbers, tax numbers, account numbers and mail addresses are replaced in the same way, whatever stands around them. names= holds words that are replaced although a list has them."""
import hashlib, hmac, io, json, os, re, sys, tarfile, unicodedata
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]; WORD = re.compile(r"[^\W\d_]+(?:[\u0900-\u0dff\u200c\u200d][^\W\d_]*)*"); MARK = re.compile(r"</?[a-zA-Z][^<>]*>|<\|[^|<>]*\|>|&[a-z]+;"); ESCAPED = re.compile(MARK.pattern + r"|\\(?:u[0-9a-fA-F]{4}|.)")      # the second for answers in JSON: the n of a line end written \n belongs to no word
LONG = re.compile(r"\b[A-Za-z]{5}\d{4}[A-Za-z]\b|\b\d{2}[A-Za-z]{5}\d{4}[A-Za-z][A-Za-z\d]{3}\b|(?<![\d.,])\d{9,}(?![\d.,]*\d)|(?<!\d)[6-9]\d{4}[ -]?\d{5}(?![\d.])|[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
MORE = set("""sqcm sqmm sqmt sqrm sqmtr sqtr sqqm sqsqm sqnos rmtr rmmt rmmtr rmtt rmrtr rmettr rmetertr metertr metretr nosm nosmt noos kgms kggs kgtr qnty qtty qtyty qnt quant morth ksrb ksrrb kssrb kpwd npwd bbmp hpsv cpvc upvc luminaires luminaire lumens lumin borewell borewells boreholes equipments machineries
electricals machiners excav vitrified opc unadjusted unconsolidated uncoursed unserviceable unreinforced premixed premixing polyvinyl polycarbonate polyurethane superplasticiser plasticisers reflectorising gunmetal multistrand chajjas chamfered chamfering elastomeric conductual resistivity annexure ammonium igniter igniters impeller diffuser
haulage hammerd hundredundred undred hund thous fiftytwo fiftythree fiftynine thirtynine thirtyfour thirtyseven thirtyeight ninetyfive ninetynine ninetysix ninetyeight sixtynine sixtyseven twentyfive twentyseven twentyfour twentyeight twentysix eightythree eightynine seventysix fortythree fourtythree paise paisaise paiseaise penceaise
emptytr emptyth emptynd emptyth emptyises measurementeasurement measurementasurement measurementment asurement surement urement ensions ensionsions nsions sions ions mensions imensions dimensionsions specificationsifications colspanlength colspandepth colspanreadth colspanqty colspandimension tablex tableing tablety tablepees tablereadth
approx supdt engr assistantexecutive subdivisional divisional totalqty totaltd dated datedated datetd estimateimate powdercoating worksite incharge asphaltting labourour moorum murum quoin drillers chequ accts satisfactoryactorily departmentally""".split())
A = dict(x.split("=", 1) for x in sys.argv[3:] if "=" in x); SALT = os.environ.get("SALT", "").encode()


def lists() -> tuple[set, set, set]:
    trade = set(MORE)
    for f in [*(ROOT / "milaan").rglob("*.py"), *(ROOT / "milaan").rglob("*.json"), *(ROOT / "packs").rglob("*")]:
        if f.is_file() and f.suffix in (".py", ".json", ".yaml", ".md"): trade |= {w.lower() for w in WORD.findall(f.read_text())}
    trade = {w for w in trade if len(w) > 1 or not w.isascii()}; english = set()
    for p in (x.split("=", 1)[1] for x in sys.argv[3:] if x.startswith("words=")): english |= {w for w in Path(p).read_text().split() if w.islower() and w.isalpha()}
    gone = {w.lower() for w in WORD.findall(Path(A["names"]).read_text()) if len(w) > 2} if "names" in A else set(); return trade - gone, english - gone, gone


TRADE, ENGLISH, GONE = lists() if __name__ == "__main__" or os.environ.get("SALT") else (set(), set(), set()); LONGER = sorted(w for w in TRADE | {w for w in ENGLISH if len(w) > 8} if len(w) > 6 and w.isascii())
BY = {}
for w in LONGER:
    for i in range(len(w)): BY.setdefault((len(w), i, w[:i] + w[i + 1:]), w)


def near(w: str) -> bool:
    """One letter wrong, missing or too many, in a word of seven letters or more."""
    n = len(w); return n > 6 and (any((n, i, w[:i] + w[i + 1:]) in BY for i in range(n)) or any((n + 1, i, w) in BY for i in range(n + 1)) or any(w[:i] + w[i + 1:] in TRADE for i in range(n) if n > 7))


def other(w: str) -> str:
    """Letters for letters, figures for figures. Nothing in the result tells what stood there."""
    d = hmac.new(SALT, w.lower().encode(), hashlib.sha256).digest(); d = d * (len(w) // 32 + 1); out = []
    for c, x in zip(w, d):
        if c.isdigit(): out.append(chr(ord(c) - unicodedata.digit(c) + x % 10))
        elif c.isascii() and c.isalpha(): out.append((chr(97 + x % 26)).upper() if c.isupper() else chr(97 + x % 26))
        elif unicodedata.category(c)[0] == "L" and 0x900 <= ord(c) < 0xe00: out.append(chr((ord(c) & ~0x7f) + 0x15 + x % 20))
        else: out.append(c)
    return "".join(out)


@lru_cache(None)
def word(w: str) -> str:
    l = w.lower()
    if l in GONE: return other(w)
    return w if len(l) < 4 and l.isascii() or l in TRADE or l in ENGLISH or near(l) else other(w)


def text(t: str) -> str:
    out, at = [], 0
    for m in (ESCAPED if t.lstrip().startswith(("{", "[", "```")) else MARK).finditer(t): out += [plain(t[at:m.start()]), tag(m[0])]; at = m.end()
    return "".join(out + [plain(t[at:])])


def tag(t: str) -> str:
    """A tag may carry a text: where a page has a stamp, a signature or a picture, Patram describes it in alt="...". The words of such a text are treated like all others."""
    return re.sub(r"(?s)(?<=\b(?:alt|src)=).*|(?<=\btitle=).*", lambda a: re.sub(r"\\(?:u[0-9a-fA-F]{4}|.)|" + WORD.pattern, lambda m: m[0] if m[0][0] == "\\" else word(m[0]), LONG.sub(lambda m: other(m[0]), a[0])), t)


plain = lambda t: WORD.sub(lambda m: word(m[0]), LONG.sub(lambda m: other(m[0]), t))


def walk(x, key: str = ""):
    if isinstance(x, dict): return {k: walk(v, k) for k, v in x.items()}
    if isinstance(x, list): return [walk(v, key) for v in x]
    if key in ("image_url", "original_url") and isinstance(x, str): return Path(x).name
    return x if not isinstance(x, str) or key in ("by", "kind", "view", "id", "page_id", "paper_id", "file", "file_name", "quality", "field", "name", "unit") else text(x)


def page(f: Path) -> tuple[str, bytes]: return f"{f.parent.name}/{f.name}", json.dumps(walk(json.loads(f.read_text())), ensure_ascii=False, separators=(",", ":")).encode()


if __name__ == "__main__":
    if not SALT: raise SystemExit("Set SALT to something nobody can guess, and do not keep it.")
    F = sorted(Path(sys.argv[2]).expanduser().glob("*/page.*.json"))
    with ProcessPoolExecutor() as ex, tarfile.open(sys.argv[1], "w:xz", preset=6) as t:
        for name, data in ex.map(page, F, chunksize=8): i = tarfile.TarInfo(name); i.size = len(data); t.addfile(i, io.BytesIO(data))
    print(len(F), "pages,", round(Path(sys.argv[1]).stat().st_size / 1e6, 1), "MB")
