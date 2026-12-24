"""Made-up WHOLE measurement-book pages with a box round everything: written rows, each figure, totals, carried figures, rates, amounts, ticks, strike-outs, stamps, signatures.
Two uses: (1) teach a small finder (RF-DETR) where things are, so the reader can be given one box at a time; (2) a stress test with exact truth: sums are right except where a clerk's slip was planted, and every slip is written down.
usage: gen_page.py outdir n seed split(train|val) [workers]      -> images, boxes.json (COCO), truth.jsonl"""
import sys, json, os, time, numpy as np, cv2; import gen as G; from gen_free import PL, line; from PIL import Image, ImageDraw, ImageFont
from decimal import Decimal as Dc, ROUND_HALF_UP, ROUND_DOWN
CLS = ['row', 'number', 'length', 'breadth', 'depth', 'quantity', 'total', 'carry', 'rate', 'amount', 'pipe_no', 'tick', 'struck_out', 'stamp', 'signature', 'table']
def rnd(q, dp, cut): return q.quantize(Dc(1).scaleb(-dp), rounding=ROUND_DOWN if cut else ROUND_HALF_UP)
def swap(r, t):      # one digit written wrong
    j = int(r.choice([i for i, c in enumerate(t) if c.isdigit()])); d = str(r.integers(0, 10))
    while d == t[j]: d = str(r.integers(0, 10))
    return t[:j] + d + t[j + 1:]
