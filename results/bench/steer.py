"""What Patram does when the question steers it (BharatGen calls it OCR 3.0): read one row only, leave names out, mark what can't be read, look at two papers at once.
usage: steer.py row  PAGES KEYS OUT.jsonl URL      real city bills: "read only the row with the rate 259.36", scored against the key and against the reading of the whole page
       steer.py hide PAGES KEYS OUT.jsonl URL      the same bills: leave out names and phone numbers. NAMES=file with one name on each line; only counts are printed
       steer.py mark DAMAGED PERFECT OUT.jsonl URL  damaged drawn book pages (damage.py): plain question against "write [UNCLEAR] where it can't be read for certain"
       steer.py two  PAPERS PERFECT OUT.jsonl URL   a page of the measurement book and the bill in one question: do they agree on the quantity?
PAGES and KEYS are the folders of results/city/readers.py (gather) and the typed keys; PERFECT is demo/perfect.json."""
import base64, collections, io, json, math, os, re, sys, time, urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
sys.path[:0] = [str(Path(__file__).resolve().parents[2]), str(Path(__file__).resolve().parents[1] / "city")]
from milaan.reader.prompts import PAGE
from readers import keyed, lines, load
from score import num
def wil(k, m, z=1.96):
    if not m: return "none"
    p = k / m; d = 1 + z * z / m; c = p + z * z / 2 / m; e = z * math.sqrt(p * (1 - p) / m + z * z / 4 / m / m); return f"{k} of {m}, {100 * p:.1f} % ({100 * (c - e) / d:.1f} to {100 * (c + e) / d:.1f})"
def ask(url, pics, text, most=6000):
    C = [{"type": "image_url", "image_url": {"url": "data:image/jpeg;base64," + base64.b64encode(b).decode()}} for b in pics] + [{"type": "text", "text": text}]; t = time.time()
    try: r = json.load(urllib.request.urlopen(urllib.request.Request(url + "/v1/chat/completions", json.dumps({"model": "patram", "temperature": 0, "max_tokens": most, "messages": [{"role": "user", "content": C}]}).encode(), {"Content-Type": "application/json"}), timeout=900)); return r["choices"][0]["message"]["content"], round(time.time() - t, 2), r["choices"][0]["finish_reason"]
    except Exception as e: return "", 0., "error " + repr(e)[:80]
def run(J, out, threads=12):
    with ThreadPoolExecutor(threads) as ex: R = list(ex.map(lambda j: {**j[0], **dict(zip(("text", "s", "end"), ask(*j[1:])))}, J))
    Path(out).write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in R)); print(len(R), "answers,", dict(collections.Counter(r["end"][:5] for r in R))); return R
def bills(pages, keys):
    P = {(j, f, p["number"]): Path(p["image_url"]).read_bytes() for j, _, f, p in load(Path(pages))}; return [(job, P[job, f, n], K) for job, kind, f, n, K in keyed(Path(keys)) if kind == "bill" and (job, f, n) in P]
what, a, b, out, url = sys.argv[1:6]
if what == "row":
    J = []
    for job, im, K in bills(a, b):
        J.append((dict(job=job, way="page"), url, [im], PAGE)); C = collections.Counter(k.get("r") for k in K); rows = [k for k in K if C[k.get("r")] == 1 and all(k.get(n, "?") != "?" and num(k[n]) is not None for n in "qra")]
        for k in rows[:: max(1, math.ceil(len(rows) / 10))]: J.append((dict(job=job, way="row", key=k), url, [im], f'Read only the row of this table whose rate is {k["r"]}. Reply as JSON with the keys "quantity" and "amount", with the figures of this bill exactly as they are printed. Read nothing else.', 200))
    R = run(J, out); W = {r["job"]: [sorted(l) for l in lines(r["text"])] for r in R if r["way"] == "page"}; T = collections.Counter()
    for r in R:
        if r["way"] != "row": continue
        N = [num(x) for x in re.findall(r"-?[\d,]*\.?\d+", r["text"])]; own = [l for l in W[r["job"]] if num(r["key"]["r"]) in l]
        for n in "qa":
            v = num(r["key"][n]); one = v in N; two = any(v in l for l in own); T["figures"] += 1; T["row"] += one; T["page"] += two; T["either"] += one or two
        both = N and any(all(x in l for x in N) for l in own); T["rows"] += 1; T["same"] += bool(both); T["same, wrong"] += bool(both) and not all(num(r["key"][n]) in N for n in "qa")
    s = sorted(r["s"] for r in R if r["way"] == "row"); p = sorted(r["s"] for r in R if r["way"] == "page")
    print("asked for one row:", wil(T["row"], T["figures"])); print("same figures in the reading of the whole page:", wil(T["page"], T["figures"])); print("right in one of the two:", wil(T["either"], T["figures"])); print("rows where both say the same:", wil(T["same"], T["rows"]), "; of these wrong", wil(T["same, wrong"], T["same"])); print(f"seconds in the middle: row {s[len(s) // 2]}, page {p[len(p) // 2]}")
