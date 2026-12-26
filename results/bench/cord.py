"""Track 3 on a public set: CORD v2, 1,000 photographed till receipts from Indonesia (CC BY 4.0). We never train on it.
Question: which figures may be used without a person? Compares three rules on the same readings of the same model:
  sure    the model's own probability for the figure is above a limit
  agree   three looks at the picture (different size and contrast) give the same figure
  proof   the product's own solver, unchanged: the receipt's sums prove the figure
A model that reads a whole receipt into a form can work a figure out instead of reading it, and then its sums agree by themselves. So "proof" also asks that the figure stands in a plain reading of the picture (no form asked).
Every value the set's own key gives is counted, also when no reading has it. What is accepted and the key is silent about is counted beside it.
usage: cord.py read out.jsonl port|host:port|http://... [n] [threads] [part]      cord.py plain out.jsonl port [threads] [part]      part: a split of the set, dev = train, held = test and validation
       cord.py score out.jsonl part [to=folder] [-v]                  writes figures.<part>.json and score.<part>.json into the folder (default: beside the readings)
       cord.py tier folder [alpha]                                    the second tier, from the two files figures.dev.json and figures.held.json"""
import sys, io, json, re, os, math, time, base64, collections, difflib, gzip, random
from decimal import Decimal
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from address import chat as url
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
H = Path(os.environ.get('MILAAN_BENCH') or Path.home() / '.cache/milaan-bench') / 'cord'; KEY = Path(__file__).resolve().parents[1] / 'raw/cord/key.json.gz'; MONEY = ['subtotal', 'discount', 'service', 'tax', 'rounding', 'total', 'cash', 'card', 'change']
ASK = ('Read this till receipt. Answer only with JSON of this form: {"items": [{"name": "", "count": "", "unit_price": "", "price": ""}], ' + ', '.join(f'"{k}": ""' for k in MONEY) + '}. '
       'Copy every number exactly as it is printed, with its dots and commas. Use "" for what is not printed on the receipt.')


def load():
    import pyarrow.parquet as pq
    for f in sorted(H.glob('*.parquet')):
        T = pq.read_table(f)
        for i in range(len(T)): yield f"{f.name.split('-')[0]}_{f.name.split('-')[1][-1]}_{i:04d}", T['image'][i].as_py()['bytes'], T['ground_truth'][i].as_py()

def lines(path):      # a saved reading may be packed
    return gzip.open(path + '.gz', 'rt') if not os.path.exists(path) and os.path.exists(path + '.gz') else open(path)

def key():      # what is printed on every receipt; the set's own key, kept here so that scoring needs no download
    if KEY.exists(): return json.loads(gzip.decompress(KEY.read_bytes()))
    K = {i: g for i, _, g in load()}; KEY.write_bytes(gzip.compress(json.dumps(K, ensure_ascii=False).encode(), 9, mtime=0)); return K

def looks(b):
    import cv2, numpy as np
    im = cv2.imdecode(np.frombuffer(b, np.uint8), 1); s = lambda a, m: cv2.resize(a, None, fx=(z := m / max(a.shape[:2])), fy=z, interpolation=cv2.INTER_AREA if z < 1 else cv2.INTER_CUBIC)
    g = cv2.createCLAHE(2.5, (8, 8)).apply(cv2.cvtColor(im, cv2.COLOR_BGR2GRAY)); return [s(im, 1650), s(im, 2150), s(cv2.cvtColor(g, cv2.COLOR_GRAY2BGR), 1350)]

def ask(im, port):
    import cv2, httpx
    from milaan.reader.look import variants
    b = base64.b64encode(cv2.imencode('.jpg', im, [1, 94])[1].tobytes()).decode(); body = {"model": "patram", "temperature": 0, "max_tokens": 1800, "logprobs": True, "top_logprobs": 10, "messages": [{"role": "user", "content": [{"type": "image_url", "image_url": {"url": "data:image/jpeg;base64," + b}}, {"type": "text", "text": ASK}]}]}
    d = httpx.post(url(port), json=body, timeout=600).json(); c = d['choices'][0]; T = [(x['token'], x['logprob'], [(a['token'], a['logprob']) for a in x['top_logprobs']]) for x in c['logprobs']['content']]; text = ''.join(t for t, _, _ in T); at = []; n = 0
    for t, _, _ in T: at.append((n, n + len(t))); n += len(t)
    V = []; item = -1      # every value in the JSON, in the order written, with the tokens that made it
    for m in re.finditer(r'"(name|count|unit_price|price|' + '|'.join(MONEY) + r')"\s*:\s*(?:"((?:[^"\\]|\\.)*)"|(-?[\d.,]+))', text):
        k = m[1]; g = 2 if m[2] is not None else 3; a, z = m.span(g); item += k == 'name'
        if a == z: continue
        S = [T[i] for i, (p, q) in enumerate(at) if q > a and p < z]; V.append(dict(k=k, i=item if k in ('name', 'count', 'unit_price', 'price') else -1, t=m[g], c=[] if k == 'name' else [(re.sub(r'^[\s":]+|[",\s]+$', '', t), p) for t, p in variants(S)][:10], p=round(math.exp(min(x[1] for x in S)), 5)))
    return dict(v=V, end=c['finish_reason'], tokens=d['usage']['completion_tokens'])

