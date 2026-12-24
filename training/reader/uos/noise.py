"""Are the labels of a page group right? The tuned model reads the cells; a group it disagrees with far more than the rest is looked at by eye. Labels are never changed from this.
usage: noise.py index.jsonl reads.jsonl sheet.jpg"""
import sys, json, re, collections, random, cv2, numpy as np
R = {x['img']: x for x in map(json.loads, open(sys.argv[2]))}; G = {json.loads(l)['img']: json.loads(l)['g'] for l in open(sys.argv[1])}; n = lambda s: re.sub(r'[\s,]|\.$', '', re.sub(r'<[^>]*>', '', s)); D = collections.defaultdict(list)
for i, x in R.items():
    if x['k'] == 'cell': D[G[i]].append((n(x['r']) == n(x['a']), x))
P = []; random.seed(1)
for g, v in sorted(D.items(), key=lambda z: sum(a for a, _ in z[1]) / len(z[1])):
    bad = [x for a, x in v if not a]; print(f'{g:22s} {len(v):5d} agrees {1 - len(bad) / len(v):.1%}', [(x['a'], x['r'][:9]) for x in bad[:8]]); random.shuffle(bad)
    for x in bad[:6]: i = cv2.imread(x['img']); i = cv2.resize(i, (int(min(250, i.shape[1] * 80 / i.shape[0])), 80)); i = cv2.copyMakeBorder(i, 0, 24, 0, 256 - i.shape[1], 0, value=(255, 255, 255)); cv2.putText(i, f"{g[-8:]} {x['a']} / {x['r'][:9]}", (3, 98), 0, .43, (0, 0, 200), 1); P.append(i)
    P += [np.full((104, 256, 3), 255, np.uint8)] * (-len(P) % 6)
cv2.imwrite(sys.argv[3], np.vstack([np.hstack(P[i:i + 6]) for i in range(0, len(P), 6)]))
