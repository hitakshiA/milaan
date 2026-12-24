"""Overview of page groups, to mark by eye which are handwritten. usage: sheet.py folder out_prefix"""
import glob, re, os, sys, cv2, numpy as np, collections, json
from concurrent.futures import ThreadPoolExecutor
D, O = sys.argv[1:3]; G = collections.defaultdict(list)
for f in sorted(glob.glob(D + '/img/Images/*.jpg')):
    n = os.path.basename(f)[:-4]; G[re.sub(r'[_ ]?\d+$', '', n) or 'num'].append(n)
def tile(a):
    n, lab, z = a; p = cv2.imread(f'{D}/img/Images/{n}.jpg'); h, w = p.shape[:2]; k = min(h, w); c = p[h // 2 - k // 6:h // 2 + k // 6, w // 2 - k // 6:w // 2 + k // 6]; c = cv2.resize(c, (z, z), interpolation=cv2.INTER_AREA); b = np.full((z + 14, z + 4, 3), 255, np.uint8); b[:z, :z] = c; cv2.putText(b, lab, (1, z + 11), 0, .32, (0, 0, 200), 1); return b
def sheet(L, cols, z, o):
    with ThreadPoolExecutor(4) as ex: T = list(ex.map(tile, [(n, l, z) for n, l in L]))
    T += [np.full_like(T[0], 255)] * (-len(T) % cols); cv2.imwrite(o, np.vstack([np.hstack(T[i:i + cols]) for i in range(0, len(T), cols)]), [1, 80])
N = sorted(k for k in G if k != 'num'); L = [(G[k][len(G[k]) // 2], f'{i}:{k[:20]}({len(G[k])})') for i, k in enumerate(N)]
for i in range(0, len(L), 66): sheet(L[i:i + 66], 11, 160, f'{O}_g{i // 66}.jpg')
M = sorted(G['num'], key=int); 
for i in range(0, len(M), 170): sheet([(n, n) for n in M[i:i + 170]], 17, 104, f'{O}_n{i // 170}.jpg')
json.dump(N, open(O + '_groups.json', 'w')); print(len(N), len(M))
