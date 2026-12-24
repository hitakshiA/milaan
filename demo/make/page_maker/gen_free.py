"""Made-up measurement-book pages WITHOUT row lines, as in many municipal books: long joined-up descriptions, measurements, totals, 'Qty limited to', rate and amount, then photographed badly.
Every written line is one table row with the printed columns, so the reader learns one steady form. A quantity is the true product only sometimes, so it must be copied, never worked out.
usage: gen_free.py outdir n seed split(train|val) [workers]"""
import sys, json, os, time, numpy as np, cv2; import gen as G
SS = 2; T1 = ['Providing and laying in position', 'Providing and constructing', 'Providing and fixing', 'Earth work excavation by', 'Supplying and laying', 'Construction of', 'Dismantling the existing', 'Providing flush pointing to', 'Painting two coats over', 'Removing the silt from', 'Providing groove cutting for', 'Laying and jointing of', 'Filling available', 'Transporting the excavated', 'Fabrication and supply of']
T2 = ['plain cement concrete of mix', 'granite size stone masonry', 'pre cast drain cover slab', 'manual means in ordinary soil', 'reinforced cement concrete', 'dense bituminous macadam', 'RCC pipes class NP3', 'solid concrete blocks', 'vitrified tiles for flooring', 'steel reinforcement bars', 'wet mix macadam', 'earth in foundation trenches', 'interlocking paver blocks', 'kerb stones', 'cement mortar']
T3 = ['with 20 mm and down size metal', 'including cost of all materials', 'complete as per specification', 'curing etc. complete', 'machine mixed and vibrated', 'lead upto 50 m and lift', 'labour, hire charges of machinery', 'dressed in course not less than', 'after breaking of clods', 'with all lead and lifts', 'item No. 4.6 page No. 13', 'as directed by the engineer', 'in layers not exceeding 15 cm', 'cost of cutting machine, blade', 'PWD SR 2018-19', 'finishing the top surface neatly', 'of nominal size aggregate']
PL = ['LHS', 'RHS', 'N/S', 'S/S', 'E/S', 'W/S', '1st main', '2nd cross', '3rd main road', '13th cross', 'Pot holes', 'Near temple', 'Park side', 'School front', 'Drain', 'Foot path', 'Deduct', 'Add', 'Chamber', 'Wall', 'Cross drain', 'Bed', 'Side wall', 'Ch. 0 to 30', 'Ch 30 to 60', 'Joint', 'Slab', 'Beam', 'Approach', 'Main road', 'Ward office', 'Layout', 'Colony', 'do', '']
def line(r): q = r.random(); return str(r.choice(T1)) + ' ' + str(r.choice(T2)) if q < .35 else str(r.choice(T3)) if q < .75 else str(r.choice(T2)) + ' ' + str(r.choice(T3))
def dd(r, lo, hi, p): return f'{r.uniform(lo, hi):.{p}f}'
def content(r, n):
    """n written lines -> rows of {column: text}; columns: 0 date/item, 1 description, 2 number, 3 L, 4 B, 5 D, 6 contents, 7 reference"""
    R = []; it = int(r.integers(1, 20)); eq = r.random() < .35; us = r.random() < .65; st = int(r.integers(0, 3))
    while len(R) < n:
        u = str(r.choice(['cum', 'Cum', 'Sqm', 'sqm', 'Rmt', 'Mtr', 'Nos', 'kg', 'MT'])); dp = 3 if r.random() < .25 else 2; k = int(r.integers(1, 5)) if st == 0 else 0
        for i in range(k): R.append({0: f"{it:02d}{r.choice([')', '.', ''])}" if i == 0 else '', 1: line(r)})
        tot = 0; dm = int(r.choice([1, 2, 3], p=[.25, .25, .5])); w = dd(r, .3, 6, 2); h = dd(r, .05, .6, 2); same = r.random() < .6
        for i in range(int(r.integers(1, 7))) if st < 2 else []:
            no = int(r.choice([1, 1, 2, 4, int(r.integers(3, 60))])); L = dd(r, .5, 80, int(r.choice([1, 2, 2]))); B = w if same else dd(r, .3, 6, 2); D = h if same else dd(r, .05, 2.5, 2); q = no * float(L) * (float(B) if dm > 1 else 1) * (float(D) if dm > 2 else 1); z = r.random(); t = f'{q:.{dp}f}'
            if z < .3: j = int(r.choice([i for i, c in enumerate(t) if c.isdigit()])); t = t[:j] + str(r.integers(0 if j else 1, 10)) + t[j + 1:]      # the clerk's own slip: must be copied as written
            elif z < .6: t = dd(r, .5, 900, dp)
            tot += float(t); a = {1: str(r.choice(PL)) if r.random() < .6 else '', 2: str(no), 3: L, 4: B if dm > 1 else '', 5: D if dm > 2 else '', 6: ('= ' if eq else '') + t + (' ' + u if us else '')}
            if dm > 1 and r.random() < .08: a[4] = f"({B}+{dd(r, .3, 6, 2)})/2"
            R.append(a)
        st = 0; v = f'{tot:.{dp}f}' if r.random() < .5 and tot else dd(r, 5, 5000, dp)
        if r.random() < .8: R.append({5: 'Total', 6: v + (' ' + u if r.random() < .7 else ''), 'u': 1})
        if r.random() < .5: lv = dd(r, 5, 5000, 2); R.append({1: f'Qty limited to {lv} {u}', 'at': .35} if r.random() < .5 else {5: 'Qty Ltd to', 6: f'{lv} {u}'})
        if r.random() < .7: R.append({1: f"@ Rs {dd(r, 20, 9000, 2) if r.random() < .8 else int(r.integers(20, 9000))}/{u}", 'at': .4})
        if r.random() < .7:
            am = int(r.integers(500, 5000000)); s = str(am); s = G.num(r, 'money') if r.random() < .5 else s + str(r.choice(['.00', '=00', '/-', ''])); R.append({int(r.choice([6, 7])): 'Rs ' + s, 'u': r.random() < .4})
        it += 1
    return R[:n]
