"""Read contractor pages strip by strip, streaming, so a slow or looping strip still keeps its text. usage: reband.py <samples_dir> <out.jsonl> page:strip ..."""
import base64, io, json, pathlib, sys, time, urllib.request
from concurrent.futures import ThreadPoolExecutor
from PIL import Image
S, out = pathlib.Path(sys.argv[1]) / 'contractor-running-bill-check/pages', pathlib.Path(sys.argv[2])
def go(a):
    name, n = a.rsplit(':', 1); p = next(S.glob(name + '*')); im = Image.open(p).convert('RGB'); w, h = im.size; bh = int(h * 0.38); y = (0, (h - bh) // 2, h - bh)[int(n) - 1]
    b = io.BytesIO(); im.crop((0, y, w, y + bh)).save(b, 'PNG'); u = 'data:image/png;base64,' + base64.b64encode(b.getvalue()).decode()
    body = {'model': 'patram', 'temperature': 0, 'max_tokens': 3500, 'stream': True, 'messages': [{'role': 'user', 'content': [{'type': 'image_url', 'image_url': {'url': u}}, {'type': 'text', 'text': 'Extract all text from this page.'}]}]}
    t = time.time(); txt = ''; k = 0; fin = 'cut at 100 s'
    for l in urllib.request.urlopen(urllib.request.Request('http://localhost:8000/v1/chat/completions', json.dumps(body).encode(), {'Content-Type': 'application/json'}), timeout=100):
        if l.startswith(b'data: {'):
            c = json.loads(l[6:])['choices'][0]; txt += c['delta'].get('content') or ''; k += 1; fin = c.get('finish_reason') or fin
        if time.time() - t > 100: break
    return {'slug': 'contractor-running-bill-check', 'page': p.name, 'mode': 'band', 'i': int(n), 's': round(time.time() - t), 'out': k, 'finish': fin, 'text': txt}
with ThreadPoolExecutor(9) as ex, out.open('w') as f:
    for r in ex.map(go, sys.argv[3:]): f.write(json.dumps(r, ensure_ascii=False) + '\n'); print(r['page'][:28], r['i'], r['out'], 'tokens', r['s'], 's', r['finish'], repr(r['text'][-90:]))
