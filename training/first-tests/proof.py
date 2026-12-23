"""Rows that prove themselves: number x length x breadth x depth must equal the quantity written beside it."""
import re, difflib, collections
from mbrows import clean, table_rows
N = r'\d+(?:\.\d+)?'
def lines_of(t):
    t = re.sub(r'<del>.*?</del>', ' ', t, flags=re.S); o = []
    for part in re.split(r'(<table.*?(?:</table>|$))', t, flags=re.S):
        o += [' | '.join(c) for c in table_rows(part)] if part.startswith('<table') else [clean(l) for l in re.sub(r'<br/?>', '\n', part).splitlines() if l.strip()]
    return o
def norm_text(s, plus='avg'):
    s = re.sub(r'(\d),(?=\d{2,3}(?!\d))', r'\1', s); s = re.sub(r'\\times', ' x ', s); s = re.sub(r'(?<=[\d)])\s*[xX×*]\s*(?=[|\s]*[\d.(])', ' x ', s)
    s = re.sub(r'(?<![\d])\.(?=\d)', '0.', re.sub(r'(\d)\s*[·]\s*(\d)', r'\1.\2', s)); half = r'(?:\\d?frac\{1\}\{2\}|1/2|½)'
    s = re.sub(r'\\d?frac\{\s*\(?\s*(\d+\.\d+)\s*\+\s*(\d+\.\d+)\s*\)?\s*\}\s*\{\s*2\s*\}', r'\1 + \2', s); s = re.sub(rf'(\d+\.\d+)\s*{half}\s*(\d+\.\d+)', r'\1 + \2', s)      # widths written as an average of two
    def two(m): x, y = float(m[1]), float(m[2]); return f' {(x + y) / 2 if plus == "avg" else x + y:.4f}'.rstrip('0').rstrip('.') + ' '
    return re.sub(rf'\(?\s*(\d+\.\d+)\s*\+\s*(\d+\.\d+)\s*\)?\s*(?:/\s*2(?!\d)|{half})?', two, s)
def numbers(s): return re.findall(N, norm_text(s))
def dec(x): return len(x.split('.')[1]) if '.' in x else 0
def closes(f, q):
    p = 1.
    for x in f: p *= float(x)
    if dec(q) == 0: return abs(p - float(q)) < .011                                   # a whole-number quantity must be exact, not "about right"
    u = 10 ** -dec(q); return abs(p - float(q)) <= .55 * u + 1e-9 or 0 <= p - float(q) < u - 1e-9      # rounded, or cut off
def products(s, full=False):
    """Runs of numbers in a line that close as factors = quantity. Needs two real factors, so 1 x 5 = 5 proves nothing.
    With full=True also returns runs that close only when a number joined by x is left out (the book did not multiply by it)."""
    out, left = [], []
    for plus in ('avg', 'sum') if '+' in s or 'frac' in s else ('avg',):
        t = norm_text(s, plus); M = list(re.finditer(N, t)); n = [m[0] for m in M]; i = used = 0
        while i < len(n):
            for k in (6, 5, 4, 3, 2):
                f = n[i:i + k]
                if len(f) < k or i + k >= len(n): continue
                q = n[i + k]; real = [x for x in f if float(x) != 1.]
                if float(q) <= 0 or 0. in map(float, f) or len(real) < 2 or sum(dec(x) > 0 for x in f + [q]) < 2 or not closes(f, q): continue
                if any('=' in t[M[h].end():M[h + 1].start()] for h in range(i, i + k - 1)): continue      # factors stand on one side of the = sign
                if i > used and '.' in n[i - 1]: continue                              # may not skip a decimal written just before
                skip = [n[j] for j in range(used, i) if float(n[j]) != 1. and all(' x ' in t[M[h].end():M[h + 1].start()] or t[M[h].end():M[h + 1].start()].strip() in ('x', 'x |') for h in range(j, i))]
                (left if skip else out).append((tuple(f), q, tuple(skip)) if skip else (tuple(f), q)); i += k; used = i + 1; break
            i += 1
        if out: break
    return (out, left) if full else out
def rowish(s):
    n = numbers(s); return len(n) >= 3 and sum('.' in x for x in n) >= 2
def rows(t):
    """One read-out -> ordered rows: proved ones as (factors, quantity), the rest as raw numbers."""
    o = []
    for l in lines_of(t):
        p, left = products(l, True)
        if left and not p: o.append({'ok': False, 'n': [x for f, q, sk in left[:1] for x in sk + f + (q,)], 'line': l, 'left_out': left[0][2]})
        elif p: o += [{'ok': True, 'f': f, 'q': q, 'line': l} for f, q in p]
        elif rowish(l): o.append({'ok': False, 'n': numbers(l), 'line': l})
    return o
def key(r): return tuple(round(float(x), 4) for x in (r['f'] if r['ok'] else r['n'][:-1])) + (round(float(r['q'] if r['ok'] else r['n'][-1]), 4),)
def like(x, y):
    a, b = (collections.Counter(v for v in key(r) if v != 1) for r in (x, y)); return sum((a & b).values()) / max(sum(a.values()), sum(b.values()), 1)
def prod(k):
    p = 1.
    for x in k[:-1]: p *= x
    return p
def page_rows(reads):
    """All readings of a page -> one list of rows, whatever order or page side they were read in.
    A row is counted as often as one single reading shows it. Two look-alike rows that never appear together in any reading are one row read two ways."""
    R = []
    for r in reads:
        if r['kind'] == 'turn' and not r.get('chosen'): continue
        rs = rows(r['text']); y0, y1 = (r['box'][1], r['box'][3]) if 'box' in r else (0, None)
        for i, x in enumerate(rs): x['y'] = y0 + (i + .5) / len(rs) * (y1 - y0) if y1 else None
        R.append(rs)
    cnt, seen, ex, ys = collections.Counter(), collections.Counter(), {}, collections.defaultdict(list); inside = [collections.Counter(key(x) for x in rs if x['ok']) for rs in R]
    for c, rs in zip(inside, R):
        for k, n in c.items(): cnt[k] = max(cnt[k], n); seen[k] += 1
        for x in rs:
            if x['ok']: ex.setdefault(key(x), x); ys[key(x)] += [x['y']] if x['y'] else []
    same = lambda a, b: like(ex[a], ex[b]) >= .6 or (a[-1] == b[-1] and abs(prod(a) - prod(b)) < 1e-6)
    good = []
    for k, _ in sorted(seen.items(), key=lambda t: (-t[1], -len(t[0]))):
        if not any(same(k, g) and not any(c[k] and c[g] for c in inside) for g in good): good.append(k)
    out = [{**ex[k], 'seen': seen[k], 'once': seen[k] < 2, 'y': sum(ys[k]) / len(ys[k]) if ys[k] else 0} for k in good for _ in range(cnt[k])]
    doubt = []
    for c, rs in zip(inside, R):
        for x in rs:
            if x['ok'] or any(like(x, ex[g]) >= .5 and not c[g] for g in good): continue
            d = next((d for d in doubt if like(d[0], x) >= .5), None)
            if d: d.append(x)
            else: doubt.append([x])
    for d in doubt:
        c = collections.Counter(tuple(x['n']) for x in d); n, m = c.most_common(1)[0]; x = next(x for x in d if tuple(x['n']) == n); out.append({**x, 'seen': m, 'of': len(d), 'y': x['y'] or 0})
    return sorted(out, key=lambda x: x['y']), R
def big_numbers(reads): 
    c = collections.Counter()
    for r in reads: c.update({x for l in lines_of(r['text']) for x in numbers(l)})
    return c
