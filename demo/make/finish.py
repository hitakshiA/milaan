"""Joins the two part files into ../key/pages.json, writes ../papers/manifest.json, then checks every box against the truth and against the ink. usage: finish.py [folder for overlay pictures]"""
import sys, json, numpy as np, cv2; from pathlib import Path
D = Path(__file__).resolve().parents[1]; K = D / 'key'; out = {}; bad = []
def picture(p):
    """the page picture a record points at"""
    f = D / 'papers' / p['file']
    if f.suffix != '.pdf': return cv2.imread(str(f))
    b = f.read_bytes(); i = 0; I = []
    while (i := b.find(b'\xff\xd8\xff', i)) >= 0: j = b.find(b'endstream', i); I.append(b[i:j]); i = j
    return cv2.imdecode(np.frombuffer(I[p['pdf_page'] - 1], np.uint8), 1)
for w in ('hand', 'print'): out.update(json.loads((K / f'pages_part_{w}.json').read_text()))
W = json.loads((D / 'perfect.json').read_text()); truth = {}; order = []; paper = {}
for q in W['projects']:
    for p in q['papers']:
        order += p['page_ids']; paper.update({i: p['id'] for i in p['page_ids']})
        for f in p['fields'].values(): truth[f['id']] = (f['text'], None)
        for r in p['rows']:
            for f in r['figures'].values(): truth[f['id']] = (f['text'], r['page_id'])
assert sorted(order) == sorted(out), 'pages missing or extra'
note = 'Drawn pages, not photos of real writing. Boxes are fractions of the picture named in file: box = x0, y0, x1, y1 around the tilted figure, quad = its four corners, flat_box = the same place on the flat page before the photo or scan.'
(K / 'pages.json').write_text(json.dumps(dict(note=note, pages={i: out[i] for i in order}), indent=1, sort_keys=False))
(D / 'papers' / 'manifest.json').write_text(json.dumps(dict(note='Invented papers. The handwritten ones are drawn, not photographed.', pages=[dict(page_id=i, paper_id=paper[i], file=out[i]['file'], pdf_page=out[i]['pdf_page']) for i in order]), indent=1))
seen = {}
for i in order:
    for k, f in out[i]['figures'].items():
        if k in seen: bad.append((k, 'boxed twice'))
        seen[k] = i
        if k not in truth: bad.append((k, 'not in perfect.json'))
        elif truth[k][0] != f['text'] or truth[k][1] not in (None, i): bad.append((k, 'text or page differs', truth[k], f['text'], i))
bad += [(k, 'no box') for k, v in truth.items() if k not in seen and v[0] is not None]
n = 0; low = []
for i in order:
    p = out[i]; I = picture(p); h, w = I.shape[:2]
    if (w, h) != (p['width'], p['height']): bad.append((i, 'picture size differs'))
    g = I.min(2).astype(np.float32); dark = cv2.medianBlur(I.min(2), 61).astype(np.float32) - g > 28; S = I.copy(); B = []
    for k, f in p['figures'].items():
        q = np.float32(f['quad']) * (w, h); x0, y0, x1, y1 = np.float32(f['box']) * (w, h, w, h); n += 1
        if min(f['box']) < 0 or max(f['box']) > 1 or x1 - x0 < 4 or y1 - y0 < 8: bad.append((k, 'odd box', f['box']))
        def m(dx, dy):
            z = np.int32(q + (dx, dy)); a, b = np.maximum(z.min(0), 0), z.max(0) + 1; c = dark[a[1]:b[1], a[0]:b[0]]
            if not c.size: return 0.
            k_ = cv2.fillPoly(np.zeros(c.shape, np.uint8), [z - a.astype(np.int32)], 1) > 0; return float(c[k_].mean()) if k_.any() else 0.
        a = m(0, 0); t = y1 - y0
        if a < .04 or a < 1.5 * min(m(0, -.8 * t), m(0, .8 * t)): low.append((k, f['text'], round(a, 3)))
        B.append((k, x0, y0, x1, y1)); cv2.polylines(S, [np.int32(q)], True, (0, 0, 255), 2, cv2.LINE_AA)
    for a in range(len(B)):
        for b in range(a):
            u, v = B[a], B[b]; ov = max(0, min(u[3], v[3]) - max(u[1], v[1])) * max(0, min(u[4], v[4]) - max(u[2], v[2])); s = min((z[3] - z[1]) * (z[4] - z[2]) for z in (u, v))
            if ov > .3 * s: bad.append((u[0], v[0], 'boxes overlap', round(ov / s, 2)))
    if len(sys.argv) > 1: cv2.imwrite(f'{sys.argv[1]}/box_{i}.jpg', cv2.resize(S, None, fx=.7, fy=.7, interpolation=cv2.INTER_AREA))
print('pages', len(order), 'figures with a box', n, 'of', sum(v[0] is not None for v in truth.values()), 'problems', len(bad), 'boxes with doubtful ink', len(low))
for b in (bad + low)[:25]: print('  ', b)
sys.exit(bool(bad))