def book_rows(r, n):
    """n written lines: rows that multiply out, totals that add up, and now and then a clerk's slip (recorded). -> [{'kind', 'cells': {column: text}, 'slip'}]"""
    R = []; it = int(r.integers(1, 20)); cut = r.random() < .15; pipe = r.random() < .22; carry = None
    if r.random() < .45: carry = Dc(str(G.num(r, 'total'))); R.append({'kind': 'bf', 'cells': {'desc': str(r.choice(['Brought forward', 'B/F', 'B.F. from page ' + str(r.integers(2, 90)), 'Quantity Brought Forward'])), 'carry': str(carry)}})
    while len(R) < n:
        u = str(r.choice(['cum', 'Cum', 'Sqm', 'sqm', 'Rmt', 'Rmt', 'Nos', 'm3', 'm2'])); dp = 3 if r.random() < .22 else 2; tot = carry or Dc(0); had = carry is not None; carry = None; habit = None
        if not pipe or not R:
            for i in range(int(r.integers(1, 4))): R.append({'kind': 'text', 'cells': {**({'date': f"{it}{r.choice([')', '.', ''])}"} if i == 0 else {}), 'desc': line(r)}})
        it += 1; dm = 1 if pipe else int(r.choice([1, 2, 3], p=[.2, .3, .5])); w0 = f'{r.uniform(.3, 6):.2f}'; h0 = f'{r.uniform(.05, .9):.{3 if r.random() < .3 else 2}f}'; same = r.random() < .6; ser = int(r.integers(1, 90))
        if r.random() < .05 and dm > 1: habit = (2 if dm > 2 else 1, r.choice(['0.10', '0.15', '1.00', '0.60']))      # the same wrong size used on every row
        for i in range(int(r.integers(3, 16)) if pipe else int(r.integers(1, 9))):
            no = int(r.choice([1, 1, 1, 2, 2, 4, int(r.integers(3, 60))])) if not pipe else 1; ns = str(no); L = f'{r.uniform(.5, 80) if not pipe else r.uniform(5, 12.5):.{int(r.choice([1, 2, 2, 2]))}f}'; B = w0 if same else f'{r.uniform(.3, 6):.2f}'; D = h0 if same else f'{r.uniform(.05, 2.5):.2f}'; bv = Dc(B); F = [Dc(no), Dc(L)]
            if r.random() < .06 and not pipe: a = int(r.integers(1, 5)); ns = f'{a}x{no}'; F[0] = Dc(a * no)
            if dm > 1 and r.random() < .07: b2 = f'{r.uniform(.3, 6):.2f}'; bv = (Dc(B) + Dc(b2)) / 2; B = f'({B}+{b2})/2'
            if dm > 1: F.append(bv)
            if dm > 2: F.append(Dc(D))
            z = r.random(); slip = None; use = list(F)
            if habit: use[habit[0] + 1] = Dc(str(habit[1])); slip = 'page_habit'
            elif z < .012 and len(F) > 2: j = int(r.integers(1, len(F))); use[j] = Dc(1); slip = 'left_out'
            elif z < .03 and len(R) > 3 and len(F) > 2: use[1] = Dc(f'{r.uniform(.5, 30):.2f}'); slip = 'wrong_factor'
            q = rnd(np.prod(use), dp, cut); t = f'{q:.{dp}f}'
            if .03 < z < .045: t = swap(r, t); slip = 'result_digit'
            if slip and Dc(t) == rnd(np.prod(F), dp, cut): slip = None
            c = {'number': ns, 'length': L, 'quantity': t}
            if dm > 1: c['breadth'] = B
            if dm > 2: c['depth'] = D
            if pipe: c['date'] = str(ser + i) + '.'; c['desc'] = f"{G.nzid(r, 5)} {G.num(r, 'date')} / "; c['pipe_no'] = G.num(r, 'id')
            else: c['desc'] = str(r.choice(PL)) if r.random() < .5 else ''
            if r.random() < .25: c['unit'] = u
            struck = r.random() < .02; R.append({'kind': 'meas', 'cells': c, 'slip': slip, 'struck': struck, 'should_be': str(rnd(np.prod(F), dp, cut)) if slip else None}); tot += 0 if struck else Dc(t); had = True
            if len(R) >= n - 1: break
        if not had: continue
        z = r.random(); slip = None; T = tot
        if z < .05: T = Dc(swap(r, f'{tot:.{dp}f}')); slip = 'total_digit'
        elif z < .09:
            last = [x for x in R if x['kind'] == 'meas' and not x['struck']][-1:]
            if last: T = tot - Dc(last[0]['cells']['quantity']); slip = 'row_missing'
        end = len(R) >= n - 1; word = ('Carried forward', 'C/F', 'Quantity Carried Forward', 'C.F. to page ' + str(r.integers(2, 99))) if end and r.random() < .5 else ('Total', 'Total', 'Total Qty', 'Total Quantity', ''); word = str(r.choice(word)); k = 'cf' if 'C' in word else 'total'
        R.append({'kind': k, 'cells': {'desc' if r.random() < .4 or k == 'cf' else 'depth_word': word, 'carry' if k == 'cf' else 'total': f'{T:.{dp}f}', 'unit': u if r.random() < .6 else ''}, 'slip': slip, 'should_be': f'{tot:.{dp}f}' if slip else None, 'line': r.random() < .6})
        if k == 'total' and r.random() < .6 and len(R) < n - 1:
            rate = Dc(f'{r.uniform(20, 9000):.2f}') if r.random() < .75 else Dc(int(r.integers(20, 9000))); am = (T * rate).quantize(Dc(1) if r.random() < .5 else Dc('.01'), rounding=ROUND_HALF_UP); ta = f'{am}' + ('' if '.' in str(am) else str(r.choice(['=00', '.00', '/-', '']))); slip = None
            if r.random() < .04: ta = swap(r, ta); slip = 'amount_digit'
            R.append({'kind': 'rate', 'cells': {'rate': f'{rate}', 'rate_word': str(r.choice(['@ Rs', '@', 'Rate', '@ Rs.'])), 'unit': '/' + u, 'amount': ta}, 'slip': slip, 'should_be': str(am) if slip else None, 'line': r.random() < .5})
    return R[:n], cut
