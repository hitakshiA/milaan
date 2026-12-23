"""Runs on the GPU machine. Every answer-key question, two wordings, plus a full read-out of each page. Greedy, stdlib only.
usage: ask.py <samples_dir> <out.jsonl>"""
import base64, json, math, pathlib, sys, time, urllib.request
from concurrent.futures import ThreadPoolExecutor
S, out = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
STRICT = '\nReply with only the value, exactly as written on the page. If the page does not contain it, reply NOT ON PAGE. If it is there but cannot be read with certainty, reply UNCLEAR.'
img = {}
def data(p):
    if p not in img: img[p] = 'data:image/png;base64,' + base64.b64encode(p.read_bytes()).decode()
    return img[p]
def call(j):
    slug, page, mode, i, prompt, mx = j
    body = {'model': 'patram', 'temperature': 0, 'max_tokens': mx, 'logprobs': True, 'messages': [{'role': 'user', 'content': [
        {'type': 'image_url', 'image_url': {'url': data(S / slug / 'pages' / page)}}, {'type': 'text', 'text': prompt}]}]}
    t = time.time()
    try:
        r = json.load(urllib.request.urlopen(urllib.request.Request('http://localhost:8000/v1/chat/completions', json.dumps(body).encode(), {'Content-Type': 'application/json'}), timeout=300))
        c = r['choices'][0]; lp = [x['logprob'] for x in (c.get('logprobs') or {}).get('content') or []]
        res = {'text': c['message']['content'], 'finish': c['finish_reason'], 'min_p': math.exp(min(lp)) if lp else None, 'mean_p': math.exp(sum(lp) / len(lp)) if lp else None, 'in': r['usage']['prompt_tokens'], 'out': r['usage']['completion_tokens']}
    except Exception as e: res = {'error': repr(e) + (e.read().decode()[:300] if hasattr(e, 'read') else '')}
    return {'slug': slug, 'page': page, 'mode': mode, 'i': i, 's': round(time.time() - t, 2), **res}
jobs = []
for k in sorted(S.glob('*/key.json')):
    key = json.loads(k.read_text()); slug = k.parent.name
    for i, it in enumerate(key):
        jobs += [(slug, it['page'], 'strict', i, it['question'] + STRICT, 200), (slug, it['page'], 'plain', i, it['question'], 400)]
    jobs += [(slug, p.name, 'page', -1, 'Extract all text from this page.', 8192) for p in sorted((k.parent / 'pages').glob('*.png'))]
t = time.time()
with ThreadPoolExecutor(24) as ex, out.open('w') as f:
    for r in ex.map(call, jobs): f.write(json.dumps(r, ensure_ascii=False) + '\n')
print(len(jobs), 'calls in', round(time.time() - t), 's')
