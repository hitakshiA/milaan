"""Mixed-language reading: Hindi, Marathi and English. Test only, never trained on.
  lang.py read out.jsonl port|http://... [threads]      read Sarvam Indic OCR Bench blocks (hi, mr, en) and the 130 + 30 Hindi business pages
  lang.py score name=out.jsonl[.gz] ... [to=numbers.json]      word accuracy per language (the benchmark's own scorer) and fields found per kind of page
Fields: a printed value counts as found when it stands in the read-out as printed, spaces and rupee signs aside. "Any script" also takes 12,500 for the same number in Devanagari digits."""
import os, sys, json, re, base64, time, collections, unicodedata, urllib.request
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from address import chat
W = str(Path(os.environ.get('MILAAN_BENCH') or Path.home() / '.cache/milaan-bench') / 'lang') + '/'; P = 'Extract all text from this page.'; LANG = ('Hindi', 'Marathi', 'English')
DEV = str.maketrans('०१२३४५६७८९', '0123456789')


def blocks():
    import pyarrow.parquet as pq
    for f in ('test/test-00000-of-00002.parquet', 'test/test-00001-of-00002.parquet'):
        for r in pq.read_table(W + 'sarvam/' + f).to_pylist():
            if r['language'] in LANG and r['image']['bytes']:       # one English picture is missing from the public file: 299 of 300
                yield {'set': 'sarvam', 'id': r['image_name'], 'lang': r['language'], 'gt': r['gt']}, r['image']['bytes']


def pages():
    for part in ('test', 'clean_source'):
        for l in open(W + f'hyper/data/{part}/metadata.jsonl'):
            r = json.loads(l); f = r['file_name'].split('/')[-1]
            yield {'set': 'hyper', 'part': part, 'id': f[:-4], 'style': r['text_style'], 'digits': r['digits'], 'copy': r['copy_condition'], 'kind': r['doc_type'], 'fields': [(x['key'], x['value'], x.get('value_normalized')) for x in r['fields']], 'cells': [c for t in r['tables'] for row in t['display_rows'] for c in row], 'gt': r['ocr_text']}, open(W + f'hyper/data/{part}/{f}', 'rb').read()


def ask(j, port):
    m, b = j; t = time.time(); txt, n, fin = '', 0, 'error'; kind = 'png' if b[:4] == b'\x89PNG' else 'jpeg'
    body = {'model': 'patram', 'temperature': 0, 'max_tokens': 3500 if m['set'] == 'hyper' else 1500, 'stream': True, 'messages': [{'role': 'user', 'content': [{'type': 'image_url', 'image_url': {'url': f'data:image/{kind};base64,' + base64.b64encode(b).decode()}}, {'type': 'text', 'text': P}]}]}
    try:
        for l in urllib.request.urlopen(urllib.request.Request(chat(port), json.dumps(body).encode(), {'Content-Type': 'application/json'}), timeout=400):
            if l.startswith(b'data: {'):
                c = json.loads(l[6:])['choices'][0]; txt += c['delta'].get('content') or ''; n += 1; fin = c.get('finish_reason') or fin
                if n % 40 == 0 and len(txt) > 300 and any(txt[-k:] * 8 == txt[-8 * k:] for k in range(4, 60)):
                    fin = 'loop'; break
    except Exception as e:
        fin = repr(e)[:80]
    return {**m, 'finish': fin, 'n': n, 's': round(time.time() - t, 1), 'text': txt}


def norm(t):
    t = unicodedata.normalize('NFC', re.sub(r'<[^>]*>|\*\*|[`#|]', ' ', t)); t = re.sub(r'[\u200c\u200d₹]', '', t).replace('–', '-').replace('—', '-'); return re.sub(r'\s+', '', t).lower()


