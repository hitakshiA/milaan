"""Accepted figures drawn by lot from the pages that have no key. A key holds one or two pages of every bill; most figures Milaan accepts stand on the other pages, and nobody had looked at those.
usage: lot.py list KEYS TO.json n=120 SET/RUN=FOLDER [...]      n accepted figures from every run after the n=, one from each bill in turn, because a single electronic book can hold more figures than all other bills together. FOLDER/<job>/build.json comes from rebuild.py with `keep`
       lot.py draw TO.json FOLDER RUN [RUN ...]                  pictures of the places with a number and the name of the figure, never with what Milaan read: close.*.jpg the place and its row, heads.*.jpg the column up to the head of the page. The pages lie in the first RUN that has them
       lot.py judge TO.json LOT.jsonl EYE1.tsv EYE2.tsv [LAST.tsv [AGAIN.tsv]]      EYE: number, figure or "?", and yes, no or unclear for "does it stand under this heading" (unclear: the page shows no heading and its neighbours do not tell). LAST settles where they differ. AGAIN holds the places looked at once more with Milaan's reading known: number, figure, yes or "elsewhere" (the figure is right for its row but stands at another place on the page), and the reason. What was said before stays in the line as "first"
       lot.py count                                              prints what keys/lot.jsonl says about every run
The two readers are AI assistants. The share of wrong figures is counted as in table.py: another figure, or a right one under another heading. A place whose figure the readers can't read is left out of the share and counted apart. A right figure whose heading can't be told counts as right and is counted apart as well. A right figure with a ring around the wrong place is counted apart too, and there are two shares: without these places and with them."""
from __future__ import annotations
import collections, json, random, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent; sys.path[:0] = [str(HERE), str(HERE.parents[1])]
from outside import SAYS, equal, same
from readers import keyed

LOT = HERE / "keys/lot.jsonl"; SEED = 2612


def accepted(folder: Path, seen: set[tuple[str, str, int]]) -> tuple[list[dict], int, int]:
    """Every accepted figure of a run that stands on a page without a key; how many stand on pages with one; how many have no place on a page."""
    out, keyed_, nowhere = [], 0, 0
    for f in sorted(folder.glob("*/build.json")):
        b = json.loads(f.read_text()); job = f.parent.name; P = {x["page"]["id"]: (x["file"], x["page"]["number"], Path(x["page"]["image_url"]).name) for g in f.parent.glob("page.*.json") if (x := json.loads(g.read_text()))}
        for p in b["papers"]:
            for g in [*p["fields"].values(), *(g for r in p["rows"] for g in (r["figures"].values() if isinstance(r["figures"], dict) else r["figures"]))]:
                if g["state"] != "accept" or not g.get("text"): continue
                if not g.get("box") or g["box"]["page_id"] not in P: nowhere += 1; continue
                file, n, image = P[g["box"]["page_id"]]
                if (job, file, n) in seen: keyed_ += 1; continue
                out.append({"job": job, "paper": p["kind"], "file": file, "page": n, "image": image, "field": g["field"], "box": {k: g["box"][k] for k in ("x0", "y0", "x1", "y1")}, "text": g["text"], "id": g["id"], "proofs": sorted({q["kind"] for q in g["proofs"]})})
    return out, keyed_, nowhere


def in_turn(A: list[dict], n: int, seed: str) -> list[dict]:
    """n figures: the bills in an order drawn by lot, one figure of each, then a second of each, until there are n. A bill with no figure left is passed over."""
    r = random.Random(seed); B: dict[str, list[dict]] = {}
    for g in A: B.setdefault(g["job"], []).append(g)
    L = [r.sample(B[j], len(B[j])) for j in r.sample(sorted(B), len(B))]; return [x[i] for i in range(max(map(len, L), default=0)) for x in L if i < len(x)][:n]


def draw_lot(keys: Path, to: Path, runs: dict[str, tuple[int, Path]]) -> None:
    out: list[dict] = []; whole = {}
    for name, (n, folder) in runs.items():
        A, k, no = accepted(folder, {(job, file, page) for job, _, file, page, _ in keyed(keys / name.split("/")[0])}); A.sort(key=lambda g: (g["job"], g["id"])); whole[name] = {"accepted elsewhere": len(A), "accepted on pages with a key": k, "without a place": no}
        for g in in_turn(A, n, f"{SEED}/{name}"):
            e = next((e for e in out if (e["job"], e["file"], e["page"], e["field"]) == (g["job"], g["file"], g["page"], g["field"]) and same(e["box"], g["box"])), None)
            if e is None: e = {k: g[k] for k in ("job", "paper", "file", "page", "image", "field", "box")} | {"runs": {}, "proofs": {}}; out.append(e)
            e["runs"][name] = g["text"]; e["proofs"][name] = g["proofs"]
    random.Random(SEED).shuffle(out)
    for i, e in enumerate(out, 1): e["n"] = i
    to.write_text(json.dumps({"whole": whole, "places": out}, ensure_ascii=False, indent=0)); print(json.dumps(whole, indent=1)); print(len(out), "places,", dict(collections.Counter(e["field"] for e in out).most_common()))


