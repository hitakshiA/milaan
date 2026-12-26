"""Track 2 on OHR-Bench v2 (public, 8,561 pages, 7 kinds of document): the search of the product, step by step, over different read-outs of the same pages.
usage: ohr_search.py helpers_url out.jsonl name=reads.jsonl ... [col:gt_text ...]      col: a column of the set, gt_text or one of its damaged versions
       [only=reads.jsonl] [n=2000] [far=1] [piece=120] [order=file.jsonl]
  piece=         length of a piece in words        order=   writes the first five pages found for each question, with and without the right page
  far=1          the pages of only= hold the text of each reader, ALL other pages of the collection stay there as perfect text, so the question has to find its page among 8,561
  words          BM25 over whole pages                        meaning    vectors of pieces of about 120 words, a page counts by its best piece
  both           the two orders joined (reciprocal ranks)     again      the best 24 pieces of `both` read again together with the question (reranker)
  not there      the right page is taken away: how often does the search say "not found", at the limit the product uses, and how often does it wrongly say so when the page is there
Every question searches ALL pages, not only its own document; the benchmark's own setting (own document) is printed too."""
import sys, json, re, time, collections, random, numpy as np, pyarrow.parquet as pq
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
sys.path[:0] = [str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parents[2])]
from ohr_find import bm25, rank, load, H
from milaan.find.passages import _blocks
from milaan.find.meaning import Meaning
from milaan.find.ask import ENOUGH
A = sys.argv[1:]; M = Meaning(A[0], 600); out = open(A[1], 'a'); get = lambda k, d: next((a[len(k):] for a in A if a.startswith(k)), d); only = get('only=', None); N = int(get('n=', 2000)); cols = [a[4:] for a in A if a.startswith('col:')]
keep = {(r['doc'], r['page']) for r in map(json.loads, open(only))} if only else None
def pieces(t, size=int(get('piece=', 120))):      # blocks (a table row, a line) joined up to about 120 words, half a piece of overlap at the seam
    B = [b for b, _ in _blocks(t) if b.strip()]; P, cur, n = [], [], 0
    for b in B:
        for part in [b] if len(b.split()) <= 2 * size else [' '.join(b.split()[i:i + size]) for i in range(0, len(b.split()), size)]:
            cur.append(part); n += len(part.split())
            if n >= size: P.append(' \n'.join(cur)); cur = cur[-1:] if len(cur) > 1 and len(cur[-1].split()) < size / 2 else []; n = sum(len(c.split()) for c in cur)
    if cur: P.append(' \n'.join(cur))
    return P or [' ']
if other := [c for c in cols if c not in pq.read_schema(H + 'OHR-Bench_v2.parquet').names]: sys.exit(f"The set has no column {', '.join(other)}. What a reader wrote is given as name=reads.jsonl (ohr_read.py).")
T = pq.read_table(H + 'OHR-Bench_v2.parquet', columns=list(dict.fromkeys(['doc_name', 'page_idx', 'gt_text'] + cols))).to_pylist(); far = get('far=', '') == '1'; mine = [keep is None or (t['doc_name'], int(t['page_idx'])) in keep for t in T]; T = [t for t, k in zip(T, mine) if k or far]; mine = [k for k in mine if k or far]; pages = [(t['doc_name'], int(t['page_idx'])) for t in T]; ix = {p: i for i, p in enumerate(pages)}; doc = np.array([p[0] for p in pages])
Q = [q for q in load() if q['p'] in ix and mine[ix[q['p']]]]; random.Random(7).shuffle(Q); Q = Q[:N]; g = np.array([ix[q['p']] for q in Q]); qs = [q['questions'] for q in Q]; print(len(pages), 'pages', len(Q), 'questions', flush=True)
src = {c: [t[c] or '' for t in T] for c in cols}
for a in A[2:]:
    if '=' in a and not a.startswith(('only=', 'n=', 'far=', 'piece=', 'order=')): n, f = a.split('='); R = {(r['doc'], r['page']): r['text'] for r in map(json.loads, open(f))}; src[n] = [(R.get(p) or '') if k else t['gt_text'] or '' for p, k, t in zip(pages, mine, T)]; gap = sum(p not in R for p, k in zip(pages, mine) if k); gap and sys.exit(f"{f}: {gap} of the {sum(mine)} pages are not in it, so nothing was counted.")
