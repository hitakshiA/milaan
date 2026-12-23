"""Score Patram's strict answers against the keys. usage: score.py <samples_dir> <run.jsonl> [--misses]
right = same value; wrong = a different value given; flagged = UNCLEAR or a missing answer; invented = a value where the page has none."""
import json, pathlib, re, sys, collections
S, rows = pathlib.Path(sys.argv[1]), [json.loads(l) for l in open(sys.argv[2])]
def norm(a):
    a = re.sub(r'[*`_]', '', str(a)).strip().lower(); a = re.sub(r'^(rs\.?|inr|₹)\s*', '', a); a = re.sub(r'\s*/-$', '', a)
    n = re.sub(r'[\s,]', '', a)
    if re.fullmatch(r'\(?-?[\d]*\.?\d+\)?%?', n): return ('n', float(re.sub(r'[()%]', '', n)))
    return ('t', re.sub(r'[^a-z0-9.]', '', a).strip('.'))
def same(k, g):
    a, b = norm(k), norm(g)
    if a == b: return True
    if a[0] == 'n' or b[0] == 'n':   # allow a unit or label around the same number
        x = [float(v.replace(',', '')) for v in re.findall(r'\d[\d,]*\.?\d*', str(k)) if v.replace(',', '').strip('.')]; y = [float(v.replace(',', '')) for v in re.findall(r'\d[\d,]*\.?\d*', str(g)) if v.replace(',', '').strip('.')]
        return len(x) == 1 and x == y
    return a[0] == 't' and min(len(a[1]), len(b[1])) > 5 and (a[1] in b[1] or b[1] in a[1])
def main():
    ans = {(r['slug'], r['i']): r for r in rows if r['mode'] == 'strict'}; pages = {(r['slug'], r['page']): r.get('text', '') for r in rows if r['mode'] == 'page'}
    print(f"{'':38s} right wrong flagged | absent: ok invented | min_p right / wrong"); miss = []
    for d in sorted(S.glob('*/key.json')):
        slug, c, ps = d.parent.name, collections.Counter(), collections.defaultdict(list)
        for i, it in enumerate(json.loads(d.read_text())):
            r = ans[slug, i]; g = r.get('text', '').strip(); u = g.upper(); absent = 'NOT ON PAGE' in str(it['answer']).upper(); refuse = 'NOT ON PAGE' in u or 'UNCLEAR' in u or not g
            k = ('ok_absent' if refuse else 'invented') if absent else 'flagged' if refuse else 'right' if same(it['answer'], g) else 'wrong'
            c[k] += 1; ps[k].append(r.get('min_p') or 0)
            if k in ('wrong', 'invented', 'flagged'): miss.append((slug, it['page'], k, it['question'], it['answer'], g, r.get('min_p') or 0))
        m = lambda v: f'{sorted(v)[len(v)//2]:.2f}' if v else '-'; n = c['right'] + c['wrong'] + c['flagged']
        print(f"{slug:38s} {c['right']:2d}/{n} {c['wrong']:4d} {c['flagged']:6d}  |  {c['ok_absent']:6d} {c['invented']:6d}    |  {m(ps['right'])} / {m(ps['wrong'])}   {100*c['right']/n:.0f}%")
    if '--misses' in sys.argv:
        for x in miss: print(f'{x[0][:10]} {x[1][:34]:34s} {x[2]:8s} p={x[6]:.2f} KEY {str(x[4])[:45]!r} GOT {x[5][:60]!r}  Q {x[3][:110]}')
if __name__ == '__main__': main()
