"""Training strips and cells cut from real handwritten tables: UoS Data Rescue, CC BY 4.0 (Singh and Middleton, IJDAR 2025, zenodo 15730546).
Only page groups marked handwritten by eye. Some page groups are held out whole. usage: make.py uos_folder cells.pkl outdir"""
import sys, os, re, json, pickle, collections, cv2, numpy as np
from concurrent.futures import ProcessPoolExecutor
D, PK, O = sys.argv[1:4]; PAGE = 'Extract all text from this page.'
NUM = 'Read the handwritten number exactly as it is written, digit by digit, even if it looks like a mistake. Reply with the number only. If it cannot be read, reply UNREADABLE.'
CELL = 'Read the handwritten number in the middle of this cell exactly as it is written, digit by digit, even if it looks like a mistake. Write ? for a digit that cannot be seen. If there is no number, reply EMPTY.'
def group(n):
    if re.fullmatch(r'\d+', n):
        if len(n) == 4 and n[0] == '0': return None
        i = int(n); return 'dwr' if i <= 82 else 'rain' if i <= 165 or 486 <= i <= 497 else 'temp' if 249 <= i <= 292 else None
    for g in ('TCM_Tromelin_1956', 'DWR_1900', '000DDFE3', '000DDFEE', '000DDFF3', '000DE046', '00142A59', '00142A5E', '00142A61', '00142A68', '0088F9F4', 'BUL_Ambanja', 'Zanzibar_East_Africa'):
        if n.startswith(g): return 'dwr' if g == 'DWR_1900' else g
HOLD = ('BUL_Ambanja', 'Zanzibar_East_Africa'); CAP = collections.defaultdict(lambda: (10, 12), rain=(26, 26), temp=(16, 16), TCM_Tromelin_1956=(14, 16), dwr=(5, 5))      # strips, cells for each page; the rainfall sheets look most like a measurement book
def norm(t):
    """-> the label, or None when the label itself is unsure"""
    t = t.strip()
    if any(c in t for c in '°º˚?|^{}\\ʰͪ₄…') or len(t) > 24: return None
    t = re.sub(r'\s*[·•˙]\s*(?=\d)', '.', t); t = re.sub(r'(?<=\d)\s*\.\s+(?=\d)', '.', t)
    if re.search(r'\d \d', t): return None
    return re.sub(r'^([-+]) (?=[\d.])', r'\1', t)
def page(n):
    g = group(n); r = np.random.default_rng(abs(hash(n)) % 2 ** 32 if False else int.from_bytes(n.encode()[-6:], 'big') % 2 ** 32); P = PG[n]; C = P['cells']; R, W = P['right'], P['down']; im = cv2.imread(f'{D}/img/Images/{n}.jpg'); hold = g in HOLD or int.from_bytes(n.encode(), 'big') % 11 == 0; out = []; T = [norm(c[4]) for c in C]; isn = [t is not None and bool(re.fullmatch(r'[-+]?\d*(\.\d+)?', t)) and any(ch.isdigit() for ch in t) for t in T]; H, Wd = im.shape[:2]; S, K = CAP[g]
    hs = [c[3] - c[1] for c, k in zip(C, isn) if k]
    if len(hs) < 12: return []
    ch = float(np.median(hs)); starts = r.permutation(len(C)); used = collections.Counter(); ns = 0
    for s in starts:
        if ns >= S: break
        rows = int(r.choice([3, 4, 5, 6, 8, 10], p=[.1, .1, .35, .15, .15, .15])); cols = int(r.integers(2, 9)); G = []; a = int(s)
        while a is not None and len(G) < rows:
            L = [a]
            while len(L) < cols and L[-1] in R: L.append(R[L[-1]])
            if G and len(L) < len(G[0]): break
            G.append(L[:len(G[0])] if G else L); a = W.get(a)
            if len(G) > 1 and any(W.get(u) != v for u, v in zip(G[-2], G[-1])): G.pop(); break      # sideways and downward links must agree everywhere
        if len(G) < 3 or len(G[0]) < 2: continue
        I = [i for L in G for i in L]
        if any(T[i] is None for i in I) or np.mean([isn[i] for i in I]) < .75 or sum(used[i] for i in I) > .3 * len(I): continue
        bx = np.array([C[i][:4] for i in I]); cen = (bx[:, 1] + bx[:, 3]).reshape(len(G), -1) / 2; gap = np.median(np.diff(cen, axis=0))
        if gap < 10 or np.abs(np.diff(cen, axis=0) - gap).max() > .45 * gap or (bx[:, 3] - bx[:, 1]).max() > 2.2 * gap: continue      # a skipped row would make a wrong label
        x0, y0, x1, y1 = bx[:, 0].min(), bx[:, 1].min(), bx[:, 2].max(), bx[:, 3].max(); q = im[max(0, int(y0 - .06 * gap)):int(y1 + .06 * gap), max(0, int(x0 - r.uniform(0, .15) * gap)):int(x1 + r.uniform(0, .15) * gap)]; k = float(np.clip(r.uniform(38, 66) / gap, .5, 2.4))
        if q.shape[1] * k > 2000: k = 2000 / q.shape[1]
        if gap * k < 26: continue
        q = cv2.resize(q, None, fx=k, fy=k, interpolation=cv2.INTER_AREA if k < 1 else cv2.INTER_CUBIC); f = f'{O}/s_{n}_{ns}.jpg'; cv2.imwrite(f, q, [1, 92]); used.update(I); ns += 1
        out.append({'img': f, 'q': PAGE, 'a': '<table>' + ''.join('<tr>' + ''.join(f'<td>{T[i]}</td>' for i in L) + '</tr>' for L in G) + '</table>', 'k': 'strip', 'g': g, 'n': n, 'hold': hold})
    J = [i for i in range(len(C)) if isn[i]]; w = np.array([1 + 2. * any(c in T[i] for c in '17') + (len(T[i]) > 3) for i in J]); kc = 0
    for i in r.choice(J, min(len(J), K), replace=False, p=w / w.sum()):
        x0, y0, x1, y1 = C[i][:4]; h = y1 - y0; q = im[max(0, int(y0 - .08 * h)):int(y1 + .08 * h), max(0, int(x0 - .1 * h)):int(x1 + .1 * h)]
        if min(q.shape[:2]) < 12: continue
        k = r.uniform(90, 200) / q.shape[0]; q = cv2.resize(q, None, fx=k, fy=k, interpolation=cv2.INTER_CUBIC); f = f'{O}/c_{n}_{kc}.jpg'; cv2.imwrite(f, q, [1, 92]); kc += 1; out.append({'img': f, 'q': NUM if r.random() < .5 else CELL, 'a': T[i], 'k': 'cell', 'g': g, 'n': n, 'hold': hold})
    return out
if __name__ == '__main__':
    os.makedirs(O, exist_ok=True); A = pickle.load(open(PK, 'rb')); PG = {n: p for n, p in A.items() if group(n) and os.path.exists(f'{D}/img/Images/{n}.jpg')}
    with ProcessPoolExecutor(5) as ex: X = [x for l in ex.map(page, PG, chunksize=4) for x in l]
    for name, h in (('index', False), ('val', True)): open(f'{O}/{name}.jsonl', 'w').write(''.join(json.dumps({k: v for k, v in x.items() if k != 'hold'}, ensure_ascii=False) + '\n' for x in X if x['hold'] == h))
    print(len(PG), 'pages', collections.Counter((x['hold'], x['k']) for x in X)); print(collections.Counter((x['g'], x['k']) for x in X if not x['hold']))
