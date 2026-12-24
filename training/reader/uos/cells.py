"""UoS Data Rescue (CC BY 4.0, Singh and Middleton 2025): the labels are pairs of neighbouring cells. Get single cells back.
usage: cells.py folder out.pkl      -> {page: {'cells': [(x0,y0,x1,y1,text)], 'right': {i: j}, 'down': {i: j}}}"""
import json, glob, os, sys, pickle, collections
from concurrent.futures import ProcessPoolExecutor
def inter(a, b): return [max(a[0], b[0]), max(a[1], b[1]), min(a[2], b[2]), min(a[3], b[3])]
def page(f):
    A = json.load(open(f))['augmented_cells']; H = []; V = []; one = []
    for b, t in A:
        t = str(t)
        if t.count(' || ') == 1 and '\n' not in t: H.append((b, *t.split(' || ')))
        elif t.count('\n') == 1 and '||' not in t: V.append((b, *t.split('\n')))
        elif '||' not in t and '\n' not in t: one.append((b, t))
    # a cell shared by a sideways pair and a downward pair that start (or end) at the same corner
    C = {}; tl = collections.defaultdict(list)
    for k, (b, a, c) in enumerate(V): tl[a.strip()].append((b, k, 0)); tl[c.strip()].append((b, k, 1))
    R = {}; D = {}
    def put(b, t):
        k = (t, round((b[0] + b[2]) / 16), round((b[1] + b[3]) / 16))
        for dx in (0, -1, 1):
            for dy in (0, -1, 1):
                q = (k[0], k[1] + dx, k[2] + dy)
                if q in C: return q
        C[k] = b; return k
    hv = {}; vv = {}
    for h, (b, a, c) in enumerate(H):
        for side, t in ((0, a.strip()), (1, c.strip())):
            for vb, k, end in tl[t]:
                x = inter(b, vb); w, g = x[2] - x[0], x[3] - x[1]; edge = abs(b[0] - vb[0]) if side == 0 else abs(b[2] - vb[2]); lev = abs(b[1] - vb[1]) if end == 0 else abs(b[3] - vb[3])
                if w > 8 and g > 8 and w > .75 * (vb[2] - vb[0]) and g > .6 * (b[3] - b[1]) and edge < 25 and lev < 25: q = put(x, t); hv[h, side] = q; vv[k, end] = q
    for h in range(len(H)):
        if (h, 0) in hv and (h, 1) in hv: R[hv[h, 0]] = hv[h, 1]
    for k in range(len(V)):
        if (k, 0) in vv and (k, 1) in vv: D[vv[k, 0]] = vv[k, 1]
    for b, t in one: put(b, t.strip())
    I = {k: i for i, k in enumerate(C)}
    return os.path.basename(f)[:-5], {'cells': [(*map(int, C[k]), k[0]) for k in C], 'right': {I[a]: I[b] for a, b in R.items()}, 'down': {I[a]: I[b] for a, b in D.items()}, 'pairs': (len(H), len(V), len(one))}
if __name__ == '__main__':
    F = sorted(glob.glob(sys.argv[1] + '/Augmented-JSON/*.json'))
    with ProcessPoolExecutor(4) as ex: P = dict(ex.map(page, F, chunksize=8))
    pickle.dump(P, open(sys.argv[2], 'wb')); print(len(P), 'pages', sum(len(p['cells']) for p in P.values()), 'cells', sum(p['pairs'][0] + p['pairs'][1] for p in P.values()), 'pairs')