def read(out, port, n, threads, part=""):
    done = {json.loads(l)['id'] for l in open(out)} if os.path.exists(out) else set(); t0 = time.time(); f = open(out, 'a'); W = [x for x in load() if x[0] not in done and (not part or (x[0][:5] == "train") == (part == "dev"))][:n or None]; print(len(W), 'receipts to read', flush=True)
    bad = 0
    def one(x):
        try: return dict(id=x[0], looks=[ask(im, port) for im in looks(x[1])])
        except Exception as e: return dict(id=x[0], error=repr(e)[:200])
    with ThreadPoolExecutor(threads) as ex:
        for i, r in enumerate(ex.map(one, W)):
            if 'error' in r: bad += 1; print(r, flush=True); continue
            f.write(json.dumps(r, ensure_ascii=False) + '\n'); f.flush()
            if i % 200 == 199: print(i + 1, round(time.time() - t0), 's', flush=True)
    print('read', round(time.time() - t0), 's')
    if bad: raise SystemExit(f'{bad} receipts could not be read. Start it again: what is done is kept.')

def plain(out, port, threads, part=''):      # the same picture, "extract all text", nothing said about items or totals
    import cv2, httpx
    out = out.replace('.jsonl', '.plain.jsonl'); done = {json.loads(l)['id'] for l in open(out)} if os.path.exists(out) else set(); f = open(out, 'a'); t0 = time.time(); bad = 0
    def one(x):
        try:
            b = base64.b64encode(cv2.imencode('.jpg', looks(x[1])[0], [1, 94])[1].tobytes()).decode(); d = httpx.post(url(port), json={"model": "patram", "temperature": 0, "max_tokens": 1800, "messages": [{"role": "user", "content": [{"type": "image_url", "image_url": {"url": "data:image/jpeg;base64," + b}}, {"type": "text", "text": "Extract all text from this page."}]}]}, timeout=600).json(); return dict(id=x[0], text=d['choices'][0]['message']['content'])
        except Exception as e: return dict(id=x[0], error=repr(e)[:200])
    with ThreadPoolExecutor(threads) as ex:
        for r in ex.map(one, [x for x in load() if x[0] not in done and (not part or (x[0][:5] == 'train') == (part == 'dev'))]):
            if 'error' in r: bad += 1; print(r, flush=True)
            else: f.write(json.dumps(r, ensure_ascii=False) + '\n'); f.flush()
    print('plain', round(time.time() - t0), 's')
    if bad: raise SystemExit(f'{bad} receipts could not be read. Start it again: what is done is kept.')

# ---- scoring

def num(t):      # 45.000 and 45,000 are both forty-five thousand on these receipts; 45,000.00 too. '' when there is no figure
    t = re.sub(r'(?i)rp|idr|[@\s()x*-]', '', str(t or '')); t = re.sub(r'[.,](?=\d{3}(?:\D|$))', '', t); t = re.sub(r'[.,](\d{1,2})$', r'.\1', t); m = re.search(r'\d+(?:\.\d+)?', t); s = m[0] if m else ''
    return re.sub(r'\.0+$', '', s)
minus = lambda t: bool(re.match(r'\s*[-(]|.*-\s*$', str(t or '')))

