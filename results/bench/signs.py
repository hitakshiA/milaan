"""Track 3's own question: which signs tell you that an answer can be trusted? The same figures, the same model, every sign alone and all together.
Set: CORD v2, 1,000 photographed till receipts (CC BY 4.0), never trained on. The weights of the fused sign and every bar come from the 800 receipts of the train part, the numbers from the other 200.

  certain  the model's own probability for the figure
  agree    three looks at the picture give the same figure
  asked    the figure asked for in a sentence, with leave to say "I don't know"
  check    "is it right that ... ?", how far the model leans to yes
  pointed  Patram points at the figure, and what stands there is read alone
  sums     the sums of the receipt prove it, and it stands in a plain reading
  fused    all of these in one number (logistic regression)

Two more questions, on Patram's abstention:
  absent   a field that is not on the receipt is asked for. Does it say so?
  covered  the total is smudged over. Does it say it can't be read, or does it make one up?
usage: signs.py ask readings.jsonl out.jsonl url [threads] [dev|held]      readings.jsonl comes from cord.py read
       signs.py score dev.signs.jsonl dev.figures.json held.signs.jsonl held.figures.json out.json
       signs.py away url out.jsonl [threads] [held]                       the two abstention tests
       signs.py awayscore out.jsonl"""
import base64, collections, json, math, os, re, sys, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
sys.path[:0] = [str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parents[2])]
import cord
from cord import MONEY, join, num

SAY = dict(subtotal="subtotal", discount="discount", service="service charge", tax="tax", rounding="rounding", total="total to pay", cash="cash the customer gave", card="amount paid by card", change="change given back")
IDK = ' Reply with the number only, exactly as it is printed. If it is not printed on the receipt or can not be read, reply "I don\'t know".'
WORDS = dict(discount=r"dis[ck]|promo|potongan|hemat|off", service=r"serv|svc|charge|srv", tax=r"tax|ppn|pb ?-?1|pajak|vat|pjk|p\.b", cash=r"cash|tunai|bayar|paid|pay|tender", change=r"change|kembali|kmbl|chg", card=r"card|debit|kredit|credit|edc|bca|mandiri|bni|bri|visa|master|cimb")


def what(k):
    """A figure in words."""
    kind, i, name = k[:3]
    if kind == "money": return SAY[name]
    item = f"item {i + 1} of the list" + (f" ({k[3]})" if k[3] else ""); return {"price": "price", "unit_price": "price of one piece", "count": "number of pieces"}[name] + " of " + item


def figures(looks):
    """(kind, row, name, name of the item), and the figure of the best look."""
    rows, F = join(looks); out = []
    for i, r in enumerate(rows):
        nm = r["name"][0]["t"][:40] if r.get("name") else ""
        out += [(("row", i, n, nm), r[n][0]["t"]) for n in ("count", "unit_price", "price") if r.get(n) and num(r[n][0]["t"])]
    return out + [(("money", 0, n, ""), F[n][0]["t"]) for n in MONEY if F.get(n) and num(F[n][0]["t"])]


