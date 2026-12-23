"""Same strict questions, but Patram sees the whole page plus three overlapping full-resolution strips. Also reads the contractor pages strip by strip.
usage: ask_zoom.py <samples_dir> <out.jsonl>"""
import base64, io, json, math, pathlib, sys, time, urllib.request
from concurrent.futures import ThreadPoolExecutor
from PIL import Image
S, out = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
STRICT = '\nThe first image is the whole page; the others are zoomed strips of the same page, top to bottom. Reply with only the value, exactly as written on the page. If the page does not contain it, reply NOT ON PAGE. If it is there but cannot be read with certainty, reply UNCLEAR.'
def enc(im): b = io.BytesIO(); im.save(b, 'PNG'); return 'data:image/png;base64,' + base64.b64encode(b.getvalue()).decode()
def views(p):
    im = Image.open(p).convert('RGB'); w, h = im.size; bh = int(h * 0.38)
    return [enc(im)] + [enc(im.crop((0, y, w, y + bh))) for y in (0, (h - bh) // 2, h - bh)]
def call(j):
    slug, page, mode, i, prompt, imgs, mx = j
    body = {'model': 'patram', 'temperature': 0, 'max_tokens': mx, 'logprobs': True, 'messages': [{'role': 'user', 'content': [{'type': 'image_url', 'image_url': {'url': u}} for u in imgs] + [{'type': 'text', 'text': prompt}]}]}
    t = time.time()
    try:
        r = json.load(urllib.request.urlopen(urllib.request.Request('http://localhost:8000/v1/chat/completions', json.dumps(body).encode(), {'Content-Type': 'application/json'}), timeout=170))
        c = r['choices'][0]; lp = [x['logprob'] for x in (c.get('logprobs') or {}).get('content') or []]
        res = {'text': c['message']['content'], 'finish': c['finish_reason'], 'min_p': math.exp(min(lp)) if lp else None, 'in': r['usage']['prompt_tokens'], 'out': r['usage']['completion_tokens']}
    except Exception as e: res = {'error': repr(e) + (e.read().decode()[:300] if hasattr(e, 'read') else '')}
    return {'slug': slug, 'page': page, 'mode': mode, 'i': i, 's': round(time.time() - t, 2), **res}
pages = sorted(S.glob('*/pages/*.png'))
with ThreadPoolExecutor(8) as ex: V = dict(zip(pages, ex.map(views, pages)))
short, long = [], []
for k in sorted(S.glob('*/key.json')):
    for i, it in enumerate(json.loads(k.read_text())): short.append((k.parent.name, it['page'], 'strict', i, it['question'] + STRICT, V[k.parent / 'pages' / it['page']], 200))
for p in pages:
    if 'contractor' in str(p):
        for n in (1, 2, 3): long.append((p.parent.parent.name, p.name, 'band', n, 'Extract all text from this page.', [V[p][n]], 2500))
t = time.time()
with ThreadPoolExecutor(16) as a, ThreadPoolExecutor(12) as b, out.open('w') as f:
    ra, rb = a.map(call, short), b.map(call, long)
    for r in ra: f.write(json.dumps(r, ensure_ascii=False) + '\n')
    print(len(short), 'questions in', round(time.time() - t), 's')
    for r in rb: f.write(json.dumps(r, ensure_ascii=False) + '\n')
print('strip read-outs done at', round(time.time() - t), 's')