def score(names):
    """Prints both tables and gives the numbers back: {reader: {language or kind of page: ...}}"""
    import gzip, types
    try: from rapidfuzz.distance import Levenshtein; sys.modules.setdefault('editdistance', types.SimpleNamespace(eval=Levenshtein.distance))      # the scorer takes a fast edit distance when there is one; the counts are the same
    except ImportError: pass
    import sarvam_metrics as M
    N = {}; R = {n: [json.loads(l) for l in (gzip.open(f, 'rt', encoding='utf8') if str(f).endswith('.gz') else open(f))] for n, f in (a.split('=', 1) for a in names)}
    print('Sarvam Indic OCR Bench, the benchmark\'s own scorer')
    for n, L in R.items():
        out = {}
        for g in LANG:
            X = [r for r in L if r['set'] == 'sarvam' and r['lang'] == g]; w, c, loop = [], [], 0
            for r in X:
                a, b = M.normalize_for_content(r['gt']), M.normalize_for_content(r['text']); bad, _ = M.is_loop_or_catastrophic(a, b); loop += bad
                if not bad:
                    w.append(M.calculate_wer(a, b)); c.append(M.calculate_cer(a, b))
            N.setdefault(n, {})[g] = {'pictures': len(X), 'words': 100 * (1 - sum(w) / max(1, len(w))), 'letters': 100 * (1 - sum(c) / max(1, len(c))), 'runaway': loop}; out[g] = f'words {100 * (1 - sum(w) / max(1, len(w))):.1f} letters {100 * (1 - sum(c) / max(1, len(c))):.1f} runaway {loop} of {len(X)}'
        print(f'  {n:8s}', out)
    print('Hindi business pages: printed values found, %')
    for n, L in R.items():
        G = collections.defaultdict(lambda: [0, 0, 0, 0, 0])
        for r in L:
            if r['set'] != 'hyper':
                continue
            t = norm(r['text']); u = t.translate(DEV)
            for key in ('all ' + r['part'], f"{r['style']}, {r['digits']} digits", 'copy: ' + r['copy']) if r['part'] == 'test' else ('all ' + r['part'],):
                g = G[key]; g[4] += r['finish'] != 'stop'
                for v in [f[1] for f in r['fields']] + r['cells']:
                    v = norm(str(v or ''))
                    if not v:
                        continue
                    num = bool(re.search(r'\d', v)); g[0] += 1; g[1] += v in t; g[2] += num; g[3] += num and v.translate(DEV) in u
        for k, (a, b, c, d, e) in G.items():
            N.setdefault(n, {})[k] = {'values': a, 'values_right': 100 * b / max(1, a), 'with_digits': c, 'with_digits_right': 100 * d / max(1, c), 'not_finished': e}; print(f'  {n:8s} {k:32s} values {100 * b / max(1, a):5.1f} of {a:5d}   with digits, any script {100 * d / max(1, c):5.1f} of {c:5d}   not finished {e}')
    return N


if __name__ == '__main__':
    if sys.argv[1] == 'score':
        to = next((a[3:] for a in sys.argv[2:] if a.startswith('to=')), None); N = score([a for a in sys.argv[2:] if not a.startswith('to=')])
        if to: json.dump(N, open(to, 'w'), indent=1, ensure_ascii=False)
    else:
        key = lambda r: (r['set'], r.get('part'), r['id']); have = [json.loads(l) for l in open(sys.argv[2])] if os.path.exists(sys.argv[2]) else []; have = [r for r in have if r['finish'] in ('stop', 'length', 'loop')]      # a stopped run carries on
        open(sys.argv[2], 'w').write(''.join(json.dumps(r, ensure_ascii=False) + '\n' for r in have)); done = {key(r) for r in have}; J = [j for j in list(blocks()) + list(pages()) if key(j[0]) not in done]; t = time.time(); print(len(J), 'pictures left,', len(done), 'done', flush=True)
        with ThreadPoolExecutor(int(sys.argv[4]) if len(sys.argv) > 4 else 32) as ex, open(sys.argv[2], 'a') as o:
            for r in ex.map(lambda j: ask(j, sys.argv[3]), J):
                o.write(json.dumps(r, ensure_ascii=False) + '\n'); o.flush()
        print('READ', round(time.time() - t), 's', flush=True)