def truth(gt):
    full = json.loads(gt); g = full['gt_parse']; words = {num(w.get('text')) for l in full.get('valid_line') or [] for w in l.get('words') or []} | {num(''.join(w.get('text') or '' for w in l.get('words') or [])) for l in full.get('valid_line') or []}; one = lambda x: x if isinstance(x, list) else [x]; first = lambda x: next((a for a in one(x) if isinstance(a, str)), '') if x else ''; items = []
    for m in one(g.get('menu') or []):
        if not isinstance(m, dict): continue
        for x in [m, *[s for s in one(m.get('sub') or []) if isinstance(s, dict)]]:
            items.append(dict(name=' '.join(a for a in one(x.get('nm') or '') if isinstance(a, str)), count=first(x.get('cnt')), unit_price=first(x.get('unitprice')), price=first(x.get('price'))))
    s, t = g.get('sub_total') or {}, g.get('total') or {}; s = one(s)[0] if one(s) else {}; t = one(t)[0] if one(t) else {}
    return items, dict(subtotal=first(s.get('subtotal_price')), discount=first(s.get('discount_price')), service=first(s.get('service_price')), tax=first(s.get('tax_price')), total=first(t.get('total_price')), cash=first(t.get('cashprice')), card=first(t.get('creditcardprice')) or first(t.get('emoneyprice')), change=first(t.get('changeprice'))), words

def join(L):      # three looks -> one list of items and totals, every figure with all its looks
    base = max(L, key=lambda l: (l['end'] == 'stop', sum(v['k'] == 'price' for v in l['v']))); I = lambda l: [dict((v['k'], v) for v in l['v'] if v['i'] == i) for i in sorted({v['i'] for v in l['v'] if v['i'] >= 0})]; B = I(base); rows = [collections.defaultdict(list) for _ in B]; F = collections.defaultdict(list)
    for l in [base] + [x for x in L if x is not base]:
        J = I(l); used = set()
        for k, b in enumerate(B):
            like = lambda j: difflib.SequenceMatcher(None, b.get('name', {}).get('t', '').lower(), J[j].get('name', {}).get('t', '').lower()).ratio() + .5 * (num(b.get('price', {}).get('t')) == num(J[j].get('price', {}).get('t'))) - .15 * abs(j - k); c = max((j for j in range(len(J)) if j not in used), key=like, default=None)
            if c is not None and like(c) > .6: used.add(c); [rows[k][n].append(J[c][n]) for n in ('name', 'count', 'unit_price', 'price') if n in J[c]]
        [F[v['k']].append(v) for v in l['v'] if v['i'] < 0]
    return rows, F

def solve(rows, F):
    from milaan.build.prove import Solver
    from milaan.build.view import Spot
    from milaan.solve.chain import Page
    from milaan.solve.rows import RowIn
    sv = Solver({}); clean = lambda V: Spot([dict(view=f'look{i}', text=num(v['t']), candidates=[dict(text=num(t), p=p) for t, p in v['c'] if num(t)]) for i, v in enumerate(V)]); S = {('row', i, k): clean(r[k]) for i, r in enumerate(rows) for k in ('count', 'unit_price', 'price') if r.get(k) and num(r[k][0]['t'])}; S |= {('money', 0, k): clean(V) for k, V in F.items() if num(V[0]['t'])}
    fid = lambda k: '.'.join(map(str, k)); N = lambda k: Decimal(num(S[k].text) or 0) if k in S else None; m = lambda k: ('money', 0, k); fd = {k: sv.field(fid(k), s) for k, s in S.items()}; R = []; names = {}
    for i, r in enumerate(rows):
        k = lambda n: ('row', i, n)
        if k('price') not in S or not fd[k('price')].cands: continue
        X = {'quantity': fd[k('price')]}; names[f'r{i}', 'quantity'] = fid(k('price'))
        if k('count') in S and k('unit_price') in S and fd[k('count')].cands and fd[k('unit_price')].cands: X |= {'number': fd[k('count')], 'length': fd[k('unit_price')]}; names[f'r{i}', 'number'] = fid(k('count')); names[f'r{i}', 'length'] = fid(k('unit_price'))
        R.append(RowIn(f'r{i}', X, -1 if minus(r['price'][0]['t']) else 1))
    add = sum((x.sign if hasattr(x, 'sign') else 1) * N(('row', int(x.id[1:]), 'price')) for x in R) if R else None
    goal = next((k for k in ('subtotal', 'total') if m(k) in S and N(m(k)) == add), None) or next((k for k in ('subtotal', 'total') if m(k) in S), None)
    if R: sv.run([Page('list', R, None, fd[m(goal)] if goal else None, 0)], names | ({('list', 'total'): fid(m(goal))} if goal else {}))
    def tie(parts, total):      # a + b - c = total
        P = [(k, g) for k, g in parts if m(k) in S and fd[m(k)].cands]
        if len(P) > 1 and m(total) in S and fd[m(total)].cands: sv.run([Page('sum', [RowIn(k, {'quantity': fd[m(k)]}, g) for k, g in P], None, fd[m(total)], 0)], {(k, 'quantity'): fid(m(k)) for k, _ in P} | {('sum', 'total'): fid(m(total))})
    if m('total') in S and m('subtotal') in S:
        import itertools
        E = [k for k in ('discount', 'service', 'tax', 'rounding') if m(k) in S]; sg = lambda k: -1 if k == 'discount' or k == 'rounding' and minus(F[k][0]['t']) else 1
        for n in range(len(E), 0, -1):      # tax may be inside the prices already: the first set of parts that fits is used
            hit = next((c for c in itertools.combinations(E, n) if N(m('subtotal')) + sum(sg(k) * N(m(k)) for k in c) == N(m('total'))), None)
            if hit and not any(sum(sg(k) * N(m(k)) for k in c) == 0 for n2 in range(2, len(hit) + 1) for c in itertools.combinations(hit, n2)) and all(N(m(k)) not in (N(m('subtotal')), N(m('total')), 0) for k in hit): tie([('subtotal', 1), *[(k, sg(k)) for k in hit]], 'total')
            if hit: break
    if m('cash') in S and m('change') in S: tie([('total', 1), ('change', 1)], 'cash')
    return {k: sv.figure(fid(k), k[2], s) for k, s in S.items()}

