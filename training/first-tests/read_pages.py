"""Read ruled measurement-book pages with Patram. Runs on the GPU machine. usage: read_pages.py <out.jsonl> <page.png> ...
Each page is straightened and cut on its own printed lines: groups of rows at two sizes, then the number columns alone, zoomed."""
import base64, json, os, pathlib, sys, time, urllib.request, cv2, numpy as np
from concurrent.futures import ThreadPoolExecutor, ProcessPoolExecutor
from grid import grid, fill
SIZE = float(os.environ.get('SIZE', 0))      # 0 = as cut; otherwise enlarge by this much and fill to exact tiles
if SIZE: sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)) + '/../pipeline/tune'); from sizes import fit
P = 'Extract all text from this page.'
def jpg(im): return 'data:image/jpeg;base64,' + base64.b64encode(cv2.imencode('.jpg', im, [1, 95])[1].tobytes()).decode()
def plan(f):
    im, tilt, H, V = grid(cv2.imread(f)); h, w = im.shape[:2]; Y = [y for y in fill(H) if .02 * h < y < .985 * h]; name = pathlib.Path(f).name; jobs = []; meta = {'page': name, 'size': [w, h], 'tilt': tilt, 'Y': Y, 'V': [x for x, *_ in V], 'ok': False}
    def add(kind, i, x0, y0, x1, y1, left=None): jobs.append({'page': name, 'kind': kind, 'i': i, 'left': left, 'box': [int(max(0, x0)), int(max(0, y0)), int(min(w, x1)), int(min(h, y1))]})
    gap = float(np.median(np.diff(Y))) if len(Y) > 5 else 0
    X = sorted(x for x, a, z in V if .02 * w < x < .985 * w); part = max(range(len(X) - 1), key=lambda i: X[i + 1] - X[i]) if len(X) > 3 else None
    if len(Y) >= 18 and part is not None and len(X) - part >= 7:
        meta['ok'] = True; c = X[part + 1:]; meta['cols'] = c
        for size, kind in ((5, 'rows5'), (9, 'rows9')):
            for i in range(0, len(Y) - 1, size): e = min(i + size, len(Y) - 1); add(kind, i, 0, Y[i] - .3 * gap, w, Y[e] + .25 * gap)
        for i in range(0, len(Y) - 1, 7):
            e = min(i + 7, len(Y) - 1); y0, y1 = Y[i] - .1 * gap, Y[e] + .06 * gap
            ser = [int(max(0, X[part] - 1.15 * (X[part] - (X[part - 1] if part else 0)))), int(X[part] + 4)]   # the serial-number column, pasted beside each number column
            add('len', i, c[1] - 8, y0, c[3] + 8, y1, ser); add('q7', i, c[3] + 10, y0, c[5] + 14, y1, ser); add('q9', i, c[5] - 14, y0, c[7] + 14 if len(c) > 7 else w, y1, ser)
            add('wlen', i, c[0] + 2, y0, c[4] + 6, y1, ser); add('wqty', i, c[4] - 4, y0, (c[7] if len(c) > 7 else w) + 6, y1, ser)   # wide: writers use different columns for the same figure
            add('ids', i, X[part] + .45 * (c[0] - X[part]), y0, c[0] + 10, y1, ser)
    else:
        for n, fr, kind in ((4, .30, 's4'), (8, .165, 's8')):
            bh = int(h * fr)
            for i in range(n): y = i * (h - bh) // (n - 1); add(kind, i, 0, y, w, y + bh)
    def cut(j, m, soft):
        x0, y0, x1, y1 = j['box']; y0, y1 = max(0, y0 - m), min(h, y1 + m); a = im[y0:y1, x0:x1]
        if j['left']:   # serial column + number column, redrawn as one small ruled table
            l = im[y0:y1, j['left'][0]:j['left'][1]]; a = np.hstack([l, a]); cv2.line(a, (l.shape[1], 0), (l.shape[1], a.shape[0]), (0, 0, 0), 3)
            for y in Y:
                if y0 < y < y1: cv2.line(a, (0, int(y - y0)), (a.shape[1], int(y - y0)), (0, 0, 0), 2)
            a = cv2.copyMakeBorder(a, 3, 3, 3, 3, cv2.BORDER_CONSTANT, value=(0, 0, 0)); a = cv2.copyMakeBorder(a, 12, 12, 12, 12, cv2.BORDER_CONSTANT, value=(255, 255, 255)); a = cv2.resize(a, None, fx=2, fy=2, interpolation=cv2.INTER_CUBIC)
        if SIZE: a = fit(a, SIZE)[0]
        return jpg(cv2.convertScaleAbs(a, alpha=1.25, beta=-25) if soft else a)
    for j in jobs: j['img'] = cut(j, 0, False); j['retry'] = cut(j, int(.012 * h), True)   # second try: a little more margin and contrast
    return meta, jobs
def ask(j):
    t = time.time(); txt = ''; fin = 'timeout'; k = 0; cap = {'wlen': 500, 'wqty': 500, 'len': 500, 'q7': 500, 'q9': 500, 'ids': 500, 'turn': 1000}.get(j['kind'], 1500)
    body = {'model': 'patram', 'temperature': 0, 'max_tokens': cap, 'stream': True, 'messages': [{'role': 'user', 'content': [{'type': 'image_url', 'image_url': {'url': j.pop('img')}}, {'type': 'text', 'text': P}]}]}
    try:
        for l in urllib.request.urlopen(urllib.request.Request('http://localhost:8000/v1/chat/completions', json.dumps(body).encode(), {'Content-Type': 'application/json'}), timeout=120):
            if l.startswith(b'data: {'): c = json.loads(l[6:])['choices'][0]; txt += c['delta'].get('content') or ''; k += 1; fin = c.get('finish_reason') or fin
            if k % 40 == 0 and len(txt) > 300 and any(txt[-n:] * 8 == txt[-8 * n:] for n in range(4, 30)): fin = 'loop'; break
    except Exception as e: fin = repr(e)[:90]
    if fin in ('loop', 'length') and not j.get('again') and j.get('retry'): j2 = {**j, 'again': True, 'img': j['retry']}; return ask(j2)
    j.pop('retry', None)
    return {**j, 'finish': fin, 'out': k, 's': round(time.time() - t, 1), 'text': txt}
if __name__ == '__main__':
    t = time.time()
    with ProcessPoolExecutor(6) as ex: plans = list(ex.map(plan, sys.argv[2:]))
    only = os.environ.get('KINDS', '').split(',') if os.environ.get('KINDS') else None
    jobs = [j for _, js in plans for j in js if not only or j['kind'] in only]; print(len(plans), 'pages,', sum(m['ok'] for m, _ in plans), 'with a full grid,', len(jobs), 'reads; cut in', round(time.time() - t, 1), 's', flush=True)
    with ThreadPoolExecutor(44) as ex, open(sys.argv[1], 'w') as f:
        for m, _ in plans: f.write(json.dumps({'meta': m}) + '\n')
        n = 0
        for r in ex.map(ask, jobs): f.write(json.dumps(r, ensure_ascii=False) + '\n'); n += r['out']
    print('done', round(time.time() - t, 1), 's', n, 'tokens', flush=True)
