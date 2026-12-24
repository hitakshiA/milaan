"""Ordinary open pages (DocLayNet, CDLA-Permissive) read by plain Patram: mixed into training so the tuned model still reads normal documents the same way.
usage: keep.py shard.parquet outdir n port"""
import sys, io, json, os, base64, time, urllib.request, pyarrow.parquet as pq
from PIL import Image; from concurrent.futures import ThreadPoolExecutor
f, out, n, port = sys.argv[1], sys.argv[2], int(sys.argv[3]), sys.argv[4]; os.makedirs(out, exist_ok=True); t = time.time(); J = []; P = 'Extract all text from this page.'
for b in pq.ParquetFile(f).iter_batches(64, columns=['image']):
    for r in b.to_pylist():
        if len(J) < n: p = f'{out}/k{len(J)}.jpg'; Image.open(io.BytesIO(r['image']['bytes'])).convert('RGB').save(p, quality=92); J.append(p)
    if len(J) >= n: break
def ask(p):
    body = {'model': 'patram', 'temperature': 0, 'max_tokens': 1800, 'messages': [{'role': 'user', 'content': [{'type': 'image_url', 'image_url': {'url': 'data:image/jpeg;base64,' + base64.b64encode(open(p, 'rb').read()).decode()}}, {'type': 'text', 'text': P}]}]}
    try: c = json.load(urllib.request.urlopen(urllib.request.Request(f'http://localhost:{port}/v1/chat/completions', json.dumps(body).encode(), {'Content-Type': 'application/json'}), timeout=300))['choices'][0]; return p, c['message']['content'], c['finish_reason']
    except Exception as e: return p, '', repr(e)[:80]
k = 0
with ThreadPoolExecutor(64) as ex, open(f'{out}/index.jsonl', 'w') as o:
    for p, a, fin in ex.map(ask, J):
        if fin == 'stop' and len(a) > 30: k += 1; o.write(json.dumps({'img': p, 'q': P, 'a': a, 'k': 'keep'}, ensure_ascii=False) + '\n')
print(len(J), 'pages, kept', k, round(time.time() - t, 1), 's')