def pictures(what: Path, folder: Path, runs: list[Path]) -> None:
    from functools import lru_cache
    from PIL import Image, ImageDraw, ImageFont
    folder.mkdir(parents=True, exist_ok=True); font = ImageFont.load_default(size=24); E = json.loads(what.read_text())["places"]; say = lambda e: f"{e['n']}   {SAYS.get(e['field'], e['field'].replace('_', ' '))}"
    page = lru_cache(24)(lambda job, image: Image.open(next(p for r in runs if (p := r / job / "pages" / image).exists())).convert("RGB"))
    def part(e: dict, x0: float, y0: float, x1: float, y1: float, w: int, h: int) -> Image.Image:
        im = page(e["job"], e["image"]); W, H = im.size; x0, y0, x1, y1 = max(0, x0), max(0, y0), min(1, x1), min(1, y1); c = im.crop((int(x0 * W), int(y0 * H), max(int(x0 * W) + 1, int(x1 * W)), max(int(y0 * H) + 1, int(y1 * H)))); k = min(w / c.width, h / c.height); c = c.resize((max(1, int(c.width * k)), max(1, int(c.height * k))), Image.LANCZOS); b = e["box"]
        ImageDraw.Draw(c).rectangle((((b["x0"] - x0) * W) * k - 4, ((b["y0"] - y0) * H) * k - 4, ((b["x1"] - x0) * W) * k + 4, ((b["y1"] - y0) * H) * k + 4), outline=(220, 30, 30), width=3); return c
    def sheets(name: str, L: list[dict], cut, w: int, h: int, across: int, down: int) -> None:
        for s in range(0, len(L), across * down):
            T = L[s:s + across * down]; sheet = Image.new("RGB", (across * (w + 14), ((len(T) - 1) // across + 1) * (h + 44)), "white"); d = ImageDraw.Draw(sheet)
            for i, e in enumerate(T): x, y = (w + 14) * (i % across) + 7, (h + 44) * (i // across) + 4; d.text((x, y), say(e), fill="black", font=font); sheet.paste(cut(e), (x, y + 34))
            sheet.save(folder / f"{name}.{T[0]['n']:03d}-{T[-1]['n']:03d}.jpg", quality=88)
    def close(e: dict) -> Image.Image: b = e["box"]; h, w = b["y1"] - b["y0"], b["x1"] - b["x0"]; return part(e, b["x0"] - max(.1, w), b["y0"] - 1.2 * h, b["x1"] + max(.1, w), b["y1"] + 1.2 * h, 700, 190)
    def head(e: dict) -> Image.Image:
        b = e["box"]; wide = b["x1"] - b["x0"] > .3; return part(e, *((0, b["y0"] - .35, 1, b["y1"] + .02) if wide else (b["x0"] - .1, 0, b["x1"] + .1, b["y1"] + .02)), 286, 860)
    from os import fork, waitpid
    kids = []
    for s in range(0, len(E), 60):          # every sixty places in a process of their own
        if not (k := fork()): sheets("close", E[s:s + 60], close, 700, 190, 2, 6); sheets("heads", E[s:s + 60], head, 286, 860, 5, 1); import os; os._exit(0)
        kids.append(k)
    if any(waitpid(k, 0)[1] for k in kids): raise SystemExit("some sheets could not be drawn")
    print(len(E), "places drawn")


def judge(what: Path, to: Path, eyes: list[Path]) -> None:
    typed = lambda p: {int(a[0]): (a[1].strip(), {"y": True, "n": False, "e": "elsewhere"}.get(a[2].strip().lower()[:1])) for l in p.read_text().splitlines() if l[:1].isdigit() and len(a := l.split("\t")) > 2}
    A, B, *C = map(typed, eyes[:3]); last = C[0] if C else {}; again = typed(eyes[3]) if len(eyes) > 3 else {}; why = {int(a[0]): a[3].strip() for l in eyes[3].read_text().splitlines() if l[:1].isdigit() and len(a := l.split("\t")) > 3} if again else {}; D = json.loads(what.read_text()); E = D["places"]; ok = lambda n: n in A and n in B and (A[n][0] == B[n][0] == "?" or A[n][1] == B[n][1] and equal(A[n][0], B[n][0])); differ = [e["n"] for e in E if not ok(e["n"])]; open_ = [n for n in differ if n not in last]
    print(len(E), "places, the two readers differ on", len(differ), "; not settled:", open_)
    if open_: raise SystemExit(1)
    with to.open("w") as o:
        o.write(json.dumps({"whole": D["whole"], "seed": SEED, "readers_differed_on": len(differ)}) + "\n")
        for e in E:
            n = e["n"]; first = last.get(n) or A[n]; v = again.get(n) or first; more = {"first": {"eye": first[0], "here": first[1]}, "why": why.get(n, "")} if n in again else {}
            o.write(json.dumps({k: e[k] for k in ("n", "job", "paper", "file", "page", "field", "box", "runs", "proofs")} | {"eye": v[0], "here": v[1]} | more, ensure_ascii=False) + "\n")


def verdict(e: dict, run: str) -> str:
    return "unreadable" if e["eye"] == "?" else "wrong" if not equal(e["eye"], e["runs"][run]) else {True: "right", False: "other heading", None: "right, heading unclear", "elsewhere": "wrong place"}[e["here"]]


def count(f: Path = LOT) -> dict:
    """{set: {run: what came of its lot}}. low and high: 95 % of 4,000 draws of whole bills, because the figures of one bill share their faults."""
    from score import upper
    top, *E = map(json.loads, f.read_text().splitlines()); N: dict = {}
    def share(L: list[tuple[dict, str]], bad: set[str]) -> dict:
        J = collections.defaultdict(lambda: [0, 0])
        for e, v in L: J[e["job"]][0] += v in bad; J[e["job"]][1] += 1
        k = sum(v in bad for _, v in L); R, G = random.Random(SEED), sorted(J.values()); S = sorted((sum(x[0] for x in D) / sum(x[1] for x in D)) for D in (R.choices(G, k=len(G)) for _ in range(4000))); lo, hi = upper(k, len(L))
        return {"share": round(100 * k / len(L), 1), "low": round(100 * min(S[100], lo), 1), "high": round(100 * max(S[3899], hi), 1)}
    for name, w in top["whole"].items():
        L = [(e, verdict(e, name)) for e in E if name in e["runs"]]; C = collections.Counter(v for _, v in L); K = [(e, v) for e, v in L if v != "unreadable"]; s, r = name.split("/")
        N.setdefault(s, {})[r] = {"drawn": len(L), "of": w["accepted elsewhere"], "right": C["right"] + C["right, heading unclear"], "heading_unclear": C["right, heading unclear"], "wrong": C["wrong"], "other_heading": C["other heading"], "wrong_place": C["wrong place"], "unreadable": C["unreadable"], "wrong_share": share(K, {"wrong", "other heading"}), "with_wrong_places": share(K, {"wrong", "other heading", "wrong place"})}
    return N


def ways(f: Path = LOT) -> dict:
    """The same places by what the figure rests on. A place that several runs drew counts once, a figure nobody can read not at all. Wrong: another figure or another heading."""
    top, *E = map(json.loads, f.read_text().splitlines()); W = {k: {"figures": 0, "wrong": 0} for k in ("proof", "alike", "alike_unknown_paper_tables")}
    for e in E:
        r = next(iter(e["runs"])); v = verdict(e, r); bad = v in ("wrong", "other heading")
        if v == "unreadable": continue
        for k in ["proof"] if e["proofs"][r] != ["alike"] else ["alike", *(["alike_unknown_paper_tables"] if e["paper"] == "other" and e["field"] in SAYS else [])]: W[k]["figures"] += 1; W[k]["wrong"] += bad
    return {"places": len(E), "readers_differed_on": top["readers_differed_on"]} | W


if __name__ == "__main__":
    a = sys.argv[1:]; P = lambda s: Path(s).expanduser()
    if a[:1] == ["list"]:
        n, R = 120, {}
        for k, v in (x.split("=", 1) for x in a[3:]):
            if k == "n": n = int(v)
            else: R[k] = (n, P(v))
        draw_lot(P(a[1]), P(a[2]), R)
    elif a[:1] == ["draw"]: pictures(P(a[1]), P(a[2]), [P(x) for x in a[3:]])
    elif a[:1] == ["judge"]: judge(P(a[1]), P(a[2]), [P(x) for x in a[3:]])
    elif a[:1] == ["count"]: print(json.dumps(count() | {"lot": ways()}, indent=1))
    else: raise SystemExit(__doc__)