def free(seed):
    r = np.random.default_rng(seed); gap = r.uniform(40, 76) * SS; n = int(r.integers(4, 13)); W = int(r.uniform(1250, 1850)) * SS; ext = 1.6 * gap; H = int(n * gap + 2 * ext); X0 = r.uniform(.0, .05) * W; ref = r.random() < .8
    w = [.06, r.uniform(.26, .38), .055, .085, .085, .075, .12] + ([.12] if ref else []); X = X0 + np.cumsum([0] + w) / sum(w) * (W * r.uniform(.95, 1.02) - X0); m = len(w); pen = G.Pen(r, gap * r.uniform(.3, .5)); INK = np.zeros((H, W), np.float32); UL = np.zeros((H, W), np.float32); NB = []; rows = []
    fam = r.random() < .6; pen.fn = G.ImageFont.truetype(G.FD + str(r.choice(['Cedarville-Cursive', 'LaBelleAurore', 'ReenieBeanie', 'NothingYouCouldDo', 'Zeyada', 'Kalam-Light', 'IndieFlower-Regular', 'ShadowsIntoLight'] if fam else G.HAND)) + '.ttf', pen.fz)
    def draw(L, t, x, y):
        for q, tok in enumerate(t.split(' ')):
            if not tok: continue
            keep = pen.wordfont; pen.wordfont = keep or not all(c.isalnum() or c in '.-/,+:()=' for c in tok); e, B = pen.draw(L, tok, x, y); pen.wordfont = keep
            if L is INK and any(c.isdigit() for c in tok): NB.append((x, e, y))
            x = e + pen.h * r.uniform(.28, .5)
        return x
    def width(t): s = r.bit_generator.state; tmp = np.zeros((int(pen.h * 3), int(pen.h * (len(t) * 1.7 + 4))), np.float32); e = draw(tmp, t, pen.h * .5, pen.h * 2); r.bit_generator.state = s; return e - pen.h * .5
    def fit(t, room):
        for _ in range(2):
            q = room / max(1, width(t))
            if q < 1: pen.h *= q * .97
        return pen.h >= max(10 * SS, .17 * gap)
    C = content(r, n + 2); slope = r.normal(0, .004)
    for i, c in enumerate(C):
        base = ext + (i - 1 + .78) * gap + r.normal(0, .05 * gap); out = [''] * m
        for j in sorted(k for k in c if isinstance(k, int)):
            t = c[j]
            if not t: continue
            if j >= m: j = m - 1
            h0 = pen.h; a, b = X[j], X[j + 1]; word = j == 1 or t[0].isalpha() and j == 5
            if j == 1: long = len(t) > 38; x = a + (c.get('at', 0) * (b - a) if 'at' in c else pen.h * r.uniform(.1, .5)); room = (X[6 if long or 'at' in c else 2] - x) * .97 if long or 'at' in c or all(not c.get(q) for q in (2, 3, 4)) else (b - x) * .95; ok = fit(t, room)
            elif word: ok = fit(t, (b - X[3]) * .9); x = b - width(t) - pen.h * .2
            elif t.startswith('Rs'): ok = fit(t, (b - X[4]) * .95); x = b - width(t) - pen.h * r.uniform(0, .3)
            else: ok = fit(t, (b - a) * (1.02 if j < 6 else .98)); f = width(t); x = a + max(0, b - a - f) * r.uniform(.15, .75)
            if ok: e = draw(INK, t, x, base + slope * x); out[j] = t.replace(' = ', ' ')
            if ok and c.get('u') and j >= 6: [cv2.line(UL, (int(X[5]), int(y)), (int(b), int(y + slope * (b - a))), .9, max(2, int(pen.sw * .7)), cv2.LINE_AA) for y in ((base - 1.25 * pen.h, base + .28 * pen.h) if r.random() < .5 else (base + .28 * pen.h,))]
            pen.h = h0
        if 1 <= i <= n: rows.append(out)
    INK = np.maximum(INK, UL); tint = np.array([r.uniform(205, 252), r.uniform(222, 254), r.uniform(215, 254)], np.float32); I = np.ones((H, W, 3), np.float32) * tint + (G.noise(r, H, W, int(r.uniform(40, 300)), r.uniform(0, 6)) + G.noise(r, H, W, 3, r.uniform(0, 4)))[..., None]; RUL = np.zeros((H, W), np.float32); lw = max(1, int(r.uniform(1, 2.4) * SS)); lc = float(r.choice([30, 60, 90]))
    for x in X: cv2.line(RUL, (int(x), 0), (int(x + r.normal(0, 3)), H), 1., lw, cv2.LINE_AA)
    I = I * (1 - .85 * RUL[..., None]) + lc * .85 * RUL[..., None]
    if r.random() < .3: back = np.fliplr(np.roll(INK, int(r.integers(20, 200)), 0)); I = I * (1 - r.uniform(.04, .16) * back[..., None])
    A = np.clip(INK * np.clip(.88 + G.noise(r, H, W, int(pen.h), .12), .45, 1) * r.uniform(.6, 1.), 0, 1)[..., None]; I = I * (1 - A) + pen.col * A
    if r.random() < .75:      # ticks beside and over the figures, one or two colours
        T = np.zeros((H, W), np.float32); tc = np.array([[40, 40, 215], [60, 160, 40], [150, 150, 20]][int(r.integers(0, 3))], np.float32); pt = r.uniform(.3, .9)
        for a, b, y in NB:
            if r.random() > pt: continue
            x = b + r.normal(0, .3) * pen.h; s = pen.h * r.uniform(.5, 1.1); y -= pen.h * r.uniform(.2, .8); t = max(2, int(pen.sw * r.uniform(.6, 1.1))); P = [(x, y), (x + .25 * s, y + .35 * s), (x + 1.1 * s, y - .6 * s)] if r.random() < .6 else [(x, y + .4 * s), (x + .8 * s, y - .5 * s)]; cv2.polylines(T, [np.int32(P)], False, .9, t, cv2.LINE_AA)
        I = I * (1 - .85 * T[..., None]) + tc * .85 * T[..., None]
    # an open book under a phone: curl, tilt, shade towards the spine
    x, y = np.meshgrid(np.arange(W, dtype=np.float32), np.arange(H, dtype=np.float32)); u = x / W; side = r.random() < .5; u = 1 - u if side else u
    if r.random() < .6: y = y + np.float32(r.uniform(0, .45) * gap * np.exp(-u / r.uniform(.08, .3)) * r.choice([-1, 1]) + r.uniform(-.012, .012) * (x - W / 2)); I = cv2.remap(I, x + np.float32(r.uniform(0, .01) * W * np.exp(-u / .1)), y, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    if r.random() < .6: I = I * (1 - r.uniform(.05, .45) * np.exp(-u / r.uniform(.05, .25)) - r.uniform(0, .15) * u)[..., None]
    I = cv2.resize(np.clip(I, 0, 255), (W // SS, H // SS), interpolation=cv2.INTER_AREA); f = r.uniform(.45, 1) if r.random() < .5 else 1; h_, w_ = I.shape[:2]
    if f < 1: I = cv2.resize(cv2.resize(I, None, fx=f, fy=f, interpolation=cv2.INTER_AREA), (w_, h_), interpolation=cv2.INTER_CUBIC)
    if r.random() < .5: I = cv2.GaussianBlur(I, (0, 0), r.uniform(.4, 1.3))
    if r.random() < .2: I = np.repeat(I.mean(2, keepdims=True), 3, 2)
    I = np.clip((I - 128) * r.uniform(.75, 1.2) + 128 + r.uniform(-15, 15) + r.normal(0, r.uniform(0, 5), I.shape[:2])[..., None], 0, 255).astype(np.uint8); I = cv2.imdecode(cv2.imencode('.jpg', I, [1, int(r.uniform(40, 95))])[1], 1); y0 = int((ext + r.normal(0, .06) * gap) / SS); y1 = int((ext + (n + .12 + r.normal(0, .06)) * gap) / SS); return I[y0:y1], '<table>' + ''.join('<tr>' + ''.join(f'<td>{c}</td>' for c in o) + '</tr>' for o in rows) + '</table>'
def job(a):
    out, seeds, split = a; cv2.setNumThreads(1); R = []; err = 0; last = ''
    if G.bank is None: G.bank = G.Bank(split)
    for s in seeds:
        try: pic, html = free(s)
        except Exception as e: err += 1; last = repr(e)[:200]; continue
        f = f'{out}/f{s}.jpg'; cv2.imwrite(f, pic, [1, 95]); R.append({'img': f, 'q': G.PAGE, 'a': html, 'k': 'strip'})
    return R, err, last
if __name__ == '__main__':
    from concurrent.futures import ProcessPoolExecutor
    out, n, seed, split = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]; wk = int(sys.argv[5]) if len(sys.argv) > 5 else 6; os.makedirs(out, exist_ok=True); t = time.time(); S = list(range(seed, seed + n)); E = k = 0
    with ProcessPoolExecutor(wk) as ex, open(f'{out}/index.jsonl', 'w') as f:
        for R, e, l in ex.map(job, [(out, S[i:i + 20], split) for i in range(0, n, 20)]):
            E += e; k += len(R); [f.write(json.dumps(x, ensure_ascii=False) + '\n') for x in R]; f.flush()
            if l and E < 40: print('failed:', l)
    print(split, n, 'pages ->', k, 'examples, failures', E, round(time.time() - t, 1), 's')
