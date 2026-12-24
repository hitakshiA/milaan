"""Is ordinary reading still as good? Word agreement of each read with the human-checked page text. usage: ohr_text.py name=reads.jsonl ..."""
import sys, json, re, html, collections, numpy as np, pyarrow.parquet as pq
from rapidfuzz.distance import Levenshtein
from ohr_find import H
T = {(r['doc_name'], int(r['page_idx'])): (r['domain'], r['gt_text']) for r in pq.read_table(H + 'OHR-Bench_v2.parquet', columns=['domain', 'doc_name', 'page_idx', 'gt_text']).to_pylist()}
def norm(t): t = html.unescape(re.sub(r'<[^>]+>|\\[a-zA-Z]+|[$#*_|{}\\~^`]', ' ', t or '')).lower(); return re.findall(r'[^\W_]+', t)
S = {}
for a in sys.argv[1:]:
    n, f = a.split('=')
    for r in map(json.loads, open(f)):
        k = (r['doc'], r['page']); g, q = norm(T[k][1]), norm(r['text'])
        if len(g) < 20: continue
        G, Q = collections.Counter(g), collections.Counter(q); c = sum((G & Q).values()); S.setdefault(k, {})[n] = (c / len(g), c / max(1, len(q)), Levenshtein.normalized_similarity(g, q), r['fin'] != 'stop', sum((collections.Counter(w for w in g if w.isdigit()) & collections.Counter(w for w in q if w.isdigit())).values()) / max(1, sum(w.isdigit() for w in g)) if any(w.isdigit() for w in g) else np.nan)
N = [a.split('=')[0] for a in sys.argv[1:]]; K = [k for k in S if len(S[k]) == len(N)]; print(len(K), 'pages read by all')
for n in N: M = np.array([S[k][n] for k in K], float); print(f'{n:10s} words found {np.nanmean(M[:, 0]):.1%}  words correct {np.nanmean(M[:, 1]):.1%}  same order {np.nanmean(M[:, 2]):.1%}  numbers found {np.nanmean(M[:, 4]):.1%}  cut off or looping {int(M[:, 3].sum())}')
for d in sorted({T[k][0] for k in K}): print(f'  {d:15s}', '  '.join(f'{n} {np.mean([S[k][n][2] for k in K if T[k][0] == d]):.1%}' for n in N))
if len(N) == 2:
    d = np.array([S[k][N[1]][2] - S[k][N[0]][2] for k in K]); b = [np.random.default_rng(i).choice(d, len(d)).mean() for i in range(2000)]; print(f'{N[1]} minus {N[0]}: {d.mean():+.2%} (95% range {np.percentile(b, 2.5):+.2%} to {np.percentile(b, 97.5):+.2%}); pages much worse (10+ points): {(d < -.1).sum()}, much better: {(d > .1).sum()}')
