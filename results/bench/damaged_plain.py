"""Patram's one reading of the whole page, on the damaged pages: how many figures of the key are in it, and how many numbers it gives that the page does not hold.
The clean pages are in the list as well: some figures of the key stand in running text and not in a cell, and some numbers of the page are not in the key, so the clean row is what the others are compared with.
usage: damaged_plain.py OUT/clean OUT/damaged to.json      no model is needed: the whole-page reading is among the saved readings of damaged.py"""
import collections, json, re, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tests"))
from score_demo import load, projects
from milaan.solve.figures import clean, value


def numbers(text: str) -> collections.Counter:
    """Every cell of the tables, and every number at the end of a line outside them, that is nothing but a number."""
    cells = re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>", text, re.S) + re.findall(r"[\d.,]+$", re.sub(r"<table.*?</table>", "", text, flags=re.S), re.M); V = [value(clean(c.strip())) for c in cells if re.fullmatch(r"\s*[-\d.,/ ]+\s*", c)]
    return collections.Counter(str(v.normalize() if hasattr(v, "normalize") else v) for v in V if v is not None)


def key() -> dict[str, list[tuple[str, str]]]:
    K = collections.defaultdict(list)
    for q in projects():
        for p in q["papers"]:
            for r in p["rows"]:
                if not r["description"].startswith("Struck out"): K[r["page_id"]] += [(n, f["text"]) for n, f in r["figures"].items()]
    return K


def score(folder: Path, K: dict) -> dict:
    n = found = extra = given = 0
    for i, (_, reads) in load(folder).items():
        T = next((r["text"] for r in reads.reads if r["kind"] == "page" and r.get("text")), ""); have = numbers(T)
        want = collections.Counter(str(v.normalize() if hasattr(v, "normalize") else v) for _, t in K.get(i, []) if (v := value(clean(t))) is not None)
        if not want: continue
        n += sum(want.values()); found += sum((have & want).values()); extra += sum((have - want).values()); given += sum(have.values())
    return {"figures": n, "found": found, "given": given, "not_in_key": extra}


if __name__ == "__main__":
    clean_, bad, to = map(Path, sys.argv[1:4]); K = key(); book = {i for f in sorted(bad.iterdir())[:1] for i in load(f)}; K = {i: K[i] for i in book}; R = {"clean": score(clean_, K)} | {f.name: score(f, K) for f in sorted(bad.iterdir()) if any(f.glob("*.json"))}
    to.write_text(json.dumps(R, indent=1)); [print(k, v) for k, v in R.items()]
