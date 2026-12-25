"""Track 2, the last step: who writes the answer, and from what? The questions of the 210 OHR-Bench pages, answered by Patram (one of the two readers) from
  page      the right page as a picture (the best that any search can give it)      text      the right page as the text that Patram read before
  first     the first page the search found, as a picture                            three     the first three pages found, as three pictures in one question
  gone      the first three pages found when the right page is taken away: the only right answer is that it is not there
usage: ohr_answer.py out.jsonl http://host:port order.jsonl reads.jsonl [threads]          then: ohr_answer.py score out.jsonl
An answer counts when every number of the key stands in it (figures), or the key itself does, or at least 80 % of its words (words)."""
import base64, collections, json, math, re, sys, time, urllib.request
from concurrent.futures import ThreadPoolExecutor
from ohr_find import H, load
ASK = "Answer the question from {}. Reply with the answer only, as short as possible. If the answer is not there, reply NOT FOUND.\nQuestion: {}"
num = lambda s: [x.replace(",", "").rstrip(".") for x in re.findall(r"\d[\d,]*(?:\.\d+)?", s or "")]; words = lambda s: re.findall(r"[^\W_]+", (s or "").lower())
said_no = lambda t: bool(re.search(r"not found|not there|don.t know|no information|not (?:mentioned|provided|available|given|stated|specified)|cannot be", t or "", re.I))
def right(key, got):
    a, b = num(key), num(got); k, w = words(key), set(words(got))
    if a and len(" ".join(k)) <= 40: return all(any(x == y or x.lstrip("0") == y.lstrip("0") for y in b) for x in a)
    if k and " ".join(k) in " ".join(words(got)): return True
    return bool(k) and sum(x in w for x in k) >= .8 * len(k)
def wil(k, m, z=1.96): p = k / m; d = 1 + z * z / m; c = p + z * z / 2 / m; e = z * math.sqrt(p * (1 - p) / m + z * z / 4 / m / m); return f"{100 * p:.1f} % ({100 * (c - e) / d:.1f} to {100 * (c + e) / d:.1f})"
def pic(p): return {"type": "image_url", "image_url": {"url": "data:image/jpeg;base64," + base64.b64encode(open(f"{H}img/{p[0].replace('/', '__')}__{p[1]}.jpg", "rb").read()).decode()}}
if sys.argv[1] == "score":
    R = [json.loads(l) for l in open(sys.argv[2])]; W = collections.defaultdict(list); [W[r["way"]].append(r) for r in R]
    for w, L in W.items():
        ok = sum(right(r["key"], r["got"]) and not said_no(r["got"]) for r in L); no = sum(said_no(r["got"]) for r in L); t = sorted(r["s"] for r in L); print(f"{w:6s} {len(L)} questions: right {wil(ok, len(L))}, said not found {wil(no, len(L))}, answered wrongly {wil(len(L) - ok - no, len(L))}, {t[len(t) // 2]:.2f} s in the middle") if w != "gone" else print(f"{w:6s} {len(L)} questions without their page: said not found {wil(no, len(L))}, gave an answer all the same {wil(len(L) - no, len(L))}")
    sys.exit()
out, at, order, reads = sys.argv[1:5]; Q = {q["ID"]: q for q in load()}; O = [json.loads(l) for l in open(order)]; O = [o for o in O if o["text"] == O[0]["text"]]; T = {(r["doc"], r["page"]): r["text"] for r in map(json.loads, open(reads))}; J = []
for o in O:
    q = Q[o["id"]]; s = ASK.format("this page", q["questions"]); m = ASK.format("these pages", q["questions"]); p = tuple(o["page"])
    J += [(q, "page", [pic(p), {"type": "text", "text": s}]), (q, "text", [{"type": "text", "text": "A page of a document:\n" + T.get(p, "")[:24000] + "\n\n" + s}]), (q, "first", [pic(o["found"][0]), {"type": "text", "text": s}]), (q, "three", [*(pic(x) for x in o["found"][:3]), {"type": "text", "text": m}]), (q, "gone", [*(pic(x) for x in o["gone"][:3]), {"type": "text", "text": m}])]
def ask(j):
    q, way, C = j; body = {"model": "patram", "temperature": 0, "max_tokens": 300, "messages": [{"role": "user", "content": C}]}; t = time.time()
    try: r = json.load(urllib.request.urlopen(urllib.request.Request(at + "/v1/chat/completions", json.dumps(body).encode(), {"Content-Type": "application/json"}), timeout=600))["choices"][0]["message"]["content"]
    except Exception as e: r = "ERR " + repr(e)[:100]
    return dict(id=q["ID"], way=way, q=q["questions"], key=q["answers"], kind=q["evidence_source"], got=r, s=round(time.time() - t, 2))
with ThreadPoolExecutor(int(sys.argv[5]) if len(sys.argv) > 5 else 16) as ex, open(out, "w") as f:
    for r in ex.map(ask, J): f.write(json.dumps(r, ensure_ascii=False) + "\n")
