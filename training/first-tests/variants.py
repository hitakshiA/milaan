"""Try reading methods on the 12 tuning pages. Runs on the GPU machine. usage: variants.py <samples_dir> <out.jsonl>
Each page is trimmed to the paper, cut into n overlapping strips, and each strip is read alone with one of three prompts."""
import base64, io, json, pathlib, sys, time, urllib.request
from concurrent.futures import ThreadPoolExecutor
from PIL import Image
S, out = pathlib.Path(sys.argv[1]) / 'contractor-running-bill-check/pages', pathlib.Path(sys.argv[2])
PROMPTS = {'text': 'Extract all text from this page.', 'md': 'Parse this document to Markdown.',
 'care': 'Extract all text from this page. This is a handwritten measurement book or bill. Keep every table row and column. Mark struck-out writing with <del></del> and give the correction written beside it. Write [unclear] for anything that cannot be read with certainty.'}
CUTS = {'whole': (1, 1.0), 's3': (3, .38), 's4': (4, .30), 's6': (6, .21), 's8': (8, .165), 's12': (12, .115), 's16': (16, .09)}
WANT = [w.split(':') for w in sys.argv[3:]]   # e.g. 01,02:s8,s12:text
def trim(im):
    g = im.convert('L').resize((170, max(1, 170 * im.height // im.width))); px = g.load(); w, h = g.size
    row = [sum(px[x, y] for x in range(w)) / w for y in range(h)]; col = [sum(px[x, y] for y in range(h)) / h for x in range(w)]
    ys = [y for y in range(h) if row[y] > 90] or [0, h - 1]; xs = [x for x in range(w) if col[x] > 90] or [0, w - 1]; k = im.width / w
    return im.crop((int(xs[0] * k), int(ys[0] * k), min(im.width, int((xs[-1] + 1) * k)), min(im.height, int((ys[-1] + 1) * k))))
def b64(im): b = io.BytesIO(); im.save(b, 'PNG'); return 'data:image/png;base64,' + base64.b64encode(b.getvalue()).decode()
def ask(j):
    page, cut, i, name, u = j; t = time.time(); txt = ''; fin = 'timeout'; k = 0
    body = {'model': 'patram', 'temperature': 0, 'max_tokens': 3000 if cut != 'whole' else 5000, 'stream': True, 'messages': [{'role': 'user', 'content': [{'type': 'image_url', 'image_url': {'url': u}}, {'type': 'text', 'text': PROMPTS[name]}]}]}
    try:
        for l in urllib.request.urlopen(urllib.request.Request('http://localhost:8000/v1/chat/completions', json.dumps(body).encode(), {'Content-Type': 'application/json'}), timeout=200):
            if l.startswith(b'data: {'):
                c = json.loads(l[6:])['choices'][0]; txt += c['delta'].get('content') or ''; k += 1; fin = c.get('finish_reason') or fin
            if time.time() - t > 200: break
    except Exception as e: fin = repr(e)[:80]
    return {'page': page, 'cut': cut, 'i': i, 'prompt': name, 'finish': fin, 'out': k, 's': round(time.time() - t, 1), 'text': txt}
def cuts(p):
    im = trim(Image.open(p).convert('RGB')); r = []; names = {c: pr.split(',') for pg, cs, pr in WANT if p.name[:2] in pg.split(',') for c in cs.split(',')}
    for c in names:
        n, f = CUTS[c]
        bh = int(im.height * f); r += [(p.name, c, i, b64(im.crop((0, y, im.width, y + bh)))) for i in range(n) for y in [0 if n == 1 else i * (im.height - bh) // (n - 1)]]
    return r
t = time.time()
with ThreadPoolExecutor(8) as ex: parts = [x for r in ex.map(cuts, sorted(S.glob('*.png'))) for x in r]
jobs = [(p, c, i, 'text', u) for p, c, i, u in parts]
print(len(jobs), 'reads; images ready at', round(time.time() - t), 's', flush=True)
with ThreadPoolExecutor(48) as ex, out.open('w') as f:
    for r in ex.map(ask, jobs): f.write(json.dumps(r, ensure_ascii=False) + '\n'); f.flush()
print('done', round(time.time() - t), 's', flush=True)
