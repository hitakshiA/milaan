"""The handwritten papers: 12 measurement book pages and 6 lorry receipts. DRAWN pages (real people's digit strokes, open fonts for words), not photos of real writing."""
import numpy as np, cv2, ink, lens
from ink import G, SS, Clerk, words, lay, tick, scribble
BLUE, BLACK, DEEP = (150, 62, 28), (52, 40, 36), (128, 44, 40); RED, GREEN, VIOLET = (44, 40, 205), (70, 130, 30), (150, 50, 105)
#        first page: clerk seed, words font, ink. One clerk for each part of the book.
PARTS = {41: (19, 'Kalam-Light', BLUE), 46: (27, 'PatrickHand-Regular', BLACK), 49: (18, 'IndieFlower-Regular', DEEP)}
COLS = [('Date', .086), ('Full description of work', .327), ('Number', .066), ('Length', .09), ('Breadth', .128), ('Depth', .083), ('Contents', .13), ('Reference', .09)]
#        phone picture of each page: tilt, turn, curl, spine side, dark, blur, extra
SHOTS = {41: dict(tilt=.012, turn=.6, curl=.012, dark=.22), 42: dict(tilt=.02, turn=-.8, curl=.016, dark=.3), 43: dict(tilt=.028, turn=1.4, curl=.02, dark=.25), 44: dict(tilt=.014, turn=-.5, curl=.01, dark=.2), 45: dict(tilt=.035, turn=-1.6, curl=.018, dark=.34, spot=.22), 46: dict(tilt=.012, turn=.4, curl=.022, dark=.2), 47: dict(tilt=.022, turn=1.1, curl=.012, dark=.38, noise=5.), 48: dict(tilt=.018, turn=-.7, curl=.018, dark=.25), 49: dict(tilt=.03, turn=1.8, curl=.015, dark=.24), 50: dict(tilt=.012, turn=-.4, curl=.02, dark=.42, spot=.25, noise=5.5), 51: dict(tilt=.025, turn=.9, curl=.014, dark=.2, blur=1.05), 52: dict(tilt=.016, turn=-1.2, curl=.016, dark=.28)}
def paper(r, H, W, tint=(214, 233, 240)):
    I = np.ones((H, W, 3), np.float32) * np.float32(tint); return I + (G.noise(r, H, W, 420, 4) + G.noise(r, H, W, 60, 1.5) + G.noise(r, H, W, 3, 2.))[..., None]
class Sheet:
    """a flat page with ink layers and the exact place of every figure"""
    def __init__(s, seed, W, H, tint): s.r = np.random.default_rng(seed); s.W, s.H = W * SS, H * SS; s.I = paper(s.r, s.H, s.W, tint); s.fig = {}; s.row = {}; s.marks = []; s.L = {}
    def layer(s, name): return s.L.setdefault(name, np.zeros((s.H, s.W), np.float32))
    def keep(s, id, text, b, pad=5): s.fig[id] = (text, (b[0] - pad, b[1] - pad, b[2] + pad, b[3] + pad))
    def mark(s, kind, b, **k): s.marks.append((kind, b, k))
    def done(s, colours):
        for n, L in s.L.items(): lay(s.I, L, *colours[n][:1], s.r, 30 * SS, colours[n][1] if len(colours[n]) > 1 else .92)
        return s.I
def finish(s, pic, wp):
    sh = (s.H, s.W); f = {i: dict(text=t, **wp.box(b, sh)) for i, (t, b) in s.fig.items()}; return dict(width=pic.shape[1], height=pic.shape[0], figures=f, rows={i: wp.box(b, sh) for i, b in s.row.items()}, marks=[dict(kind=k, **e, **wp.box(b, sh)) for k, b, e in s.marks])
