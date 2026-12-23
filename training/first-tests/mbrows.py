"""Turn Patram's strip read-outs into measurement rows, combine several readings of the same row, and let the page's own arithmetic decide.
Statuses: proved (readings agree AND the page total closes), agreed (readings agree, no total to prove it), fixed (one doubtful row settled by the total), review (a person must look)."""
import collections, html, itertools, re
D = r'\d+\.\d+'
def clean(c):
    c = re.sub(r'<del>.*?</del>', ' ', c, flags=re.S); c = html.unescape(re.sub(r'<sup>(.*?)</sup>', r' \1 ', c)); c = re.sub(r'<[^>]+>', ' ', c)
    return re.sub(r'\s+', ' ', re.sub(r'(\d)\s*\.\s*(\d)', r'\1.\2', c)).strip()
def table_rows(t):
    fix = lambda c: [re.sub(r'^(\d{1,3})[.)]$', r'\1', x) for x in re.sub(r'(?<!\d)(\d{1,2}\.\d)\s*\|\s*(\d)(?=\s|$|\|)(?!\s*\|\s*\d)', r'\1\2', ' | '.join(c)).split(' | ')]
    r = [fix([clean(c) for c in re.findall(r'<t[dh][^>]*>(.*?)</t[dh]>', tr, flags=re.S)]) for tr in re.findall(r'<tr[^>]*>(.*?)(?:</tr>|$)', t, flags=re.S)]
    return r + [[clean(c) for c in l.strip().strip('|').split('|')] for l in t.splitlines() if l.strip().startswith('|')]
def nums(s):
    """Numbers of 100 or more in a totals line, undoing a stray dot: 25.8.79 can only be 258.79."""
    o = [x for x in re.findall(r'\d[\d.,]*\d', s)]; r = []
    for x in o:
        x = x.replace(',', ''); p = x.split('.')
        if len(p) > 2 and len(p[-1]) == 2: x = ''.join(p[:-1]) + '.' + p[-1]
        if re.fullmatch(r'\d{2,}\.\d{2}', x) and float(x) >= 100: r.append(x)
    return r
def parse(t):
    """One strip's text -> {serial: {'len','qty','id','inv'}} and the totals written above the first row and below the last."""
    rows, tot, seen = {}, {}, False; cells = table_rows(t)
    lines = [('T', l) for l in t.splitlines() if re.search(r'forward', l, re.I) and '<t' not in l]
    for c in cells:
        c = [x for x in c if x]
        k = next((i for i, x in enumerate(c[:2]) if re.fullmatch(r'\d{1,3}', x) and not (i == 0 and len(c) > 1 and x == '1' and re.fullmatch(r'\d{2,3}', c[1]))), None)
        rest = c[k + 1:] if k is not None else []; s = ' | '.join(rest); small = [x for x in re.findall(D, s) if 1 < float(x) < 100]
        if k is None or not small:
            w = ' | '.join(c); n = nums(w)
            if n and not re.search(r'\d{4,6}\s*/', w): tot.setdefault('cf' if seen else 'bf', []).append(n[-1])
            continue
        head = s.split(small[0])[0]; ids = re.findall(r'(?<![\d.])\w{0,5}\d{4,6}(?![\d.])', head); seen = True
        rows[int(c[k])] = {'len': small[0], 'qty': small[-1] if len(small) > 1 else None, 'id': ids[-1] if ids else None, 'inv': ids[0] if len(ids) > 1 else 'ditto' if len(ids) == 1 else None}
    for _, l in lines:
        if nums(l): tot.setdefault('cf', []).append(nums(l)[-1])
    return rows, tot
def combine(texts):
    votes, tot = collections.defaultdict(lambda: collections.defaultdict(collections.Counter)), collections.defaultdict(collections.Counter)
    for t in texts:
        rows, tt = parse(t)
        for n, r in rows.items():
            for k, v in r.items():
                if v: votes[n]['len' if k == 'qty' else k][v] += 1
        for k, v in tt.items(): tot[k].update(v)
    return votes, tot
def settle(votes, tot, first=None, last=None):
    """Pick a value per row, then test against carried-forward minus brought-forward."""
    ns = sorted(n for n in votes if (first is None or n >= first) and (last is None or n <= last)); out = {}
    for n in ns:
        c = votes[n]['len'].most_common(); i = votes[n]['id'].most_common()
        out[n] = {'len': c[0][0] if c else None, 'alts': [x for x, _ in c[1:4]], 'sure': bool(c) and c[0][1] >= 2 and (len(c) == 1 or c[0][1] >= 3 * c[1][1]), 'id': i[0][0] if i else None, 'id_sure': bool(i) and i[0][1] >= 2 and (len(i) == 1 or i[0][1] >= 3 * i[1][1]), 'n': sum(votes[n]['len'].values())}
    base = round(sum(float(r['len'] or 0) for r in out.values()), 2); found = None
    for (cf, a), (bf, b) in itertools.product(tot['cf'].most_common(4), tot['bf'].most_common(4) or [('0', 0)]):
        need = round(float(cf) - float(bf), 2)
        if abs(need - base) < .005: found = (bf, cf, {}); break
        # change as few doubtful rows as possible
        doubt = [(n, x) for n, r in out.items() if not r['sure'] for x in r['alts']]
        for k in (1, 2):
            for pick in itertools.combinations(doubt, k):
                if len({n for n, _ in pick}) == k and abs(base + sum(float(x) - float(out[n]['len']) for n, x in pick) - need) < .005: found = (bf, cf, dict(pick)); break
            if found: break
        if found: break
    for n, r in out.items():
        if found and n in found[2]: r['len'] = found[2][n]; r['status'] = 'fixed'
        else: r['status'] = 'proved' if found else 'agreed' if r['sure'] else 'review'
    return out, base, found