qv = M.vectors(qs, True); HAD = {}
def vectors(L):      # the same piece is only turned into a vector once
    new = [x for x in dict.fromkeys(L) if x not in HAD]
    if new: [HAD.__setitem__(x, v) for x, v in zip(new, M.vectors(new))]
    return np.stack([HAD[x] for x in L])
def place(S): r = np.random.default_rng(0).random(S.shape[1]) * 1e-9; S = S + r; al = (S > S[np.arange(len(g)), g][:, None]).sum(1); own = np.array([(S[i][doc == doc[g[i]]] > S[i, g[i]]).sum() for i in range(len(g))]); return al, own
def ranks(S): o = np.argsort(-S, 1, kind='stable'); r = np.empty_like(o); r[np.arange(len(S))[:, None], o] = np.arange(S.shape[1]); return r
for name, texts in src.items():
    t0 = time.time(); V, W = bm25(texts); w = np.asarray(rank(V, W, qs).todense(), np.float32); P = [pieces(t) for t in texts]; at = np.array([i for i, p in enumerate(P) for _ in p]); flat = [x for p in P for x in p]; v = vectors(flat); t1 = time.time()
    s = qv @ v.T; first = np.r_[0, np.flatnonzero(np.diff(at)) + 1]; m = np.maximum.reduceat(s, first, axis=1); both = 1 / (20 + ranks(w)) + 1 / (20 + ranks(m)); res = {'words': w, 'meaning': m, 'both': both}
    # the best 24 pieces: from the best 24 pages of `both`, their best piece; and the same with the right page taken away
    def again(gone):
        B = both.copy()
        if gone: B[np.arange(len(g)), g] = -1
        top = np.argsort(-B, 1)[:, :24]
        def one(i):
            pick = [first[p] + int(np.argmax(s[i, first[p]:first[p] + len(P[p])])) for p in top[i]]; return M.rerank(qs[i], [flat[k][:3000] for k in pick])
        with ThreadPoolExecutor(6) as ex: Z = np.array(list(ex.map(one, range(len(g)))))
        full = B - 10; full[np.arange(len(g))[:, None], top] = Z; return full, Z.max(1)
    t2 = time.time(); res['again'], here = again(False); t3 = time.time(); gone, away = again(True)
    if get('order=', None): open(get('order=', None), 'a').writelines(json.dumps(dict(text=name, id=q['ID'], page=q['p'], found=[pages[j] for j in np.argsort(-res['again'][i])[:5]], gone=[pages[j] for j in np.argsort(-gone[i])[:5]], sure=float(here[i]), sure_gone=float(away[i]))) + '\n' for i, q in enumerate(Q))
    for k, S in res.items():
        al, own = place(S); kinds = collections.defaultdict(list); [kinds[q['evidence_source']].append(i) for i, q in enumerate(Q)]
        r = dict(text=name, way=k, pages=len(pages), questions=len(Q), first=float((al < 1).mean()), top5=float((al < 5).mean()), own_first=float((own < 1).mean()), own_top5=float((own < 5).mean()), by={a: float((al[b] < 5).mean()) for a, b in sorted(kinds.items())}); out.write(json.dumps(r) + '\n'); out.flush()
        print(f"{name:18s} {k:8s} all pages: first {r['first']:.1%} top 5 {r['top5']:.1%} | own document: first {r['own_first']:.1%} top 5 {r['own_top5']:.1%} | top 5 by kind " + ' '.join(f'{a} {b:.0%}' for a, b in r['by'].items()), flush=True)
    x = np.r_[here, away]; y = np.r_[np.ones(len(here)), np.zeros(len(away))]; o = np.argsort(x); rk = np.empty(len(x)); rk[o] = np.arange(1, len(x) + 1); auc = (rk[y == 1].sum() - len(here) * (len(here) + 1) / 2) / (len(here) * len(away))
    r = dict(text=name, way='not there', limit=ENOUGH, refused_when_gone=float((away < ENOUGH).mean()), refused_when_there=float((here < ENOUGH).mean()), auc=float(auc), pieces=len(flat), embed_s=t1 - t0, rerank_ms=1000 * (t3 - t2) / len(g)); out.write(json.dumps(r) + '\n'); out.flush()
    print(f"{name:18s} right page gone: refused {r['refused_when_gone']:.1%}; page there: wrongly refused {r['refused_when_there']:.1%}; separation (AUC) {auc:.3f}; {len(flat)} pieces embedded in {t1 - t0:.0f} s, second reading {r['rerank_ms']:.0f} ms a question", flush=True)
