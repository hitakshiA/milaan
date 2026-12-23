"""Read free-form measurement-book pages (phone photos, any rotation, no fixed grid). Runs on the GPU machine. usage: loose.py <out.jsonl> <page.png> ...
Pages come in upright and level (upright.py). Each is read whole and in overlapping strips at three sizes, enlarged."""
import json, pathlib, re, sys, time, cv2, numpy as np
from concurrent.futures import ThreadPoolExecutor
from read_pages import ask, jpg
from proof import products, lines_of
W = 'measurement book number length breadth depth contents quantity total rate date page name work description date brought forward carried item reference no dimensions cement concrete providing'.split()
def fit(im, side): k = side / max(im.shape[:2]); return cv2.resize(im, None, fx=k, fy=k, interpolation=cv2.INTER_AREA if k < 1 else cv2.INTER_CUBIC)
def turned(im, d): return im if d == 0 else cv2.rotate(im, {90: cv2.ROTATE_90_CLOCKWISE, 180: cv2.ROTATE_180, 270: cv2.ROTATE_90_COUNTERCLOCKWISE}[d])
def sense(r):
    t = r['text'].lower(); return 3 * sum(len(products(l)) for l in lines_of(r['text'])) + sum(w in t for w in W) + min(len(re.findall(r'\d+\.\d+', t)), 40) / 4 - (12 if r['finish'] == 'loop' else 0)
def strips(name, d, im):
    h, w = im.shape[:2]; out = []
    for n, fr in ((2, .56), (4, .31), (7, .19)):
        bh = int(h * fr)
        for i in range(n):
            y = i * (h - bh) // (n - 1); a = im[y:y + bh]; k = max(1., min(2.5, 1500 / w)); a = cv2.resize(a, None, fx=k, fy=k, interpolation=cv2.INTER_CUBIC) if k > 1 else a
            m = int(.015 * h); b = cv2.convertScaleAbs(im[max(0, y - m):y + bh + m], alpha=1.25, beta=-25)
            out.append({'page': name, 'kind': f's{n}', 'i': i, 'turn': d, 'box': [0, y, w, y + bh], 'img': jpg(a), 'retry': jpg(b)})
    return out
if __name__ == '__main__':
    t = time.time(); F = [pathlib.Path(f) for f in sys.argv[2:]]
    with ThreadPoolExecutor(6) as ex: ims = dict(zip([f.name for f in F], ex.map(lambda f: cv2.imread(str(f)), F)))
    with ThreadPoolExecutor(40) as ex, open(sys.argv[1], 'w') as f:
        k = 0; w = [{'page': n, 'kind': 'turn', 'i': 0, 'turn': 0, 'score': 1, 'img': jpg(fit(im, 1500)), 'retry': jpg(fit(im, 1300))} for n, im in ims.items()]
        jobs = [j for js in ex.map(lambda n: strips(n, 0, ims[n]), ims) for j in js]
        for r in ex.map(ask, w + jobs): f.write(json.dumps(r, ensure_ascii=False) + '\n'); f.flush(); k += r['out']
    print('done', len(jobs), 'strips', round(time.time() - t, 1), 's', k, 'tokens', flush=True)
