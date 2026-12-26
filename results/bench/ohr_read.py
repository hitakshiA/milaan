"""Read OHR-Bench pages (public, 7 kinds of document) with the model on a port. usage: ohr_read.py out.jsonl port|http://host:port pages_per_kind(0 = all) [threads] [form]      form: how Patram is asked to write the page, one of FORMS (default text). ASK="..." asks something else
Every form needs a file of its own. The published numbers of the search test come from these questions (30 pages of each kind). text_label is the answer to label with the plain text below it.
Pages already read in out.jsonl are skipped, failed ones are tried again, so a stopped run carries on. A page without an answer ends the run with 1."""
import sys, io, json, os, base64, time, zipfile, random, urllib.request, collections, cv2, numpy as np, pypdfium2 as pdfium
from concurrent.futures import ThreadPoolExecutor, ProcessPoolExecutor
from address import chat
from ohr_find import H
Z = H + 'pdfs.zip'; IM = H + 'img/'; P = os.environ.get('ASK')
FORMS = {'text': 'Extract all text from this page.', 'markdown': 'Parse this document to Markdown.', 'html': 'Parse this document to HTML.', 'json': 'Parse this document to JSON.',
         'label': 'Write one line for a search index of this page: its title, what it is about, and the ten most important names, words and figures on it.'}
def render(a):      # one document -> its wanted pages as pictures, long side 1650
    n, pp = a; out = []
    try: d = pdfium.PdfDocument(zipfile.ZipFile(Z).read(n + '.pdf'))
    except Exception as e: return [(n, p, None) for p in pp]
    for p in pp:
        f = f"{IM}{n.replace('/', '__')}__{p}.jpg"
        try:
            if not os.path.exists(f): g = d[p]; w, h = g.get_size(); a = g.render(scale=min(4, 1650 / max(w, h))).to_numpy(); a = a[..., :3] if a.ndim == 3 else cv2.cvtColor(a, cv2.COLOR_GRAY2BGR); cv2.imwrite(f, a, [1, 92])
            out.append((n, p, f))
        except Exception: out.append((n, p, None))
    return out
def pages(per):      # the same pages every time: seed fixed, spread over the seven kinds
    import pyarrow.parquet as pq
    T = pq.read_table(H + 'OHR-Bench_v2.parquet', columns=['domain', 'doc_name', 'page_idx']).to_pylist(); D = collections.defaultdict(list)
    for r in T: D[r['domain']].append((r['doc_name'], int(r['page_idx'])))
    R = random.Random(11); return [x for k in sorted(D) for x in (sorted(D[k]) if not per else R.sample(sorted(D[k]), min(per, len(D[k]))))]
def ask(j):
    n, p, f = j; port = sys.argv[2]; body = {'model': 'patram', 'temperature': 0, 'max_tokens': 4096, 'messages': [{'role': 'user', 'content': [{'type': 'image_url', 'image_url': {'url': 'data:image/jpeg;base64,' + base64.b64encode(open(f, 'rb').read()).decode()}}, {'type': 'text', 'text': P}]}]}
    for _ in range(3):
        try: r = json.load(urllib.request.urlopen(urllib.request.Request(chat(port), json.dumps(body).encode(), {'Content-Type': 'application/json'}), timeout=600)); c = r['choices'][0]; return {'doc': n, 'page': p, 'text': c['message']['content'], 'fin': c['finish_reason'], 'out': r['usage']['completion_tokens']}
        except Exception as e: err = repr(e)[:120]; time.sleep(1)
    return {'doc': n, 'page': p, 'text': '', 'fin': err, 'out': 0}
if __name__ == '__main__':
    out, per, th = sys.argv[1], int(sys.argv[3]), int(sys.argv[4]) if len(sys.argv) > 4 else 64; P = FORMS[sys.argv[5]] if len(sys.argv) > 5 else P or FORMS['text']; os.makedirs(IM, exist_ok=True); L = [r for r in map(json.loads, open(out)) if r['fin'] in ('stop', 'length')] if os.path.exists(out) else []; open(out, 'w').write(''.join(json.dumps(r, ensure_ascii=False) + '\n' for r in L)); have = {(r['doc'], r['page']) for r in L}; W = collections.defaultdict(list); t = time.time()
    for n, p in pages(per):
        if (n, p) not in have: W[n].append(p)
    with ProcessPoolExecutor(6) as ex: J = [x for l in ex.map(render, W.items()) for x in l]
    bad = [x for x in J if not x[2]]; print(len(J), 'pages to read, not rendered', len(bad), round(time.time() - t), 's', flush=True); t = time.time(); k = q = lost = 0
    if port_off := sys.argv[2] == '0': sys.exit()
    with ThreadPoolExecutor(th) as ex, open(out, 'a') as f:
        for r in ex.map(ask, [x for x in J if x[2]]): f.write(json.dumps(r, ensure_ascii=False) + '\n'); k += r['out']; q += r['fin'] != 'stop'; lost += r['fin'] not in ('stop', 'length')
    print('read', round(time.time() - t, 1), 's', k, 'tokens; did not finish cleanly', q)
    if lost or bad: sys.exit(f'{lost} pages got no answer, {len(bad)} could not be drawn. Start it again: what is done is kept.')
