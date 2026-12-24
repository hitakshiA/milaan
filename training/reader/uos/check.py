"""Labels under the pictures, to check by eye. usage: check.py index.jsonl out.png kind n [seed]"""
import sys, json, re, random, cv2, numpy as np
L = [json.loads(l) for l in open(sys.argv[1])]; L = [x for x in L if x['k'] == sys.argv[3]]; random.Random(int(sys.argv[5]) if len(sys.argv) > 5 else 3).shuffle(L); T = []
for x in L[:int(sys.argv[4])]:
    a = cv2.imread(x['img']); strip = x['k'] == 'strip'; w = 760 if strip else 230; k = min(w / a.shape[1], (330 if strip else 70) / a.shape[0]); a = cv2.resize(a, None, fx=k, fy=k, interpolation=cv2.INTER_AREA); R = [' | '.join(re.findall(r'<td>(.*?)</td>', r)) for r in re.findall(r'<tr>(.*?)</tr>', x['a'])] if strip else [x['a']]; b = np.full((a.shape[0] + 16 * len(R) + 20, w + 8, 3), 255, np.uint8); b[:a.shape[0], :a.shape[1]] = a
    for i, t in enumerate(R): cv2.putText(b, t.encode('ascii', 'replace').decode(), (4, a.shape[0] + 14 + 16 * i), 0, .45, (0, 0, 220), 1, cv2.LINE_AA)
    cv2.putText(b, str(x.get('g')) + ' ' + str(x.get('n')), (w - 190 if strip else 90, a.shape[0] + 14), 0, .35, (120, 120, 0), 1); T.append(b)
cols = 2 if sys.argv[3] == 'strip' else 7; R = []
for i in range(0, len(T), cols): r = T[i:i + cols]; r += [np.full((10, r[0].shape[1], 3), 255, np.uint8)] * (cols - len(r)); h = max(q.shape[0] for q in r); R.append(np.hstack([cv2.copyMakeBorder(q, 0, h - q.shape[0], 0, 0, cv2.BORDER_CONSTANT, value=(255, 255, 255)) for q in r]))
cv2.imwrite(sys.argv[2], np.vstack(R), [1, 85])
