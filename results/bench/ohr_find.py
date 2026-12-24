"""Track 2 on OHR-Bench v2: does the right page come back for each question? Text search (BM25) over different read-outs of the same pages.
usage: ohr_find.py name=reads.jsonl ... [col:gt_text] [only=reads.jsonl]   only= keeps the pages that file has, so every read-out is searched over the same pages.
Every question searches the WHOLE collection, not just its own document (harder than the benchmark's own setting, which searches inside one document; both are printed)."""
import os, sys, json, re, html, collections, numpy as np, pyarrow.parquet as pq
from pathlib import Path
from scipy.sparse import csr_matrix
H = str(Path(os.environ.get('MILAAN_BENCH') or Path.home() / '.cache/milaan-bench') / 'ohr') + '/'; only = next((a[5:] for a in sys.argv if a.startswith('only=')), None); keep = {(r['doc'], r['page']) for r in map(json.loads, open(only))} if only else None
def toks(t): t = html.unescape(re.sub(r'<[^>]+>|\\[a-zA-Z]+|[$#*_|{}\\~^`]', ' ', t or '')).lower(); return [w[:-1] if len(w) > 4 and w.endswith('s') else w for w in re.findall(r'\d+(?:[.,]\d+)*|[^\W\d_]+', t)]
STOP = set('the a an of in on for to and or is are was were be by with at as from that this it its what which who whom how many much does do did has have had according table figure page document'.split())
def bm25(texts, k1=1.2, b=.75):
    V = {}; r, c, d = [], [], []; L = np.zeros(len(texts))
    for i, t in enumerate(texts):
        C = collections.Counter(toks(t)); L[i] = sum(C.values())
        for w, n in C.items(): r.append(i); c.append(V.setdefault(w, len(V))); d.append(n)
    d = np.array(d, float); r = np.array(r); c = np.array(c); df = np.bincount(c, minlength=len(V)); idf = np.log(1 + (len(texts) - df + .5) / (df + .5)); w = idf[c] * d * (k1 + 1) / (d + k1 * (1 - b + b * L[r] / L.mean())); return V, csr_matrix((w, (c, r)), shape=(len(V), len(texts)))
def rank(V, M, qs):
    r, c = [], []
    for i, q in enumerate(qs):
        for w in set(toks(q)) - STOP:
            if w in V: r.append(i); c.append(V[w])
    return csr_matrix((np.ones(len(r)), (r, c)), shape=(len(qs), len(V))) @ M
def score(name, S, pages, Q):
    doc = np.array([p[0] for p in pages]); ix = {p: i for i, p in enumerate(pages)}; g = np.array([ix[q['p']] for q in Q]); al = np.zeros(len(Q), int); own = np.zeros(len(Q), int); r = np.random.default_rng(0).random(len(pages)) * 1e-9
    for i in range(len(Q)): s = np.asarray(S[i].todense()).ravel() + r if hasattr(S, 'todense') else S[i] + r; al[i] = (s > s[g[i]]).sum(); m = doc == doc[g[i]]; own[i] = (s[m] > s[g[i]]).sum()
    kinds = collections.defaultdict(list)
    for i, q in enumerate(Q): kinds[q['evidence_source']].append(i)
    print(f"{name:22s} whole collection: first {np.mean(al < 1):.1%} top 5 {np.mean(al < 5):.1%} | own document: first {np.mean(own < 1):.1%} top 5 {np.mean(own < 5):.1%} | top 5 by kind", ' '.join(f'{k} {np.mean(al[v] < 5):.0%}' for k, v in sorted(kinds.items())), flush=True); return al
def load():
    Q = [q for q in json.load(open(H + 'qas_v2.json')) if isinstance(q['evidence_page_no'], int)]; [q.update(p=(q['doc_name'], q['evidence_page_no'])) for q in Q]; return Q
if __name__ == '__main__':
    Q = load(); cols = [a[4:] for a in sys.argv if a.startswith('col:')] or ['gt_text']; T = pq.read_table(H + 'OHR-Bench_v2.parquet', columns=['doc_name', 'page_idx'] + cols).to_pylist(); T = [t for t in T if keep is None or (t['doc_name'], int(t['page_idx'])) in keep]; pages = [(t['doc_name'], int(t['page_idx'])) for t in T]; ps = set(pages); n0 = len(Q); Q = [q for q in Q if q['p'] in ps]; print(len(pages), 'pages', len(Q), 'questions of', n0)
    src = {c: [t[c] for t in T] for c in cols}
    for a in sys.argv[1:]:
        if '=' in a and not a.startswith('only='): n, f = a.split('='); R = {(r['doc'], r['page']): r['text'] for r in map(json.loads, open(f))}; src[n] = [R.get(p, '') for p in pages]; print(n, 'pages missing', sum(p not in R for p in pages))
    for n, t in src.items(): V, M = bm25(t); score(n, rank(V, M, [q['questions'] for q in Q]).tocsr(), pages, Q)