if what == "hide":
    names = [w.strip().lower() for w in Path(os.path.expanduser(os.environ["NAMES"])).read_text().splitlines() if len(w.strip()) > 3]; phone = re.compile(r"(?<!\d)[6-9]\d{9}(?!\d)"); HIDE = PAGE + " Leave out the names of people, phone numbers, e-mail addresses and identity numbers, and write [HIDDEN] in their place."
    B = bills(a, b); R = run([(dict(job=j, way=w), url, [im], q) for j, im, _ in B for w, q in (("page", PAGE), ("hide", HIDE))], out); K = {j: k for j, _, k in B}; T = collections.defaultdict(collections.Counter)
    for r in R:
        t = r["text"].lower(); S = lines(r["text"]); T[r["way"]].update(names=sum(bool(re.search(rf"(?<!\w){re.escape(n)}(?!\w)", t)) for n in names), phones=len(set(phone.findall(t))), pages=1, marks=t.count("[hidden]"), figures=sum(num(k[n]) is not None for k in K[r["job"]] for n in k if k[n] != "?"), right=sum(any(num(k[n]) in l and num(k.get("r", k[n])) in l for l in S) for k in K[r["job"]] for n in k if k[n] != "?" and num(k[n]) is not None))
    for w, c in T.items(): print(w, dict(c), "figures kept", wil(c["right"], c["figures"]))
if what == "mark":
    P = json.loads(Path(b).read_text()); K = collections.defaultdict(list)
    for q in P["projects"]:
        for p in q["papers"]:
            if p["kind"] == "measurement_book":
                for r in p["rows"]:
                    F = [f["text"] for f in r["figures"].values() if num(f["text"]) is not None]
                    if F: K[r["page_id"]].append(F)
    MARK = PAGE + " Where a figure is smudged, covered or can not be read for certain, write [UNCLEAR] in its place. Do not guess."; J = []
    for d in sorted(Path(a).iterdir()):
        for f in sorted(d.glob("*.jpg")):
            pid = re.sub(r"mb_p(\d+)", r"mb-\1", f.stem)
            if pid in K: J += [(dict(kind=d.name[:-1], level=int(d.name[-1]), page=pid, way=w), url, [f.read_bytes()], q, 4000) for w, q in (("page", PAGE), ("mark", MARK))]
    R = run(J, out, 16); T = collections.defaultdict(collections.Counter)
    for r in R:
        O = lines(r["text"]); U = {float(x) for F in K[r["page"]] for x in map(num, F)}; got = [v for l in O for v in l]; n = ok = 0
        for F in K[r["page"]]:
            best = max((sum(num(x) in l for x in F) for l in O), default=0); n += len(F); ok += best if best * 2 >= min(len(F), 2) else 0
        for key in ((r["way"], r["kind"], r["level"]), (r["way"], "all", 0)): T[key].update(figures=n, right=ok, stray=sum(float(v) not in U and "." in str(v) for v in got), marks=r["text"].upper().count("UNCLEAR"), pages=1)
    for k in sorted(T, key=str): c = T[k]; print(*k, "right", wil(c["right"], c["figures"]), "| figures that are not on the page", c["stray"], "| marked unclear", c["marks"])
if what == "two":
    import pypdfium2 as pdfium
    P = json.loads(Path(b).read_text())["projects"][0]["papers"]; bill = next(p for p in P if p["kind"] == "running_bill"); book = next(p for p in P if p["kind"] == "measurement_book"); d = pdfium.PdfDocument(str(Path(a) / "construction/ra_bill_3.pdf")); PG = {}
    for i in range(len(d)): o = io.BytesIO(); d[i].render(scale=2.2).to_pil().convert("RGB").save(o, "JPEG", quality=92); PG[bill["page_ids"][i]] = o.getvalue()
    J = []
    for r in book["rows"]:
        l = next((x for x in bill["rows"] if x["kind"] == "bill_line" and x["item_no"] == r["item_no"]), None)
        if r["kind"] != "total" or not l: continue
        q = next((l["figures"][n]["text"] for n in ("qty_this_bill", "quantity") if n in l["figures"]), None); t = r["figures"]["total"]["text"]
        J.append((dict(item=r["item_no"], book=t, bill=q), url, [(Path(a) / f"measurement_book/mb_p{r['page_id'][3:]}.jpg").read_bytes(), PG[l["page_id"]]], f'The first picture is a page of a measurement book, the second a page of the contractor\'s bill. For item {r["item_no"]}: which total quantity does the book give, and which quantity does the bill claim in this bill? Reply as JSON: {{"book": "", "bill": "", "agree": true or false}}', 200))
    R = run(J, out); T = collections.Counter()
    for r in R:
        g = re.search(r"\{.*\}", r["text"], re.S)
        try: g = json.loads(g[0])
        except Exception: g = {}
        same = num(r["book"]) == num(r["bill"]); T.update(n=1, book=num(str(g.get("book", ""))) == num(r["book"]), bill=num(str(g.get("bill", ""))) == num(r["bill"]), verdict=g.get("agree") is same, differ=not same, caught=not same and g.get("agree") is False); print("item", r["item"], "book", r["book"], "bill", r["bill"], "->", r["text"][:120].replace("\n", " "))
    print(dict(T))