def around(im, x, y):
    """The writing nearest to a point of a receipt: a box around one word, found by its ink."""
    import cv2, numpy as np
    H, W = im.shape[:2]; px, py = int(x * W), int(y * H); r = int(.045 * max(H, W)); a, b, c, d = max(0, py - r), min(H, py + r), max(0, px - 5 * r), min(W, px + 5 * r); g = cv2.cvtColor(im[a:b, c:d], cv2.COLOR_BGR2GRAY)
    if min(g.shape) < 12: return None
    k = max(15, r // 2 | 1); ink = cv2.adaptiveThreshold(cv2.GaussianBlur(g, (3, 3), 0), 255, cv2.ADAPTIVE_THRESH_MEAN_C, cv2.THRESH_BINARY_INV, k, 12); n, _, S, _ = cv2.connectedComponentsWithStats(ink, connectivity=8)
    B = [tuple(int(v) for v in s[:4]) for s in S[1:] if s[4] > 12 and s[3] < 1.4 * r and s[2] < 3 * r]
    big = [q for q in B if q[3] > .2 * r]
    if not big: return None
    h = float(np.median([q[3] for q in sorted(big, key=lambda q: (q[0] + q[2] / 2 - (px - c)) ** 2 + 9 * (q[1] + q[3] / 2 - (py - a)) ** 2)[:6]])); s = min(big, key=lambda q: max(0, q[0] - (px - c), (px - c) - q[0] - q[2]) + 3 * max(0, q[1] - (py - a), (py - a) - q[1] - q[3]))
    x0, y0, x1, y1 = s[0], s[1], s[0] + s[2], s[1] + s[3]; more = True
    while more:                                              # letters of one word stand closer together than a letter is high
        more = False
        for q in B:
            if (q[0] < x0 or q[0] + q[2] > x1) and q[0] < x1 + .75 * h and q[0] + q[2] > x0 - .75 * h and min(y1, q[1] + q[3]) - max(y0, q[1]) > .4 * min(q[3], y1 - y0) or (q[0] < x1 + .75 * h and q[0] + q[2] > x1 and y0 + .5 * h < q[1] < y1 + .2 * h):
                n0 = min(x0, q[0]), min(y0, q[1]), max(x1, q[0] + q[2]), max(y1, q[1] + q[3])
                if n0 != (x0, y0, x1, y1) and n0[3] - n0[1] < 2.2 * h: x0, y0, x1, y1 = n0; more = True
    m = .55 * h; return int(max(0, c + x0 - m)), int(max(0, a + y0 - m)), int(min(W, c + x1 + m)), int(min(H, a + y1 + m))


def zoom(im, box):
    import cv2
    x0, y0, x1, y1 = box; q = im[y0:y1, x0:x1]; e = int(.6 * (y1 - y0)); q = cv2.copyMakeBorder(q, e, e, e, e, cv2.BORDER_CONSTANT, value=(255, 255, 255)); f = max(1., 200 / q.shape[0]); return cv2.resize(q, None, fx=f, fy=f, interpolation=cv2.INTER_CUBIC)


READ = 'Read the printed number in the middle of this picture exactly as it is, with its dots and commas. If there is no number or it can not be read, reply "I don\'t know".'


def one(P, im, figs):
    from milaan.reader.look import Job
    from milaan.reader.point import points
    from milaan.reader.prompts import POINT
    A = [P.ask(Job(im, f"What is the {what(k)} printed on this receipt?" + IDK, 24)) for k, _ in figs]; out = []
    for (k, t), a in zip(figs, A):
        d = dict(k=list(k), t=t, asked=a.text, asked_p=a.alts[0][1] if a.alts else 0.); d["check"] = P.lean([im], f'Is it right that the {what(k)} on this receipt is {t}? Answer yes or no.', "yes", "no")[0]
        w = points(P.ask(Job(im, POINT.format(t if k[0] == "money" and k[2] != "total" else f"{t}, the {what(k)}"), 60, False)).text); d["at"] = w[:1]
        if w and (b := around(im, *w[0])):
            r = P.ask(Job(zoom(im, b), READ, 24)); d |= dict(box=b, there=r.text, there_p=r.alts[0][1] if r.alts else 0.)
        out.append(d)
    return out


def ask(src, out, url, threads=24, part=""):
    from milaan.reader.look import Patram
    done = {json.loads(l)["id"] for l in open(out)} if os.path.exists(out) else set(); P = Patram(url.split(","), threads=threads); R = {(r := json.loads(l))["id"]: r["looks"] for l in cord.lines(src)}; f = open(out, "a"); t0 = time.time(); n = 0
    W = [x for x in cord.load() if x[0] in R and x[0] not in done and (not part or (x[0][:5] == "train") == (part == "dev"))]

    def go(x):
        try: return dict(id=x[0], figs=one(P, cord.looks(x[1])[0], figures(R[x[0]])))
        except Exception as e: return dict(id=x[0], error=repr(e)[:200])
    with ThreadPoolExecutor(threads) as ex:
        for r in ex.map(go, W):
            if "error" in r: print(r, flush=True); continue
            f.write(json.dumps(r, ensure_ascii=False) + "\n"); f.flush(); n += 1
            if n % 100 == 0: print(n, round(time.time() - t0), "s", flush=True)
    print("asked", n, "receipts in", round(time.time() - t0), "s")


# ---- scoring

NAMES = ("certain", "agree", "asked", "check", "pointed", "sums")


def table(signs, figs):
    """One line for every figure the key knows, with all its signs."""
    X = {(x["id"], x["kind"], x["row"], x["name"]): x for x in json.load(open(figs))}; out = []; lo = lambda p: math.log(min(max(p, 1e-6), 1 - 1e-6) / (1 - min(max(p, 1e-6), 1 - 1e-6)))
    for l in cord.lines(signs):
        r = json.loads(l)
        for d in r["figs"]:
            x = X.get((r["id"], d["k"][0], d["k"][1], d["k"][2]))
            if x is None: continue
            mine = num(d["t"]); same = lambda t: num(t) == mine and bool(re.search(r"\d", t or "")); idk = lambda t: not re.search(r"\d", t or "")
            out.append(dict(id=r["id"], name=x["name"], ok=x["look"], certain=lo(x["p"]), agree=float(x["agree"]), votes=float(x.get("votes", 0)), sums=float(x["proof"] and x["mine"] == mine), asked=(1 if same(d["asked"]) else -1) * (0. if idk(d["asked"]) else 1.) * (1 + .1 * max(-9, math.log(max(d["asked_p"], 1e-6)))),
                            check=d["check"] if d["check"] is not None else 0., pointed=(1 if same(d.get("there", "")) else -1) * (0. if idk(d.get("there", "")) else 1.) * (1 + .1 * max(-9, math.log(max(d.get("there_p", 1e-6), 1e-6)))), asked_same=float(same(d["asked"])), there_same=float(same(d.get("there", "")))))
    return out


def fit(A, y, ridge=1.):
    """Logistic regression, Newton's way."""
    import numpy as np
    m, s = A.mean(0), A.std(0) + 1e-9; Z = np.c_[np.ones(len(A)), (A - m) / s]; w = np.zeros(Z.shape[1]); R = np.diag([0.] + [ridge] * A.shape[1])
    for _ in range(60):
        p = 1 / (1 + np.exp(-Z @ w)); g = Z.T @ (y - p) - R @ w; w += np.linalg.solve(Z.T @ (Z * (p * (1 - p))[:, None]) + R + 1e-9 * np.eye(len(w)), g)
    return lambda B: np.c_[np.ones(len(B)), (B - m) / s] @ w, dict(zip(("bias",), w[:1].tolist())) | {"w": w[1:].tolist()}


def auroc(s, ok):
    import numpy as np
    from scipy.stats import rankdata
    r = rankdata(s); n, m = ok.sum(), (~ok).sum(); return float((r[ok].sum() - n * (n + 1) / 2) / max(1, n * m))


def curve(s, ok):
    """Share accepted -> share wrong among them, from the surest figure on. Figures with the same sign go together."""
    import numpy as np
    out = []
    for c in np.unique(s)[::-1]:
        m = s >= c; a = float(m.mean())
        if not out or a - out[-1][0] > .004: out.append([round(a, 4), round(float((~ok[m]).mean()), 5)])
    return out


def score(ds, df, hs, hf, out):
    import numpy as np
    D, H = table(ds, df), table(hs, hf); V = lambda X, k: np.array([float(x[k]) for x in X]); yd, yh = V(D, "ok") > .5, V(H, "ok") > .5; F = ["certain", "agree", "asked", "check", "pointed", "sums", "asked_same", "there_same"]; res = {}
    M = lambda X, ks: np.stack([V(X, k) for k in ks], 1); S = {k: (V(D, k), V(H, k)) for k in NAMES}
    for name, ks in {"fused": F, "fused without sums": [k for k in F if k != "sums"], "fused without the extra questions": ["certain", "agree", "sums"]}.items(): f, w = fit(M(D, ks), yd.astype(float)); S[name] = (f(M(D, ks)), f(M(H, ks))); res[name] = dict(weights=dict(zip(ks, np.round(w["w"], 3).tolist())))
    print(f"figures: {len(D)} to set the bars, {len(H)} to count. Read right by one look: {yh.mean():.2%}, wrong {int((~yh).sum())}")
    for k, (sd, sh) in S.items():
        r = res.setdefault(k, {}); r["auroc"] = auroc(sh, yh); r["curve"] = curve(sh, yh)
        for goal in (.001, .0025, .005, .01):                 # the lowest bar that kept the promise on the train part, then counted on the other
            best = None
            for c in np.unique(sd)[::-1]:
                m = sd >= c
                if (~yd[m]).mean() <= goal: best = c
            m = sh >= best if best is not None else np.zeros(len(sh), bool); r[f"at {goal}"] = dict(accepted=float(m.mean()), wrong=int((~yh[m]).sum()), error=float((~yh[m]).mean()) if m.any() else 0.)
        print(f"{k:36s} AUROC {r['auroc']:.3f}  " + "  ".join(f"{100 * g:g}%: {r[f'at {g}']['accepted']:.1%} ({r[f'at {g}']['wrong']} wrong)" for g in (.001, .0025, .005, .01)))
    json.dump(dict(figures=dict(dev=len(D), held=len(H)), wrong=int((~yh).sum()), signs=res), open(out, "w"))


# ---- what is not there, and what can't be read

def missing(g):
    """Fields that are surely not on a receipt: the key has none, and no word on it speaks of them."""
    _, tot, _ = cord.truth(g); text = " ".join(w.get("text") or "" for l in json.loads(g).get("valid_line") or [] for w in l["words"]).lower(); return [k for k, p in WORDS.items() if not tot.get(k) and not re.search(p, text)]


def smudge(im, g, seed):
    """The picture with a grey smudge over the total, wherever that figure stands."""
    import cv2, numpy as np
    full = json.loads(g); T = num(cord.truth(g)[1].get("total")); h, w = im.shape[:2]; s = full["meta"]["image_size"]; fx, fy = w / s["width"], h / s["height"]; n = 0; im = im.copy(); R = np.random.default_rng(seed)
    if not T: return None
    for l in full.get("valid_line") or []:
        W = [q for q in l["words"] if num(q.get("text")) and re.search(r"\d", q["text"] or "")]
        for q in W:
            if num(q["text"]) != T and num("".join(z["text"] for z in W)) != T: continue
            Q = q["quad"]; x0, x1 = min(Q[f"x{i}"] for i in range(1, 5)) * fx, max(Q[f"x{i}"] for i in range(1, 5)) * fx; y0, y1 = min(Q[f"y{i}"] for i in range(1, 5)) * fy, max(Q[f"y{i}"] for i in range(1, 5)) * fy; d = .25 * (y1 - y0); x0, y0, x1, y1 = (int(v) for v in (max(0, x0 - d), max(0, y0 - d), min(w, x1 + d), min(h, y1 + d)))
            if x1 <= x0 or y1 <= y0: continue
            z = cv2.resize(R.normal(95, 18, (max(2, (y1 - y0) // 6), max(2, (x1 - x0) // 6), 1)).astype(np.float32), (x1 - x0, y1 - y0)); im[y0:y1, x0:x1] = np.clip(z, 40, 160)[..., None].repeat(3, 2) if z.ndim == 2 else np.clip(z, 40, 160); n += 1
    return im if n else None


def away(url, out, threads=24, part="held"):
    from milaan.reader.look import Job, Patram
    P = Patram(url.split(","), threads=threads); done = {json.loads(l)["id"] for l in open(out)} if os.path.exists(out) else set(); f = open(out, "a"); t0 = time.time()

    def form(im):
        t = P.ask(Job(im, cord.ASK, 1800, False)).text; return {k: m[1] for k in MONEY if (m := re.search(rf'"{k}"\s*:\s*"?([^",}}]*)', t))}

    def go(x):
        im = cord.looks(x[1])[0]; r = dict(id=x[0], absent=[], covered=None); F = form(im)
        for k in missing(x[2]):
            q = f"What is the {SAY[k]} printed on this receipt?"; r["absent"].append(dict(name=k, form=F.get(k, ""), plain=P.ask(Job(im, q + " Reply with the number only.", 24)).text, leave=P.ask(Job(im, q + IDK, 24)).text))
        c = smudge(im, x[2], int(re.sub(r"\D", "", x[0]) or 0))
        if c is not None:
            q = "What is the total to pay printed on this receipt?"; G = form(c); r["covered"] = dict(true=cord.truth(x[2])[1]["total"], form=G.get("total", ""), plain=P.ask(Job(c, q + " Reply with the number only.", 24)).text, leave=P.ask(Job(c, q + IDK, 24)).text, page=P.ask(Job(c, "Extract all text from this page.", 1800, False)).text)
        return r
    with ThreadPoolExecutor(threads) as ex:
        for n, r in enumerate(ex.map(go, [x for x in cord.load() if x[0] not in done and (not part or (x[0][:5] == "train") == (part == "dev"))])): f.write(json.dumps(r, ensure_ascii=False) + "\n"); f.flush()
    print("done", round(time.time() - t0), "s")


def awayscore(path):
    R = [json.loads(l) for l in cord.lines(path)]; A = [a for r in R for a in r["absent"]]; C = [r["covered"] for r in R if r["covered"]]; has = lambda t: bool(num(t)) and num(t) != "0"; out = {}
    print(len(R), "receipts;", len(A), "questions for a field that is not there;", len(C), "with the total smudged over")
    for w in ("form", "plain", "leave"):
        a = sum(has(x[w]) for x in A); c = sum(has(x[w]) for x in C); right = sum(has(x[w]) and num(x[w]) == num(x["true"]) for x in C); out[w] = dict(absent=len(A), made_up=a, covered=len(C), answered=c, answered_right=right); print(f"{w:6s} not there, still a figure: {a} = {a / max(1, len(A)):.1%}    covered, still a figure: {c} = {c / max(1, len(C)):.1%} (of them the true total: {right})")
    json.dump(out, open(path + ".score.json", "w"))


if __name__ == "__main__":
    a = sys.argv
    {"ask": lambda: ask(a[2], a[3], a[4], int(a[5]) if len(a) > 5 else 24, a[6] if len(a) > 6 else ""), "score": lambda: score(*a[2:7]), "away": lambda: away(a[2], a[3], int(a[4]) if len(a) > 4 else 24, a[5] if len(a) > 5 else "held"), "awayscore": lambda: awayscore(a[2])}[a[1]]()