def layout(r, free):
    if free: w = [('date', .055), ('desc', r.uniform(.24, .36)), ('number', .06), ('length', .085), ('breadth', .085), ('depth', .075), ('quantity', .125), ('ref', r.uniform(.09, .15))]
    else: w = [('date', .055), ('desc', r.uniform(.28, .4)), ('number', .055), ('length', r.uniform(.09, .12))] + ([('breadth', .085), ('depth', .085)]) + [('quantity', r.uniform(.11, .15)), ('ref', r.uniform(.05, .1))]
    s = sum(a for _, a in w); return [(k, a / s) for k, a in w]
HD = {'date': ['Date', 'Sr. No.', 'S.No', 'Item No.'], 'desc': ['Full description, etc., of work', 'Particulars of Work', 'Particulars', 'Description'], 'number': ['Number', 'No.', 'Nos'], 'length': ['Length', 'L'], 'breadth': ['Breadth', 'B', 'Width'], 'depth': ['Depth', 'D', 'Height', 'H'], 'quantity': ['Contents', 'Quantity', 'Qty'], 'ref': ['Reference to last Measurement', 'Remarks', 'Unit', 'Total']}
def page(seed):
    r = np.random.default_rng(seed); free = r.random() < .6; W = int(r.uniform(1250, 1900)); gap = r.uniform(34, 60) * W / 1500; n = int(r.integers(9, 21)) if free else int(r.integers(14, 32)); head = int(r.uniform(.10, .2) * W) if r.random() < .8 else int(r.uniform(.03, .06) * W); hh = int(gap * r.uniform(1.4, 2.4)); H = int(head + hh + (n + 1.6) * gap + r.uniform(.3, 5) * gap)
    m0, m1 = r.uniform(.0, .06) * W, r.uniform(.94, 1.) * W; C = layout(r, free); X = m0 + np.cumsum([0] + [a for _, a in C]) * (m1 - m0); col = {k: (X[i], X[i + 1]) for i, (k, _) in enumerate(C)}; top = head + hh
    INK = np.zeros((H, W), np.float32); RED = np.zeros((H, W), np.float32); RUL = np.zeros((H, W), np.float32); ST = np.zeros((H, W), np.float32); BX = []; pen = G.Pen(r, gap * r.uniform(.3, .52)); pen.sw = max(1.4, pen.sw); pen.fn = G.ImageFont.truetype(G.FD + str(r.choice(G.HAND)) + '.ttf', pen.fz); pf = str(r.choice(G.PRINT))
    def pr(t, x, y, z, cen=False, bold=1, L=RUL):
        f = ImageFont.truetype(G.FD + pf + '.ttf', max(9, int(z))); b = f.getbbox(t)
        if b[2] < 1: return 0
        im = Image.new('L', (b[2] + 4, b[3] + 4), 0); ImageDraw.Draw(im).text((0, 0), t, font=f, fill=255); G.paste(L, np.asarray(im, np.float32) / 255 * bold, x - b[2] / 2 if cen else x, y); return b[2]
    if head > .08 * W:
        z = .017 * W; pr(str(r.choice(['MEASUREMENT BOOK', 'M. A. R. 57 (Rule 116)', 'Measurement Book', 'FORM M.B.', 'MEASUREMENT SHEET'])), W * .5, head * .08, z * 1.4, True); no = str(r.integers(1000, 999999)); (pr('No. B', W * .72, head * .16, z * 1.2), pr(no, W * .8, head * .14, z * 1.4, L=ST)) if r.random() < .7 else None
        for i, t in enumerate(['Serial No. ................................', 'Name of work ............................................................ From .................... To ....................', 'Name of Contractor or nature of Agency ..............................................................................', 'Date of commencement of work ........................................................'][:int(r.integers(0, 5))]): pr(t, X[0] + 10, head * (.28 + .18 * i), z * .95)
    lw = max(1, int(r.uniform(1, 2.6))); bot = H - int(r.uniform(.2, 1.2) * gap)
    for i, x in enumerate(X):
        if r.random() < .985: cv2.line(RUL, (int(x), head), (int(x + r.normal(0, 2)), bot), 1., lw, cv2.LINE_AA)
    for y in [head, top] + ([top - .3 * hh] if free else []): cv2.line(RUL, (int(X[0]), int(y)), (int(X[-1]), int(y + r.normal(0, 1.5))), 1., lw, cv2.LINE_AA)
    if not free: [cv2.line(RUL, (int(X[0]), int(top + i * gap)), (int(X[-1]), int(top + i * gap + r.normal(0, 1.5))), 1., lw, cv2.LINE_AA) for i in range(1, int((bot - top) / gap) + 1)]
    for k, (a, b) in col.items():
        t = str(r.choice(HD[k])); z = min(.42 * gap, .3 * hh)
        while len(t) * z * .55 > .95 * (b - a) and z > 9: z *= .9
        pr(t, (a + b) / 2, head + .12 * hh, z, True)
    BX.append(('table', X[0], head, X[-1], bot)); R, cut = book_rows(r, n); ph = r.uniform(-.02, .06) if r.random() < .3 else r.uniform(.08, .3); slope = r.normal(0, .003) if free else 0; TR = []; two = r.random() < .5
    def width(t): s = r.bit_generator.state; tmp = np.zeros((int(pen.h * 3), int(pen.h * (len(t) * 1.7 + 4))), np.float32); e, _ = pen.draw(tmp, t, pen.h * .5, pen.h * 2); r.bit_generator.state = s; return e - pen.h * .5
    def put(t, a, b, y, al, cls=None):
        """write t between a and b; -> box of the ink"""
        if not t: return None
        if t[0] == '(' and t.endswith(')/2') and r.random() < .75:      # an average, written as a small fraction: 6.40+6.20 over 2
            h0 = pen.h; pen.h = max(8, h0 * .72); up = put(t[1:-3], a - .1 * (b - a), b + .1 * (b - a), y - .3 * gap, al)
            if up is None: pen.h = h0; return None
            ym = up[3] + .05 * gap; cv2.line(INK, (int(up[0]), int(ym)), (int(up[2]), int(ym + r.normal(0, 2))), .9, max(1, int(pen.sw * .8)), cv2.LINE_AA); lo = put('2', (up[0] + up[2]) / 2 - pen.h * .4, (up[0] + up[2]) / 2 + pen.h, ym + .08 * gap + pen.h, 0); pen.h = h0; z = (up[0], up[1], up[2], max(up[3], lo[3] if lo else 0))
            if cls: BX.append((cls, *z))
            return z
        h0 = pen.h; q = (b - a) / max(1, width(t))
        if q < 1: pen.h = max(8, pen.h * q * .97)
        w = width(t); x = a + (max(0, b - a - w) * al); x0 = x; y = y + slope * (x - X[0]); P = []
        for tok in t.split(' ') if any(c.isalpha() for c in t) else [t]:
            if tok: keep = pen.wordfont; pen.wordfont = keep or (not all(c.isalnum() or c in '.-/,+:()=' for c in tok)); e, B = pen.draw(INK, tok, x, y); pen.wordfont = keep; P += B; x = e + pen.h * .35
        pen.h = h0
        if not P: return None
        P = np.array([p[1:] for p in P], float); bx = (P[:, 0].min() - 2, P[:, 1].min() - 2, P[:, 2].max() + 2, P[:, 3].max() + 2)
        if cls: BX.append((cls, *bx))
        return bx
    for i, o in enumerate(R):
        y = top + (i + 1) * gap - ph * gap + r.normal(0, .03 * gap); c = o['cells']; al = r.uniform(.2, .8); bb = {}; k = o['kind']; dx = {q: (col[q][0] + 4, col[q][1] - 4) for q in col}
        if c.get('date'): put(c['date'], *dx['date'], y, .3)
        if k == 'text': put(c['desc'], dx['desc'][0], dx['length'][1] if r.random() < .5 else dx['desc'][1], y, .05)
        elif k == 'meas':
            if 'pipe_no' in c: a, b = dx['desc']; m = a + (b - a) * r.uniform(.6, .68); put(c['desc'].strip(), a, m, y, .1); bb['pipe_no'] = put(c['pipe_no'], m + 4, b, y, .2, 'pipe_no')
            elif c['desc']: put(c['desc'], *dx['desc'], y, r.choice([.05, .9]))
            for q in ('number', 'length', 'breadth', 'depth', 'quantity'):
                if q in c: a, b = dx[q]; j = r.normal(0, .05) * (b - a); bb[q] = put(c[q], a + j, b + j + (.1 * (b - a) if q == 'quantity' and free else 0), y, al if q != 'quantity' else r.uniform(.1, .5), q)
                elif r.random() < .5 and not pen.st: put('-', *dx[q], y, .5)
            if c.get('unit'): put(c['unit'], *dx['ref'], y, .05)
            v = [z for z in bb.values() if z]; BX.append(('row', min(z[0] for z in v), min(z[1] for z in v) - 2, max(z[2] for z in v), max(z[3] for z in v) + 2))
            if o['struck']: a = min(z[0] for z in v); b = max(z[2] for z in v); ym = np.mean([(z[1] + z[3]) / 2 for z in v]); BX.append(('struck_out', a, min(z[1] for z in v), b, max(z[3] for z in v))); [cv2.line(INK, (int(a - 6), int(ym + d)), (int(b + 6), int(ym + d + r.normal(0, 4))), .95, max(1, int(pen.sw)), cv2.LINE_AA) for d in ((0,) if r.random() < .6 else (-4, 5))]
        elif k in ('bf', 'cf', 'total'):
            q = 'carry' if k != 'total' else 'total'; w = c.get('desc') or c.get('depth_word'); (put(w, col['desc'][0] + (.35 if k == 'total' else .1) * (col['desc'][1] - col['desc'][0]), dx['depth'][1], y, .4) if c.get('desc') else put(w, dx['breadth'][0], dx['depth'][1], y, .6)) if w else None; bb[q] = put(c[q], dx['quantity'][0], dx['quantity'][1] + (.25 * (col['ref'][1] - col['ref'][0]) if free else 0), y, r.uniform(.05, .5), q); u = c.get('unit') and put(c['unit'], *dx['ref'], y, .1)
        else:
            a = col['desc'][0] + r.uniform(.2, .6) * (col['desc'][1] - col['desc'][0]); w = put(c['rate_word'], a, a + pen.h * 3, y, 0); a = (w[2] if w else a) + .3 * pen.h; bb['rate'] = put(c['rate'], a, a + pen.h * 5, y, 0, 'rate'); a = bb['rate'][2] + 2 if bb['rate'] else a; put(c['unit'], a, a + pen.h * 3, y, 0); s = 'ref' if r.random() < .5 and free else 'quantity'; bb['amount'] = put(c['amount'], dx[s][0], dx[s][1] + (0 if s == 'ref' else .5 * (col['ref'][1] - col['ref'][0])), y, .1, 'amount')
        if o.get('line') and k != 'meas':
            z = bb.get('total') or bb.get('carry') or bb.get('amount')
            if z: [cv2.line(INK, (int(z[0] - 4), int(yy)), (int(z[2] + 6), int(yy + r.normal(0, 2))), .9, max(1, int(pen.sw * .8)), cv2.LINE_AA) for yy in ((z[1] - 3, z[3] + 3) if r.random() < .5 else (z[3] + 3,))]
        TR.append({**{q: o.get(q) for q in ('kind', 'slip', 'should_be', 'struck')}, 'cells': c, 'boxes': {q: z for q, z in bb.items() if z}})
    # the checker: ticks beside or over figures, sometimes a note in red
    def tick(L, x, y, s, t):
        P = [(x, y), (x + .28 * s, y + .35 * s), (x + 1.05 * s, y - .6 * s)] if r.random() < .55 else [(x, y + .4 * s), (x + .8 * s, y - .5 * s)]; cv2.polylines(L, [np.int32(P)], False, .9, t, cv2.LINE_AA); P = np.array(P); BX.append(('tick', P[:, 0].min() - 2, P[:, 1].min() - 2, P[:, 0].max() + 2, P[:, 1].max() + 2))
    if r.random() < .75:
        kinds = [q for q in ('quantity', 'length', 'breadth', 'depth', 'number', 'pipe_no', 'total', 'amount') if r.random() < .4] or ['quantity']; pt = r.uniform(.4, .98); off = r.uniform(.4, 1.25)
        for o in TR:
            for q, z in o['boxes'].items():
                if q in kinds and r.random() < pt: s = pen.h * r.uniform(.6, 1.2); tick(RED, z[0] + off * (z[2] - z[0]) + r.normal(0, .15 * pen.h), (z[1] + z[3]) / 2 + r.normal(0, .15 * pen.h), s, max(1, int(pen.sw * r.uniform(.7, 1.2))))
    def stamp():
        w, h = int(r.uniform(.12, .24) * W), int(r.uniform(.03, .07) * W); S = np.zeros((h * 3, w * 2), np.float32); T = r.choice(['Assistant Engineer', 'Executive Engineer', 'CHECKED', 'Junior Engineer', 'A.E.E.', 'VERIFIED', 'Sub Division No. 2', 'RECORDED', 'Municipal Corporation', 'PAID'], 3, replace=False); cx, cy = w, h * 1.5
        if r.random() < .35: cv2.ellipse(S, (int(cx), int(cy)), (w // 2, int(h * 1.1)), 0, 0, 360, .9, max(2, h // 18), cv2.LINE_AA)
        elif r.random() < .4: cv2.rectangle(S, (int(cx - w / 2), int(cy - h * .8)), (int(cx + w / 2), int(cy + h * .8)), .9, max(2, h // 18))
        for i in range(int(r.integers(1, 4))): pr(str(T[i]), cx, cy - h * .7 + i * h * .5, h * .42, True, L=S)
        M = cv2.getRotationMatrix2D((cx, cy), r.normal(0, 9), 1); S = cv2.warpAffine(S, M, (S.shape[1], S.shape[0])) * np.clip(.75 + G.noise(r, S.shape[0], S.shape[1], 9, .25), .1, 1); yy, xx = np.nonzero(S > .2)
        if len(yy): x0, y0 = r.uniform(.05, .8) * W, r.uniform(.25, .92) * H; S = S[yy.min():yy.max() + 1, xx.min():xx.max() + 1]; x0 = min(x0, W - S.shape[1] - 2); y0 = min(y0, H - S.shape[0] - 2); G.paste(ST, S, x0, y0); BX.append(('stamp', x0, y0, x0 + S.shape[1], y0 + S.shape[0]))
    for _ in range(int(r.choice([0, 1, 2], p=[.55, .32, .13]))): stamp()
    for _ in range(int(r.choice([0, 1, 2], p=[.5, .35, .15]))):      # a signature: one quick looping line and an underline
        s = r.uniform(1.6, 3.6) * gap; k = int(r.integers(6, 12)); t = np.linspace(0, 1, 90); f = r.uniform(.6, 1.6, 4); x = s * (t + .13 * np.sin(6.28 * k * t * f[0] + f[1])); y = s * .22 * (np.sin(6.28 * k * t + f[2]) * (1 - .6 * t) + .5 * np.sin(6.28 * 2.3 * t * f[3])); x0 = r.uniform(.05, .8) * W; y0 = r.uniform(.6, .97) * H; P = np.stack([x0 + x, y0 + y], 1); P = P[(P[:, 0] < W - 3) & (P[:, 1] < H - 3)]
        if len(P) > 40: cv2.polylines(INK if r.random() < .6 else RED, [np.int32(P)], False, .95, max(1, int(pen.sw)), cv2.LINE_AA); BX.append(('signature', P[:, 0].min(), P[:, 1].min(), P[:, 0].max(), P[:, 1].max()))
    # colours
    tint = np.array([r.uniform(190, 252), r.uniform(222, 254), r.uniform(205, 254)], np.float32); I = np.ones((H, W, 3), np.float32) * tint + (G.noise(r, H, W, int(r.uniform(60, 300)), r.uniform(0, 6)) + G.noise(r, H, W, 3, r.uniform(0, 3)))[..., None]; lc = float(r.choice([30, 60, 100])); I = I * (1 - .85 * RUL[..., None]) + lc * .85 * RUL[..., None]
    if r.random() < .3: I = I * (1 - r.uniform(.04, .15) * np.fliplr(np.roll(INK, 60, 0))[..., None])
    rc = np.array([[40, 40, 215], [60, 160, 40], [150, 150, 20], [200, 60, 60]][int(r.integers(0, 4))], np.float32); sc = np.array([[190, 60, 90], [170, 50, 40], [60, 60, 200], [130, 40, 130]][int(r.integers(0, 4))], np.float32)
    for L, c, a in ((ST, sc, r.uniform(.5, .9)), (INK, pen.col, r.uniform(.7, 1.)), (RED, rc, .88)): A = np.clip(L * a, 0, 1)[..., None]; I = I * (1 - A) + c * A
    # the open book under a phone or scanner: curl, shade, then turned, seen from an angle and laid on something
    x = np.arange(W, dtype=np.float32); u = x / W; side = r.random() < .5; u = 1 - u if side else u; cv = np.zeros(W, np.float32)
    if r.random() < .6: cv = np.float32(r.uniform(0, .9) * gap * np.exp(-u / r.uniform(.08, .35)) * r.choice([-1, 1]) + r.uniform(0, .25) * gap * np.sin(3.14 * u * r.uniform(.6, 1.4)))
    gx, gy = np.meshgrid(x, np.arange(H, dtype=np.float32)); I = cv2.remap(np.clip(I, 0, 255), gx, gy + cv[None], cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    if r.random() < .6: I = I * (1 - r.uniform(.05, .5) * np.exp(-u / r.uniform(.04, .25)) - r.uniform(0, .15) * u)[None, :, None]
    pad = r.uniform(0, .16) if r.random() < .65 else 0; PW, PH = int(W * (1 + 2 * pad)), int(H * (1 + 2 * pad)); bg = np.ones((PH, PW, 3), np.float32) * np.array(r.choice([[20, 20, 22], [70, 95, 125], [160, 165, 170], [215, 218, 220], [40, 60, 70]]), np.float32) + G.noise(r, PH, PW, int(r.integers(8, 200)), r.uniform(2, 14))[..., None]; ox, oy = pad * W, pad * H; j = lambda k: r.normal(0, k)
    if r.random() < .5 and pad > .03: q = int(W * r.uniform(.03, .3)); xs = (int(ox + W), PW) if not side else (0, int(ox)); bg[int(oy):int(oy + H), xs[0]:xs[1]] = tint * r.uniform(.7, 1)      # the facing page
    k = .012 * W if r.random() < .6 else .002 * W; src = np.float32([[0, 0], [W, 0], [W, H], [0, H]]); a = np.deg2rad(r.normal(0, 1.4)); cen = np.array([W / 2, H / 2]); dst = np.float32([(np.array([[np.cos(a), -np.sin(a)], [np.sin(a), np.cos(a)]]) @ (p - cen)) + cen + [ox + j(k), oy + j(k)] for p in src]); M = cv2.getPerspectiveTransform(src, dst); I = cv2.warpPerspective(I.astype(np.float32), M, (PW, PH), dst=bg.astype(np.float32), borderMode=cv2.BORDER_TRANSPARENT, flags=cv2.INTER_LINEAR)
    def mapbox(b):
        x0, y0, x1, y1 = b; xs = np.linspace(x0, x1, 7); P = [(x_, y_ - cv[int(np.clip(x_, 0, W - 1))]) for x_ in xs for y_ in (y0, y1)]; q = cv2.perspectiveTransform(np.float32(P)[None], M)[0]; return [round(float(v), 1) for v in (np.clip(q[:, 0].min(), 0, PW), np.clip(q[:, 1].min(), 0, PH), np.clip(q[:, 0].max(), 0, PW), np.clip(q[:, 1].max(), 0, PH))]
    f = r.uniform(.5, 1) if r.random() < .5 else 1
    if f < 1: I = cv2.resize(cv2.resize(I, None, fx=f, fy=f, interpolation=cv2.INTER_AREA), (PW, PH), interpolation=cv2.INTER_CUBIC)
    if r.random() < .5: I = cv2.GaussianBlur(I, (0, 0), r.uniform(.3, 1.1))
    if r.random() < .15: I = np.repeat(I.mean(2, keepdims=True), 3, 2)
    I = np.clip((I - 128) * r.uniform(.75, 1.15) + 128 + r.uniform(-15, 15) + r.normal(0, r.uniform(0, 5), I.shape[:2])[..., None], 0, 255).astype(np.uint8)
    for o in TR: o['boxes'] = {q: mapbox(z) for q, z in o['boxes'].items()}
    return I, [(c, *mapbox(b)) for c, *b in BX], {'rows': TR, 'rounding': 'cut' if cut else 'half_up'}
def job(a):
    out, seeds, split = a; cv2.setNumThreads(1); A = []; err = 0; last = ''
    if G.bank is None: G.bank = G.Bank(split)
    for s in seeds:
        try: I, B, T = page(s)
        except Exception as e: err += 1; last = repr(e)[:200]; continue
        f = f'p{s}.jpg'; cv2.imwrite(f'{out}/{f}', I, [1, int(60 + s * 7 % 35)]); A.append((f, I.shape[1], I.shape[0], [b for b in B if b[3] - b[1] > 2 and b[4] - b[2] > 2], T))
    return A, err, last
if __name__ == '__main__':
    from concurrent.futures import ProcessPoolExecutor
    out, n, seed, split = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]; wk = int(sys.argv[5]) if len(sys.argv) > 5 else 6; os.makedirs(out, exist_ok=True); t = time.time(); S = list(range(seed, seed + n)); E = 0; im = []; an = []; k = 0; l = ''
    with ProcessPoolExecutor(wk) as ex, open(f'{out}/truth.jsonl', 'w') as ft:
        for A, e, l0 in ex.map(job, [(out, S[i:i + 10], split) for i in range(0, n, 10)]):
            E += e; l = l0 or l
            for f, w, h, B, T in A:
                im.append({'id': len(im), 'file_name': f, 'width': w, 'height': h}); ft.write(json.dumps({'page': f, **T}) + '\n')
                for b in B: an.append({'id': k, 'image_id': len(im) - 1, 'category_id': CLS.index(b[0]), 'bbox': [b[1], b[2], round(b[3] - b[1], 1), round(b[4] - b[2], 1)], 'area': round((b[3] - b[1]) * (b[4] - b[2]), 1), 'iscrowd': 0}); k += 1
    json.dump({'images': im, 'annotations': an, 'categories': [{'id': i, 'name': c, 'supercategory': 'mb'} for i, c in enumerate(CLS)]}, open(f'{out}/_annotations.coco.json', 'w')); print(split, len(im), 'pages', k, 'boxes, failures', E, l, round(time.time() - t, 1), 's')
