"""Score proved / doubtful rows against the hand-checked key. usage: score_loose.py <reads.jsonl> <truth.json> [-v]"""
import json, sys, re, collections; from proof import *
T = {p['page']: p for p in json.load(open(sys.argv[2]))}; R = collections.defaultdict(list); V = '-v' in sys.argv
for l in open(sys.argv[1]): r = json.loads(l); R[r['page']].append(r)
def fac(row):
    f = []
    for k in ('number', 'length', 'breadth', 'depth'):
        v = row.get(k)
        if v in (None, '', '-'): continue
        m = re.fullmatch(r'\(?\s*(\d+(?:\.\d+)?)\s*\+\s*(\d+(?:\.\d+)?)\s*\)?\s*/\s*2', str(v)); f += [(float(m[1]) + float(m[2])) / 2] if m else [float(x) for x in re.findall(r'\d+(?:\.\d+)?', str(v))]
    return f
norm = lambda f, q: (tuple(sorted(round(float(x), 4) for x in f if float(x) != 1)), round(float(q), 4))
tot = collections.Counter(); per = []
for p, t in T.items():
    rs = R.get(p, []); tr = [x for x in t['rows'] if x.get('quantity') is not None and not x.get('struck_out')]; meas = [x for x in tr if len([v for v in fac(x) if v != 1]) >= 2]
    b = max((r for r in rs if r['kind'] == 'turn'), key=lambda r: r['score'], default=None)
    if b: b['chosen'] = True
    got, _ = page_rows(rs); ok = [x for x in got if x['ok'] and not x.get('once')]; doubt = [x for x in got if not x['ok'] or x.get('once')]
    tk = collections.Counter(norm(fac(x), x['quantity']) for x in meas); gk = collections.Counter(norm(x['f'], x['q']) for x in ok); hit = sum((tk & gk).values())
    extra = list((gk - tk).elements()); miss = list((tk - gk).elements())
    # rate lines and derived products that really are on the page
    rate = [(round(float(x['quantity']), 4), round(float(x['rate']), 4)) for x in t['rows'] if x.get('rate') and x.get('quantity')]
    vals = collections.Counter(round(float(v), 4) for x in t['rows'] for v in fac(x) + [x.get('quantity') or 0, x.get('rate') or 0, x.get('amount') or 0]) + collections.Counter(round(float(x['value']), 4) for x in t.get('totals', []) if isinstance(x.get('value'), (int, float)))
    truly = [e for e in extra if all(v in vals for v in e[0] + (e[1],))]; bad = [e for e in extra if e not in truly]
    qty_only = [e for e in bad if any(m[1] == e[1] for m in miss)]
    agree = [x for x in meas if x.get('arithmetic_agrees')]; dis = [x for x in meas if x.get('arithmetic_agrees') is False]
    dn = [set(round(float(v), 4) for v in (x['n'] if not x['ok'] else x['f'] + (x['q'],))) for x in doubt]; flagged = sum(any(len(set(k[0] + (k[1],)) & d) >= min(2, len(k[0])) for d in dn) for k in miss)
    c = {'rows': len(meas), 'closes': len(agree), 'right': hit, 'wrong': len(bad), 'wrong_dims_only': len(qty_only), 'other_true': len(truly), 'missed': len(miss), 'missed_but_flagged': flagged, 'doubt': len(doubt), 'turn_right': int(bool(b) and True), 'pages': 1, 'dis': len(dis), 'once': sum(bool(x.get('once')) for x in got), 'once_right': sum(norm(x['f'], x['q']) in tk for x in got if x.get('once'))}
    tot.update(c); per.append((p, t.get('difficulty'), c, b and b['turn'], t.get('turn_needed_degrees'), bad, miss))
for p, d, c, a, w, bad, miss in per: print(p[:18], 'hard', d, 'turn', a, '' if a == w else f'(key {w})', 'rows', c['rows'], 'right', c['right'], 'wrong', c['wrong'], 'missed', c['missed'], 'flagged', c['missed_but_flagged'], ('BAD ' + str(bad[:5])) if bad else '', ('MISS ' + str(miss[:4])) if V and miss else '')
print(dict(tot))
