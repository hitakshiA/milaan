"""Keeps Patram's readings of a sample, so that it can be shown on a machine without a graphics card.
usage: python samples/save.py folder_of_reads folder_of_files [weights.json] [names=patterns.txt]      folder_of_reads comes from results/city/read.py: one page.<n>.json for every page
Real papers: samples/hide.json says which places of a page are blurred (names, addresses, phones, signatures). patterns.txt holds one regular expression a line; whatever fits is taken out of the readings.
That file names the people, so it is never part of this repository."""
import json, re, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from milaan.samples import SAMPLES, keep

GONE = "(name hidden)"


def clean(o, names: list[re.Pattern]):
    """A reading without the names of people. Where one was read, the other candidates go too: they are the same name spelled in other ways."""
    if isinstance(o, dict):
        hit = isinstance(o.get("text"), str) and any(n.search(o["text"]) for n in names); return {k: [] if hit and k == "candidates" else clean(v, names) for k, v in o.items()}
    if isinstance(o, list): return [clean(x, names) for x in o]
    if isinstance(o, str):
        for n in names: o = n.sub(GONE, o)
    return o


if __name__ == "__main__":
    names = [re.compile(l, re.I) for a in sys.argv if a.startswith("names=") for l in Path(a[6:]).expanduser().read_text().splitlines() if l]; sys.argv = [a for a in sys.argv if not a.startswith("names=")]; hide = json.loads((SAMPLES / "hide.json").read_text())
    reads, files = Path(sys.argv[1]).expanduser(), Path(sys.argv[2]).expanduser(); total = 0; READ = [json.loads(x.read_text()) for x in sorted(reads.glob("*.json")) if x.name.split(".")[-2].isdigit()]
    for f in sorted(files.iterdir()):
        P = [p for p in READ if p["file"].split("__")[-1] == f.name]
        if not P:
            print(f.name, "has no readings"); continue
        o = keep(f.read_bytes(), [{"number": p["page"]["number"], "turn": next((m["by"] for m in p["page"]["marks"] if m.get("kind") == "turned"), 0), **next(({"of": m["of"], "part": m["x"]} for m in p["page"]["marks"] if m.get("kind") == "part"), {}), "id": p["page"]["id"], "hide": hide.get(f.name, {}).get(str(p["page"]["number"])), "reads": clean(p["reads"], names)} for p in sorted(P, key=lambda p: p["page"]["number"])], f.name); total += o.stat().st_size; print(f.name, len(P), "pages", o.stat().st_size // 1024, "KB")
    if len(sys.argv) > 3: (SAMPLES / "readings" / "weights.json").write_text(Path(sys.argv[3]).expanduser().read_text())
    print("all together", total // 1024, "KB")