def book_page(pg, rows, draw, stamped):
    """rows: the page's rows from the truth, in order"""
    W, H = 1700, 2400; s = Sheet(9000 + pg, W, H, (214, 233, 240) if pg < 46 else (220, 236, 238)); r = s.r; seed, font, col = PARTS[max(p for p in PARTS if p <= pg)]; c = Clerk(seed, 31, font, col).page(700 + pg); INK = s.layer('ink'); PR = s.layer('print'); RU = s.layer('rule'); R = s.layer('red'); Gn = s.layer('green')
    x0, x1, top, gap = 62 * SS, 1640 * SS, 262 * SS, 76 * SS; X = x0 + np.cumsum([0] + [w for _, w in COLS]) * (x1 - x0); n = 26; bot = top + n * gap
    words(PR, 'MEASUREMENT BOOK', s.W / 2, 92 * SS, 40 * SS, 'Tinos-Regular', 'ms'); words(PR, f'{pg}', x1 - 12 * SS, 96 * SS, 46 * SS, 'Tinos-Regular', 'rs'); words(PR, 'Book No. 214', x0, 92 * SS, 26 * SS, 'Tinos-Regular'); words(PR, 'Devgaon Nagar Parishad   Form 23 (invented sample)', x0, s.H - 40 * SS, 19 * SS, 'Tinos-Regular'); words(PR, 'Measurements in metres unless written otherwise', x1, s.H - 40 * SS, 19 * SS, 'Tinos-Regular', 'rs')
    for i, (t, _) in enumerate(COLS): words(PR, t, (X[i] + X[i + 1]) / 2, 214 * SS, 25 * SS, 'Tinos-Regular', 'ms')
    for y, t in ((150 * SS, 3), (top - 14 * SS, 3), (bot, 3)): cv2.line(PR, (int(x0), int(y)), (int(x1), int(y)), .85, t, cv2.LINE_AA)
    for x in X: cv2.line(PR, (int(x), 150 * SS), (int(x), int(bot)), .8, 3, cv2.LINE_AA)
    if pg != 44: [cv2.line(RU, (int(x0), int(top + (i + 1) * gap)), (int(x1), int(top + (i + 1) * gap)), .8, 2, cv2.LINE_AA) for i in range(n)]      # page 44 has no row lines
    i = 0
    for q, row in enumerate(rows):
        x = draw[row['id']]; k = x['kind']; F = {a: b['id'] for a, b in row['figures'].items()}; head = k == 'note'
        if head and q > 1: i += 1      # an empty line before a new item
        y = top + (i + .74) * gap + r.normal(0, .025 * gap); i += 1; B = []; room = lambda a, z=None: (X[z or a + 1] - X[a])
        def put(field, t, a, align='mid', wide=.92, z=None, size=1.):
            if t in (None, ''): return
            w = room(a, z); b = c.write(INK, t, X[a] + w * (1 - wide) / 2, y + r.normal(0, .015 * gap), w * wide, align, .46 if any(ch.isalpha() for ch in t) else .48 if '-' in t else .55, size); B.append(b)
            if field in F: s.keep(F[field], t, b)
            return b
        put('date', x.get('date'), 0, wide=1.03)
        if x.get('pipe'):      # the word, then the number as its own figure
            b = c.write(INK, 'Pipe', X[1] + .3 * room(1), y, 90 * SS); B.append(b); b = c.write(INK, x['pipe'], b[2] + 16 * SS, y, 130 * SS); B.append(b); s.keep(F['pipe_no'], x['pipe'], b)
        else:
            tot = k in ('total', 'carried_forward', 'brought_forward'); b = put('d', x['d'], 1, 'right' if tot else 'left', .95, size=.92 if tot or head else .74)
            if head: yy = b[3] + 5 * SS; cv2.line(INK, (int(b[0]), int(yy)), (int(b[2]), int(yy + r.normal(0, 2 * SS))), .85, int(1.5 * SS), cv2.LINE_AA)
        for a, f, v in ((2, 'number', 'n'), (3, 'length', 'L'), (4, 'breadth', 'B'), (5, 'depth', 'D')): put(f, x.get(v), a, wide=1.02 if '(' in x.get(v, '') else .88)
        if x.get('q'):
            f = 'quantity' if 'quantity' in F else k; w = room(6)
            if k in ('total', 'carried_forward', 'brought_forward'):
                b = c.write(INK, x['q'], X[6] + .04 * w, y, (.76 if len(x['q']) > 6 else .66) * w, 'left', .5); u = c.write(INK, x['u'], b[2] + .04 * w, y, X[7] - b[2] - .08 * w, 'left', .4); B += [b, u]
                if k != 'brought_forward': [cv2.line(INK, (int(X[6] + 8 * SS), int(yy)), (int(X[7] - 8 * SS), int(yy + r.normal(0, 3))), .85, int(1.5 * SS), cv2.LINE_AA) for yy in (b[1] - 9 * SS, b[3] + 8 * SS)]
            else: b = c.write(INK, x['q'], X[6] + .06 * w, y, .66 * w, 'mid', .55); B.append(b)
            s.keep(F[f], x['q'], b)
            if k != 'struck':
                z = room(6) * .15; ty = (b[1] + b[3]) / 2; tx = X[7] - z * 1.5
                if k == 'measurement': tick(R, tx, ty, z, r, int(2.2 * SS)); s.mark('tick', (tx, ty - z * .7, tx + z * 1.2, ty + z * .45), colour='red')
                if r.random() < .4 and not x.get('ref'): gx = X[7] + z * r.uniform(.8, 2.2); tick(Gn, gx, ty, z * 1.1, r, int(2.2 * SS)); s.mark('tick', (gx, ty - z * .8, gx + z * 1.3, ty + z * .5), colour='green')
        put('ref', x.get('ref'), 7, wide=.9)
        b = (min(v[0] for v in B), min(v[1] for v in B), max(v[2] for v in B), max(v[3] for v in B)); s.row[row['id']] = b
        if k == 'struck':
            m = (b[1] + b[3]) / 2; u = np.linspace(b[0] - 14 * SS, X[7] - 10 * SS, 40)
            for o in (-3, 4): cv2.polylines(INK, [np.int32(np.stack([u, m + o * SS + 2.5 * SS * np.sin(u / 330 + o) + r.normal(0, 1, 40)], 1))], False, .95, int(1.8 * SS), cv2.LINE_AA)
            scribble(INK, X[7] + 24 * SS, m + 14 * SS, 74 * SS, 34 * SS, r, int(1.4 * SS)); s.mark('struck_out', b)
        if row['id'] == stamped:
            z = int(212 * SS); st = ink.stamp(z, 'DEVGAON NAGAR PARISHAD', ['CHECKED', 'WARD 12'], np.random.default_rng(77)); f = s.fig[F['quantity']][1]; sx, sy = (f[0] + f[2]) / 2 - z * .42, (f[1] + f[3]) / 2 - z * .56; G.paste(s.layer('stamp'), st, sx, sy); s.mark('stamp', (sx, sy, sx + z, sy + z), text='DEVGAON NAGAR PARISHAD CHECKED WARD 12')
    y = min(top + (i + 2.3) * gap, s.H - 74 * SS); sx = X[1] + 60 * SS; scribble(s.layer('eng'), sx, y, 270 * SS, 70 * SS, np.random.default_rng(41), int(2 * SS)); s.mark('signature', (sx, y - 90 * SS, sx + 280 * SS, y + 24 * SS)); c.write(INK, 'J.E.', sx + 310 * SS, y, 90 * SS)
    back = cv2.GaussianBlur(np.fliplr(np.roll(INK, int(.4 * gap), 0)), (0, 0), 2 * SS); s.I *= (1 - .045 * back)[..., None]      # writing on the other side shows through
    I = s.done(dict(ink=(col,), print=((66, 58, 54), .85), rule=((205, 176, 140), .75), red=(RED, .85), green=(GREEN, .85), stamp=(VIOLET, .58), eng=(BLACK if col != BLACK else BLUE,)))
    pic, wp, q = lens.photo(I, 300 + pg, spine='left' if pg % 2 else 'right', width=2000, **SHOTS[pg]); out = finish(s, pic, wp); out.update(drawn=True, clerk=dict(seed=seed, writer=int(c.p.w), split='val', words_font=font)); return pic, q, out