def seen(text):      # every figure of a plain reading, also when its thousands are set apart by a blank
    t = re.sub(r'<[^>]*>', ' ', text); return {num(w) for w in re.findall(r'[\d.,]*\d', t)} | {num(re.sub(r'\s', '', w)) for w in re.findall(r'\d{1,3}(?:[.,]? \d{3})+', t)}

def score(path, v, part='', to=None):
    import numpy as np
    pl = path.replace('.jsonl', '.plain.jsonl'); PL = {(r := json.loads(l))['id']: seen(r['text']) for l in lines(pl)} if os.path.exists(pl) or os.path.exists(pl + '.gz') else None; want = {'dev': ('train',), 'held': ('test', 'valid')}.get(part, (part,))
    G = {i: truth(g) for i, g in key().items()}; X = []; bad = []; n = 0; silent = collections.Counter(); to = Path(to or Path(path).parent); to.mkdir(parents=True, exist_ok=True)
    for l in lines(path):
        r = json.loads(l)
        if not r['id'].startswith(want) or PL is not None and r['id'] not in PL: continue
        n += 1; items, tot, words = G[r['id']]; rows, F = join(r['looks']); fig = solve(rows, F); pair = {}; free = set(range(len(items)))
        for i, row in enumerate(rows):      # our item -> the item of the key
            nm = row['name'][0]['t'].lower() if row.get('name') else ''; like = lambda j: difflib.SequenceMatcher(None, nm, items[j]['name'].lower()).ratio() + .5 * (bool(row.get('price')) and num(row['price'][0]['t']) == num(items[j]['price'])) - .05 * abs(i - j); c = max(free, key=like, default=None)
            if c is not None and like(c) > .5: pair[i] = c; free.discard(c)
        want_ = {('row', j, m) for j, it in enumerate(items) for m in ('count', 'unit_price', 'price') if num(it[m])} | {('money', 0, m) for m, t in tot.items() if m != 'rounding' and num(t)}
        for k, f in fig.items():
            kind, i, name = k; t = tot.get(name) if kind == 'money' else items[pair[i]].get(name) if i in pair else None
            if kind == 'money' and name == 'rounding': continue
            V = (F[name] if kind == 'money' else rows[i][name]); T = num(t) if t is not None else ''; mine = num(f.text)
            took = f.state == 'accept' and (PL is None or mine in PL[r['id']])
            if not T: silent['read'] += 1; silent['proof'] += took; silent['proof, and it stands on the receipt'] += took and mine in words; continue
            want_.discard((kind, pair[i] if kind == 'row' else 0, name))
            X.append(dict(id=r['id'], kind=kind, row=i, name=name, mine=mine, ok=mine == T, look=num(V[0]['t']) == T, p=V[0]['p'], agree=len(V) == 3 and len({num(x['t']) for x in V}) == 1, proof=took, sums=f.state == 'accept', there=mine in words))
            if X[-1]['proof'] and mine != T: bad.append((r['id'], name, 'stands on the receipt under another name' if mine in words else 'MISREAD', 'ours', mine, 'key', T, [x['t'] for x in V], [p.text for p in f.proofs][:2]))
        X += [dict(id=r['id'], kind=kind, row=j, name=name, mine='', ok=False, look=False, p=-1., agree=False, proof=False, sums=False, there=False, missed=True) for kind, j, name in sorted(want_)]
    A = lambda k: np.array([x[k] for x in X]); ok, look, p, ag, pr, there = A('ok'), A('look'), A('p').astype(float), A('agree'), A('proof'), A('there'); N = len(X); print(n, 'receipts', N, 'figures in the key,', sum(x.get('missed', False) for x in X), 'of them in no reading; read right by one look', f'{look.mean():.1%}', '; beside the key:', dict(silent)); out = {}
    def line(name, m, right): w = int((m & ~right).sum()); out[name] = dict(accepted=int(m.sum()), wrong=w, share=float(m.mean()), error=float(w / max(1, m.sum()))); print(f"{name:46s} accepted {m.mean():6.1%} ({m.sum()})  wrong among them {w} = {w / max(1, m.sum()):.2%}")
    if PL is not None: line('the sums say so', A('sums'), ok); line('... counting only figures not on the receipt', A('sums'), ok | there); print('    and the figure stands in a plain reading:')
    line('proof', pr, ok); line('... of proof, counting only figures not on the receipt', pr, ok | there); line('three looks agree', ag, look); line('proof, or nothing', pr & ag, ok); o = np.argsort(-p); cut = p[o][int(pr.sum()) - 1]; line(f'sure: as many as proof accepts (p >= {cut:.4f})', p >= cut, look)
    for c in (.9999, .999, .99, .9): line(f'sure: p >= {c}', p >= c, look)
    for name in ('price', 'count', 'unit_price', 'subtotal', 'tax', 'service', 'discount', 'total', 'cash', 'change'):
        m = A('name') == name
        if m.any(): print(f"  {name:11s} {m.sum():5d} figures, right {ok[m].mean():.1%}, proved {pr[m].mean():.1%}, wrong among proved {int((pr & m & ~ok).sum())}")
    R = collections.defaultdict(list); [R[x['id']].append(x) for x in X]; full = [i for i, L in R.items() if all(x['proof'] for x in L)]; print('receipts where every figure is proved', len(full), 'of', len(R), '; with a wrong one', sum(any(not x['ok'] for x in R[i]) for i in full))
    json.dump([dict(x, p=float(x['p']), ok=bool(x['ok']), look=bool(x['look'])) for x in X], open(to / f'figures.{part or "all"}.json', 'w'))
    curve = [(float(c), float((p >= c).mean()), float((~look[p >= c]).mean())) for c in np.unique(np.quantile(p[p >= 0], np.linspace(0, .98, 60)))]; json.dump(dict(table=out, curve=curve, n=n, figures=N, missed=sum(x.get('missed', False) for x in X), beside_the_key=dict(silent), bad=bad), open(to / f'score.{part or "all"}.json', 'w'), ensure_ascii=False)
    if v: print(len(bad), 'accepted and different from the key:'); [print('  ', b) for b in bad[:60]]