#        receipt: clerk seed, words font, ink, picture
SLIPS = {'3081': (5, 'Kalam-Regular', BLUE, dict(tilt=.02, turn=1.5, dark=.25)), '3084': (5, 'Kalam-Regular', BLUE, dict(tilt=.03, turn=-2.2, dark=.35, spot=.2)), '3087': (3, 'ShadowsIntoLight', BLACK, dict(tilt=.015, turn=.6, dark=.2)), '3092': (3, 'ShadowsIntoLight', BLACK, dict(tilt=.03, turn=2.4, dark=.3, blur=1.0)), '3096': (23, 'GochiHand-Regular', DEEP, dict(tilt=.02, turn=-1.1, dark=.4, noise=5.5)), '3101': (23, 'GochiHand-Regular', DEEP, dict(tilt=.025, turn=1.0, dark=.22))}
def receipt(p):
    """one lorry receipt: a printed pad form filled in by hand"""
    no = p['number']; F = p['fields']; W, H = 1500, 1020; tint = {5: (196, 226, 250), 3: (222, 236, 238), 23: (222, 214, 244)}[SLIPS[no][0]]; s = Sheet(int(no), W, H, tint); r = s.r; seed, font, col, shot = SLIPS[no]; c = Clerk(seed, 40, font, col, space=.07).page(int(no)); INK = s.layer('ink'); PR = s.layer('print'); T = lambda t, x, y, z, f='Poppins-Regular', a='ls': words(PR, t, x * SS, y * SS, z * SS, f, a)
    T('CHALANTIKA ROADLINES', W / 2, 92, 50, 'Poppins-Medium', 'ms'); T('Lorry receipt (consignment note)   -   Booking office: Devgaon   -   GSTIN 00DEMO0000X0Z3', W / 2, 134, 21, a='ms'); T('Consignor: Zarnika Precast Works, Devgaon yard', 60, 316, 23); T('At owner\'s risk. Weighed at loading point.', 60, H - 44, 19); T('Invented sample', W - 60, H - 44, 19, a='rs')
    line = lambda x0, y0, x1, y1, t=2: cv2.line(PR, (int(x0 * SS), int(y0 * SS)), (int(x1 * SS), int(y1 * SS)), .8, t * SS // 2 + 1, cv2.LINE_AA); [line(*z) for z in ((40, 28, W - 40, 28), (40, H - 24, W - 40, H - 24), (40, 28, 40, H - 24), (W - 40, 28, W - 40, H - 24), (40, 160, W - 40, 160))]
    def fill(k, label, x, y, w, unit=''):
        b = T(label, x, y, 23); a = b[2] / SS + 14; line(a, y + 8, x + w, y + 8, 1); f = F[k]; B = c.write(INK, f['text'], (a + 8) * SS, (y - 2 + r.normal(0, 1.5)) * SS, (x + w - a - 14 - (70 if unit else 0)) * SS, 'left', .5); s.keep(f['id'], f['text'], B)
        if unit: c.write(INK, unit, B[2] + 14 * SS, (y - 2) * SS, 80 * SS, 'left', .5)
    fill('lr_no', 'L.R. No.', 60, 228, 400); fill('date', 'Date', 960, 228, 470); fill('vehicle_no', 'Lorry No.', 960, 316, 470); fill('from', 'From', 60, 404, 640); fill('to', 'To', 780, 404, 650)
    top, bot, X = 450, 700, [40, 300, 860, W - 40]; [line(40, v, W - 40, v) for v in (top, top + 60, bot)]; [line(x, top, x, bot) for x in X[1:3]]
    for i, t in enumerate(('No. of pieces', 'Goods', 'Actual weight (MT)')): T(t, (X[i] + X[i + 1]) / 2, top + 41, 24, 'Poppins-Medium', 'ms')
    for i, k in enumerate(('number', 'goods', 'weight')): f = F[k]; b = c.write(INK, f['text'], (X[i] + 24) * SS, (top + 140) * SS, (X[i + 1] - X[i] - 48) * SS, 'mid', .5); s.keep(f['id'], f['text'], b)
    b = s.fig[F['weight']['id']][1]; cv2.line(INK, (int(b[0]), int(b[3] + 8 * SS)), (int(b[2]), int(b[3] + 10 * SS)), .85, int(2 * SS), cv2.LINE_AA)
    T('Freight', 60, 764, 23); c.write(INK, 'To be billed', 160 * SS, 762 * SS, 300 * SS); T('Received in good order', 60, 930, 23); T('Booking clerk', 1130, 930, 23); scribble(s.layer('other'), 380 * SS, 914 * SS, 250 * SS, 74 * SS, np.random.default_rng(int(no) + 5), int(2.2 * SS)); scribble(INK, 1120 * SS, 880 * SS, 220 * SS, 66 * SS, np.random.default_rng(seed + 900), int(2.2 * SS)); s.mark('signature', (380 * SS, 840 * SS, 660 * SS, 935 * SS)); s.mark('signature', (1120 * SS, 810 * SS, 1360 * SS, 900 * SS))
    if no in ('3084', '3096'): z = 230 * SS; st = ink.stamp(z, 'ZARNIKA PRECAST WORKS', ['GATE OUT'], np.random.default_rng(int(no))); G.paste(s.layer('stamp'), st, 720 * SS, 716 * SS); s.mark('stamp', (720 * SS, 716 * SS, 950 * SS, 946 * SS), text='ZARNIKA PRECAST WORKS GATE OUT')
    I = s.done(dict(ink=(col,), print=((110, 52, 40), .8), other=(BLACK,), stamp=(VIOLET, .55))); pic, wp, q = lens.photo(I, int(no) + 1, width=1600, **shot); out = finish(s, pic, wp); out.update(drawn=True, clerk=dict(seed=seed, writer=int(c.p.w), split='val', words_font=font)); return pic, q, out