def bound(D, alpha):
    """How sure we may be that at most `alpha` of the accepted figures are wrong. D: {receipt: (accepted, wrong)}. Two tests, and the weaker one counts:
    figures as single draws (exact binomial), and receipts as draws, since the figures of one receipt fail together (one-sided t test on wrong - alpha * accepted)."""
    import numpy as np
    from scipy import stats
    a = np.array([x[0] for x in D.values()], float); w = np.array([x[1] for x in D.values()], float); n, k = int(a.sum()), int(w.sum())
    if not n: return 1.0
    z = w - alpha * a; se = z.std(ddof=1) / len(z) ** .5
    return max(float(stats.binom.cdf(k, n, alpha)), float(stats.t.cdf(z.mean() / se, len(z) - 1)) if se else 1.0)

def tier(folder, alpha=.01, delta=.05):
    """Second tier beside proof: figures no sum proves, taken on the reader's own certainty. The bar is chosen on receipts of the train part only (Learn then Test,
    fixed sequence from strict to loose: go on while the test still says the error is under alpha at 1 - delta), then counted once on the held part."""
    out = {}; X = {q: json.load(open(Path(folder) / f'figures.{q}.json')) for q in ('dev', 'held')}; grid = [1 - 10 ** -e for e in (5, 4.5, 4, 3.5, 3, 2.75, 2.5, 2.25, 2, 1.75, 1.5, 1.25, 1, .75, .5)] + [0]
    rules = {'one look': lambda x, c: x['p'] >= c, 'looks agree': lambda x, c: x['agree'] and x['p'] >= c, 'looks agree, or proof': lambda x, c: x['proof'] or x['agree'] and x['p'] >= c, 'looks agree, and no sum speaks against it': lambda x, c: x['proof'] or x['agree'] and x['p'] >= c and not (x['sums'] and not x['proof'])}
    def take(q, f, c):
        D = {}
        for x in X[q]:
            t = D.setdefault(x['id'], [0, 0])
            if f(x, c): t[0] += 1; t[1] += not (x['ok'] if x['proof'] and f is not rules['one look'] and f is not rules['looks agree'] else x['look'])
        return D
    for name, f in rules.items():
        best = None
        for c in grid:
            if bound(take('dev', f, c), alpha) > delta: break
            best = c
        row = dict(bar=best)
        for q in ('dev', 'held'):
            D = take(q, f, best if best is not None else 2); a, w = (sum(v[i] for v in D.values()) for i in (0, 1)); row[q] = dict(accepted=a, share=a / len(X[q]), wrong=w, error=w / max(1, a))
        N = len(X['held']); cuts = sorted({x['p'] for x in X['held'] if x['p'] >= 0}, reverse=True); cuts = [2, *cuts[::max(1, len(cuts) // 90)], 0]; C = []      # the whole trade-off on the held part, from strict to loose
        for c in cuts:
            a, w = (sum(v[i] for v in take('held', f, c).values()) for i in (0, 1))
            if a and (not C or a / N - C[-1][0] > .004): C.append([round(a / N, 4), round(w / a, 5)])
        row['curve'] = C; out[name] = row; print(f"{name:44s} bar {best if best is None else round(best, 6)}  " + '  '.join(f"{q}: {row[q]['share']:.1%} accepted, {row[q]['wrong']} wrong = {row[q]['error']:.2%}" for q in ('dev', 'held')))
    # the same number of figures taken on one reading's certainty alone: how many of those are wrong. The range: whole receipts drawn again
    R = {}; [R.setdefault(x['id'], []).append((bool(x['proof'] or x['agree'] and x['p'] >= out['looks agree, or proof']['bar']), not (x['ok'] if x['proof'] else x['look']), x['p'], not x['look'])) for x in X['held']] if out['looks agree, or proof']['bar'] is not None else None
    def both(B): L = [x for b in B for x in b]; n = sum(x[0] for x in L); return n, sum(x[0] and x[1] for x in L), sum(x[3] for x in sorted(L, key=lambda x: -x[2])[:n])
    if R:
        n, mine, other = both(R.values()); rnd = random.Random(7); D = sorted((b - a) / max(1, m) for m, a, b in (both(rnd.choices(list(R.values()), k=len(R))) for _ in range(4000)))
        out['the same number by certainty'] = dict(accepted=n, wrong=other, error=round(other / n, 4), more=round((other - mine) / n, 4), range=[round(D[100], 4), round(D[3899], 4)]); print(f"the same number by certainty: {n} accepted, {other} wrong = {other / n:.2%}, {100 * (other - mine) / n:+.2f} points ({100 * D[100]:+.2f} to {100 * D[3899]:+.2f})")
    json.dump(dict(alpha=alpha, delta=delta, receipts=dict(dev=len({x['id'] for x in X['dev']}), held=len({x['id'] for x in X['held']})), figures=dict(dev=len(X['dev']), held=len(X['held'])), rules=out), open(Path(folder) / f'tier.{alpha}.json', 'w'))

if __name__ == '__main__':
    a = sys.argv
    if a[1] == 'tier': tier(a[2], *(float(x) for x in a[3:])); raise SystemExit
    read(a[2], a[3], int(a[4]) if len(a) > 4 else 0, int(a[5]) if len(a) > 5 else 24, a[6] if len(a) > 6 else '') if a[1] == 'read' else plain(a[2], a[3], int(a[4]) if len(a) > 4 else 24, a[5] if len(a) > 5 else '') if a[1] == 'plain' else score(a[2], '-v' in a, next((x for x in a[3:] if x != '-v' and not x.startswith('to=')), ''), next((x[3:] for x in a if x.startswith('to=')), None))
