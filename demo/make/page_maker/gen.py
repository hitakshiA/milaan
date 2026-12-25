"""Made-up measurement-book strips with exact truth, written with real handwritten digits (NIST SD19, 3,597 writers) and open handwriting fonts.
Rules that keep the model honest:
 - every figure is random, digit by digit, so no value can be guessed from habit
 - quantity repeats length only about half the time and never obeys length x breadth, so the model must copy, not calculate
 - a digit hidden by a blot, a smear or a tear is labelled '?', so the model learns to say it cannot see
usage: gen.py outdir n_strips seed split(train|val) [workers]"""
import sys, json, os, time, glob, numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
SETS = os.environ.get('DRAW_SETS', 'sets').rstrip('/') + '/'      # folder with the open digit sets and fonts: nist/, pen/, fonts/, deva/
D = SETS + 'nist/'; FD = SETS + 'fonts/'; SS = 2
HAND = ['Kalam-Regular', 'Kalam-Light', 'PatrickHand-Regular', 'GochiHand-Regular', 'IndieFlower-Regular', 'ReenieBeanie', 'NothingYouCouldDo', 'Cedarville-Cursive', 'LaBelleAurore', 'CoveredByYourGrace', 'ShadowsIntoLight', 'NanumPenScript-Regular', 'ArchitectsDaughter-Regular', 'Zeyada']
PRINT = ['Poppins-Regular', 'Poppins-Medium', 'Mukta-Regular', 'Tinos-Regular']
PAGE = 'Extract all text from this page.'
NUM = 'Read the handwritten number exactly as it is written, digit by digit, even if it looks like a mistake. Reply with the number only. If it cannot be read, reply UNREADABLE.'
CELL = 'Read the handwritten number in the middle of this cell exactly as it is written, digit by digit, even if it looks like a mistake. Write ? for a digit that cannot be seen. If there is no number, reply EMPTY.'
UNITS = ['Rmt', 'Rmt.', 'Cum', 'Sqm', 'Nos', 'Kg', 'MT', 'Rft', 'Cft', 'M', 'm', 'Each', 'Sq.m', 'RM', 'Ltr']
HEAD = {'ser': ['Sr. No.', 'S.No', 'No.', 'Item'], 'pipe': ['Particulars of Work', 'Particulars', 'Description', 'Truck No. / Date / Pipe No.'], 'words': ['Particulars of Work', 'Particulars', 'Description of item', 'Location'], 'nos': ['No.', 'Nos', 'Nos.'], 'dec': ['L', 'Length', 'Length (m)'], 'decb': ['B', 'D', 'Breadth', 'Depth', 'H', 'Width'], 'qty': ['Quantity', 'Qty', 'Contents', 'Total Qty'], 'unit': ['Unit', 'Remarks'], '': ['', 'Remarks', 'Page No.'], 'date': ['Date'], 'id': ['Bill No.', 'Invoice No.'], 'dec3': ['R.L.', 'Weight', 'M.T.'], 'int': ['Rate', 'Nos'], 'money': ['Amount', 'Amount Rs.', 'Rs.'], 'total': ['Total', 'Upto date']}
CARRY = ['Quantity Brought Forward', 'Quantity Carried Forward', 'Brought Forward', 'Carried forward', 'Total Quantity', 'Grand Total', 'B/F from page', 'C/F to page', 'Total qty brought forward', 'Sub Total']
WORDS = ['Excavation', 'P.C.C.', 'Footing F1', 'Footing F3', 'Col. C2', 'Column C1 to C4', 'Beam B3', 'Plinth beam', 'Slab S1', 'Deduct door D1', 'Deduct', 'Window W2', 'Brick work', 'Plaster int.', 'Laying DI pipe', '150 mm dia', '200 mm dia', 'Chamber', 'Manhole', 'Block A', 'LHS', 'RHS', 'Side wall', 'Long wall', 'Short wall', 'Ground floor', 'First floor', 'Passage', 'Room 1', 'Room 2', 'Toilet', 'Staircase', 'Road side', 'Ch. 0 to 30', 'Earth work', 'Shuttering', 'Steel 12 mm', 'Steel 8 mm', 'Murum filling', 'Hard rock', 'Soft rock', 'Pump house', 'Valve', 'Compound wall', 'Gate', 'Drain', 'Culvert', 'Kerb', 'Paver block']
bank = None
class Bank:
    def __init__(s, split):
        z = np.load(D + 'glyphs.npz'); s.G = np.load(D + 'glyphs.npy', mmap_mode='r'); s.w = z['w']; s.c = np.where(np.load(D + 'good.npy'), z['c'], 1); d = (s.c >= 48) & (s.c <= 57); cnt = np.zeros((s.w.max() + 1, 10), int); np.add.at(cnt, (s.w[d], s.c[d] - 48), 1)
        full = np.nonzero((cnt >= 5).all(1))[0]; r = np.random.RandomState(7).permutation(full); k = len(r) // 20; s.writers = r[:k] if split == 'val' else r[k:]
        o = np.lexsort((s.c, s.w)); s.o = o; s.key = s.w[o].astype(np.int64) * 256 + s.c[o]
        p = np.load(SETS + 'pen/pen.npz'); s.N = len(s.w); s.G2 = p['G']; pw = p['w']; u = np.unique(pw); hold = u[::9]; s.penw = [w for w in u if (w in hold) == (split == 'val')]; s.pi = {(w, d): s.N + np.nonzero((pw == w) & (p['c'] == 48 + d))[0] for w in u for d in range(10)}
        L = np.nonzero((s.c >= 65) & (s.c <= 122))[0]; s.let = {c: L[s.c[L] == c] for c in np.unique(s.c[L])}
    def idx(s, w, c):
        if w >= 100000: return s.pi.get((w, c - 48), np.zeros(0, int))
        a, b = np.searchsorted(s.key, [w * 256 + c, w * 256 + c + 1]); return s.o[a:b]
    def crop(s, i):
        g = np.unpackbits(np.asarray(s.G[i] if i < s.N else s.G2[i - s.N])).reshape(128, 128); y = np.nonzero(g.any(1))[0]; x = np.nonzero(g.any(0))[0]; return g[y[0]:y[-1] + 1, x[0]:x[-1] + 1].astype(np.float32)
def color(r):
    k = r.random()
    if k < .6: c = [r.integers(120, 215), r.integers(45, 110), r.integers(15, 80)]      # blue pens (B, G, R)
    elif k < .9: g = r.integers(15, 75); c = [g + r.integers(0, 20), g + r.integers(0, 10), g]
    else: c = [r.integers(100, 170), r.integers(20, 60), r.integers(60, 120)]
    return np.array(c, np.float32)
def style17(r):
    """How one clerk writes 1 (sloping flag, often a base line) and 7 (flat top, sometimes like a T, never a base). NIST writers mostly write a bare stroke for 1."""
    return dict(t=int(r.integers(8, 13)), flag=r.uniform(.16, .5), fang=r.uniform(24, 68), base=r.random() < .5, bl=r.uniform(.2, .55), bar=r.uniform(.4, .75), at=1. if r.random() < .5 else r.uniform(.62, .92), serif=r.random() < .4, lean=r.uniform(0, .3), bend=r.uniform(0, .12), cross=r.random() < .2, btilt=r.normal(0, .06), flat=r.random() < .3)
def glyph17(r, ch, q):
    h = 96; j = lambda s=1.: r.normal(0, s); S = []; T = lambda *p: np.array(p, np.float32) + r.normal(0, 1.2, (len(p), 2))
    if ch == '1':
        f = q['flag'] * h * r.uniform(.8, 1.2); a = np.deg2rad(q['fang'] + j(6)); x, y = -f * np.cos(a), f * np.sin(a); ln = j(2.5)
        S.append(T((x - f * .25, y + f * .02), (x, y), (0, 0)) if q['flat'] else T((x, y), (x * .45, y * .5), (0, 0))); S.append(T((0, 0), (ln * .5, h * .5), (ln, h)))
        if q['base'] and r.random() < .92: b = q['bl'] * h * r.uniform(.8, 1.2); S.append(T((ln - b * r.uniform(.4, .65), h + j(1.5)), (ln + b * .5, h + j(1.5))))
    else:
        b = q['bar'] * h * r.uniform(.85, 1.15); t = q['btilt'] * b + j(1.5); x = b * min(1, q['at'] * r.uniform(.95, 1.05)); l = q['lean'] * h * r.uniform(.7, 1.3)
        if q['serif']: S.append(T((j(2), h * r.uniform(.08, .16)), (0, 0)))
        S.append(T((0, 0), (b * .5, t * .5), (b, t))); S.append(T((x, t * x / b), (x - l * .5 + q['bend'] * h * .5, h * .5), (x - l, h)))
        if q['cross']: m = x - l * .5; S.append(T((m - .2 * h, h * .52), (m + .2 * h, h * .48)))
    P = np.concatenate(S); o = P.min(0) - 10; W, H = (np.ptp(P, 0) + 20).astype(int); im = np.zeros((H * 2, W * 2), np.uint8)
    for z in S:
        z = z - o
        if len(z) == 3: u = np.linspace(0, 1, 14)[:, None]; c = 2 * z[1] - (z[0] + z[2]) / 2; z = (1 - u) ** 2 * z[0] + 2 * u * (1 - u) * c + u ** 2 * z[2]
        cv2.polylines(im, [np.int32(z * 2 * 16)], False, 255, q['t'] * 2, cv2.LINE_AA, 4)
    g = cv2.resize(im, (W, H), interpolation=cv2.INTER_AREA).astype(np.float32) / 255; y = np.nonzero(g.max(1) > .3)[0]; x = np.nonzero(g.max(0) > .3)[0]; return g[y[0]:y[-1] + 1, x[0]:x[-1] + 1]
def style2(r):
    """A 2 with hardly any foot: a round top that runs down into a short dash. Common in quick Indian figure work and missing from the open digit sets. The top stays round, so it is never a 7, and open, so it is never a 9."""
    return dict(t=int(r.integers(8, 13)), foot=r.uniform(.1, .42), w=r.uniform(.42, .66), hook=r.uniform(.12, .32), ftilt=r.normal(0, .08), end=r.uniform(.0, .3))
def glyph2(r, q):
    h = 96; j = lambda s=1.5: r.normal(0, s); w = q['w'] * h * r.uniform(.88, 1.12); k = q['hook'] * h * r.uniform(.8, 1.2); x1 = q['end'] * w; P = np.float32([(j(), k + j()), (w * .12 + j(), k * .25 + j()), (w * .5 + j(), j()), (w * .9 + j(), h * .1 + j()), (w + j(), h * .3 + j()), (w * .82 + j(), h * .55 + j()), (w * .45 + j(), h * .8 + j()), (x1 + j(), h + j())])
    u = np.linspace(0, len(P) - 1, 60); i = np.clip(u.astype(int), 0, len(P) - 2); t = (u - i)[:, None]; g = lambda k: P[np.clip(i + k, 0, len(P) - 1)]; a, b, c, d = g(-1), g(0), g(1), g(2)      # a smooth curve through the points
    C = .5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 + (3 * b - a - 3 * c + d) * t ** 3); f = q['foot'] * h * r.uniform(.75, 1.25); C = np.vstack([C, [[x1 + f, h + q['ftilt'] * f + j(1)]]]); o = C.min(0) - 12; W, H = (np.ptp(C, 0) + 24).astype(int); im = np.zeros((H * 2, W * 2), np.uint8); cv2.polylines(im, [np.int32((C - o) * 2 * 16)], False, 255, q['t'] * 2, cv2.LINE_AA, 4)
    g = cv2.resize(im, (W, H), interpolation=cv2.INTER_AREA).astype(np.float32) / 255; y = np.nonzero(g.max(1) > .3)[0]; x = np.nonzero(g.max(0) > .3)[0]; return g[y[0]:y[-1] + 1, x[0]:x[-1] + 1]
class Pen:
    """One clerk for one page: one real writer's digits, a slant, a size, a pen."""
    def __init__(s, r, h):
        s.r = r; s.h = h; s.w = int(r.choice(bank.penw if r.random() < .4 else bank.writers)); s.font = r.random() < .08; q = r.random(); s.slant = r.normal(0, .1) if q < .55 else r.uniform(.12, .48) if q < .93 else r.uniform(-.3, -.1); s.st = style17(r) if r.random() < .4 else None; s.s2 = style2(r) if r.random() < .3 else None; s.tail = r.random() < .12; s.thick = r.uniform(-.22, .28); s.space = r.uniform(.04, .3) if r.random() < .7 else r.uniform(-.1, .06); s.asp = r.uniform(.85, 1.2); s.col = color(r); s.dot = r.choice(['base', 'mid'], p=[.7, .3]); s.C = {}; s.sw = max(1.6, h * r.uniform(.055, .1))
        s.pool = {d: bank.idx(s.w, 48 + d) for d in range(10)}; s.med = np.median([bank.crop(i).shape[0] for d in (0, 3, 5, 8) for i in s.pool[d][:3]])
        s.fn = ImageFont.truetype(FD + r.choice(HAND) + '.ttf', int(h * 1.45)); s.fz, s.h0, s.FC = int(h * 1.45), h, {}; s.wordfont = s.font or r.random() < .65
    def soft(s, a):
        a = cv2.GaussianBlur(a, (0, 0), max(.6, s.h * .02)); return np.clip((a - .5 + s.thick * .5) * 3.2 + .5, 0, 1)
    def glyph(s, ch):
        r = s.r; o = ord(ch); own = (s.st and ch in '17') or (s.s2 and ch == '2')
        if own: i = -1
        elif ch.isdigit(): i = int(r.choice(s.pool[int(ch)]))
        else:
            p = bank.let.get(o)
            if p is None or not len(p): return None
            q = bank.idx(s.w, o); i = int(r.choice(q if len(q) else p))
        if i < 0: g = glyph2(r, s.s2) if ch == '2' else glyph17(r, ch, s.st)
        else:
            if i not in s.C: s.C[i] = bank.crop(i)
            g = s.C[i]
        k = s.h / (96 if own else s.med) * r.normal(1, .05); hh, ww = max(4, int(g.shape[0] * k)), max(3, int(g.shape[1] * k * s.asp * r.normal(1, .05)))
        if ch.isdigit(): hh = int(np.clip(hh, .7 * s.h, 1.35 * s.h))
        pad = 6; g = np.pad(cv2.resize(g, (ww, hh), interpolation=cv2.INTER_AREA if k < 1 else cv2.INTER_LINEAR), pad); H, W = g.shape; sl = s.slant + r.normal(0, .03); ex = int(abs(sl) * H) + 2; M = np.float32([[1, -sl, ex / 2 + sl * H / 2], [0, 1, 0]]); return s.soft(cv2.warpAffine(g, M, (W + ex, H)))
    def text_font(s, t):
        z = max(9, int(s.fz * s.h / s.h0)); f = s.fn if z == s.fz else s.FC.setdefault(z, s.fn.font_variant(size=z)); b = f.getbbox(t, anchor='ls'); im = Image.new('L', (b[2] - b[0] + 16, b[3] - b[1] + 16), 0); ImageDraw.Draw(im).text((8 - b[0], 8 - b[1]), t, font=f, fill=255, anchor='ls'); return np.asarray(im, np.float32) / 255, b[1]      # and how far above the written line it starts
    def draw(s, L, t, x, y):
        """write t from x with the baseline at y (canvas pixels). -> right edge, [(char, x0, y0, x1, y1)]"""
        r = s.r; B = []; word = not any(c.isdigit() for c in t) or any(c.isalpha() for c in t)
        if (word and s.wordfont) or s.font:
            for part in t.split(' ') if word else [t]:
                for piece in ([part] if word else list(part)):
                    if not piece: continue
                    if piece in '.-/,+:': x = s.mark(L, piece, x, y, B); continue
                    a, up = s.text_font(piece); yy = y + up + r.normal(0, .02 * s.h); paste(L, a, x, yy - 8); B.append((piece, x + 8, yy, x + a.shape[1] - 8, yy + a.shape[0] - 16)); x += a.shape[1] - 16 + s.h * s.space * (.5 if not word else 1)
                x += s.h * .3 if word else 0
            return x, B
        for ch in t:
            if ch == ' ': x += s.h * r.uniform(.4, .7); continue
            if ch in '.-/,+:()=': x = s.mark(L, ch, x, y, B); continue
            a = s.glyph(ch)
            if a is None: continue
            H = a.shape[0] - 12; yy = y - H + (.3 * s.h if ch in 'gjpqy' else 0) + r.normal(0, .035 * s.h); paste(L, a, x - 6, yy - 6); B.append((ch, x, yy, x + a.shape[1] - 12, yy + H)); x += a.shape[1] - 12 + s.h * max(-.05 if s.space > .04 else -.16, r.normal(s.space, .06))
        if s.tail and len(B) > 2 and B[-1][0] in '3957' and r.random() < .6:
            a0, b0 = B[-1][1], B[-1][3]; m = r.uniform(.5, 1.6) * s.h; q = np.float32([(b0 - .1 * s.h, y - .05 * s.h), (b0 - .15 * s.h, y + .14 * s.h), (a0, y + .22 * s.h), (b0 - m - .3 * s.h, y + r.uniform(.2, .34) * s.h)]); cv2.polylines(L, [np.int32(q)], False, .92, max(1, int(s.sw)), cv2.LINE_AA)
        return x, B
    def mark(s, L, ch, x, y, B):
        r = s.r; h = s.h; t = max(1, int(round(s.sw * r.uniform(.8, 1.3)))); a = np.zeros_like(L[:1, :1]); p = lambda *q: tuple(int(round(v)) for v in q)
        if ch == '.':
            yy = y - (h * r.uniform(.35, .55) if s.dot == 'mid' else h * r.uniform(0, .1)); w = h * .12
            if r.random() < .25: cv2.line(L, p(x + 1, yy), p(x + w * r.uniform(.3, 1.3), yy + r.normal(0, .04 * h)), .95, t, cv2.LINE_AA)
            else: cv2.circle(L, p(x + w / 2, yy), max(1, int(t * .75)), .95, -1, cv2.LINE_AA)
            B.append((ch, x, yy - 2, x + w, yy + 2)); return x + w + h * r.uniform(.08, .3)
        if ch in '-+=':
            w = h * r.uniform(.25, .5); yy = y - h * r.uniform(.38, .55); cv2.line(L, p(x, yy), p(x + w, yy + r.normal(0, .04 * h)), .92, t, cv2.LINE_AA)
            if ch == '+': cv2.line(L, p(x + w / 2, yy - w / 2), p(x + w / 2, yy + w / 2), .92, t, cv2.LINE_AA)
            if ch == '=': cv2.line(L, p(x, yy + h * .2), p(x + w, yy + h * .2), .92, t, cv2.LINE_AA)
        elif ch == '/': lean = max(0, s.slant) + r.uniform(.26, .5); up, dn = h * r.uniform(1.15, 1.6), h * r.uniform(.15, .45); w = lean * (up + dn); cv2.line(L, p(x + w, y - up), p(x, y + dn), .92, t, cv2.LINE_AA)      # always leans more and stands taller than this clerk's 1
        elif ch == ',': w = h * .12; cv2.line(L, p(x + w, y - 1), p(x, y + h * .22), .92, t, cv2.LINE_AA)
        elif ch == ':': w = h * .1; [cv2.circle(L, p(x + w / 2, y - h * q), max(1, int(t * .7)), .95, -1, cv2.LINE_AA) for q in (.12, .5)]
        else: w = h * .25; cv2.ellipse(L, p(x + (w if ch == '(' else 0), y - h / 2), p(w, h * .65), 0, *((110, 250) if ch == '(' else (-70, 70)), .92, t, cv2.LINE_AA)
        B.append((ch, x, y - h, x + w, y)); return x + w + h * r.uniform(.08, .28)
def paste(L, a, x, y):
    x, y = int(round(x)), int(round(y)); H, W = L.shape; h, w = a.shape; x0, y0, x1, y1 = max(0, x), max(0, y), min(W, x + w), min(H, y + h)
    if x1 > x0 and y1 > y0: v = L[y0:y1, x0:x1]; np.maximum(v, a[y0 - y:y1 - y, x0 - x:x1 - x], out=v)
def num(r, kind):
    A = list(range(10))      # three figures in ten use only a few digits, so doubles (1190, 1771) and look-alikes are common
    if r.random() < .3: A = [int(c) for c in r.choice(['17', '17', '89', '06', '38', '56', '27', '12', '49', '01', '19', '35'])] + ([int(r.integers(0, 10))] if r.random() < .6 else [])
    d = lambda n: ''.join(str(r.choice(A)) for _ in range(n)); nz = lambda n: str(r.choice([a for a in A if a] or [1])) + d(n - 1)
    if kind == 'dec': return nz(int(r.choice([1, 2, 3], p=[.3, .5, .2]))) + '.' + d(2)
    if kind == 'dec0': return '0.' + d(2)
    if kind == 'dec3': return nz(int(r.choice([1, 2, 3]))) + '.' + d(3)
    if kind == 'total': return nz(int(r.choice([3, 4, 5], p=[.4, .45, .15]))) + '.' + d(2)
    if kind == 'nos': return r.choice(['1', '2', '4', '1.0', '2.0', nz(1), nz(2), f'{nz(1)}x{nz(1)}'])
    if kind == 'int': return nz(int(r.integers(1, 5)))
    if kind == 'id': return nz(int(r.choice([2, 3, 4, 5, 6, 7], p=[.04, .1, .26, .34, .17, .09])))
    if kind == 'date': s = r.choice(['-', '-', '/', '.']); y = str(r.integers(18, 27)); return s.join([f'{r.integers(1, 32):02d}', f'{r.integers(1, 13):02d}', y if r.random() < .7 else '20' + y])
    if kind == 'money':
        v = int(nz(int(r.integers(3, 8)))); s = str(v); q = s[-3:]; s = s[:-3]
        while s: q = s[-2:] + ',' + q; s = s[:-2]
        return q + r.choice(['', '.00', '.' + d(2), '/-'])
def fields(r):
    """-> ruled columns [(share of width, kind)], a '+' kind continues the figure of the column before it (whole number left of the line, decimals right)"""
    k = r.random(); split = r.random() < .55; f = lambda q: [(.05, q), (.05, '+')] if split else [(r.uniform(.07, .1), q)]
    if k < .45: return 'pipe', [(.055, 'ser'), (r.uniform(.28, .4), 'pipe'), (.045, 'nos')] + ([(.05, '')] if r.random() < .5 else []) + f('dec') + ([(.05, '')] * int(r.integers(0, 3))) + f('qty') + [(r.uniform(.06, .1), 'unit'), (r.uniform(.05, .12), '')]
    if k < .8: return 'mb', [(.05, 'ser'), (r.uniform(.25, .38), 'words'), (.055, 'nos')] + f('dec') + f('decb') + f('decb') + f('qty') + ([(.07, 'unit')] if r.random() < .6 else [])
    n = int(r.integers(3, 7)); return 'ledger', [(.05, 'ser'), (r.uniform(.12, .25), r.choice(['words', 'date', 'id']))] + [(r.uniform(.08, .13), r.choice(['dec', 'dec3', 'int', 'money', 'id', 'date', 'total'])) for _ in range(n)]
def noise(r, h, w, s, amp): a = r.normal(0, 1, (max(2, h // s + 2), max(2, w // s + 2))).astype(np.float32); return cv2.resize(a, (w, h), interpolation=cv2.INTER_CUBIC) * amp
def strip(seed):
    """-> page-scale picture, table text, [cell examples]"""
    r = np.random.default_rng(seed); gap = r.uniform(42, 78) * SS; n = int(r.choice([5, 9], p=[.6, .4])); W = int(r.uniform(1250, 1900)) * SS; up, dn = .3 * gap, .25 * gap; ext = 1.0 * gap; H = int(n * gap + up + dn + 2 * ext); X0 = r.uniform(.01, .07) * W; kind, F = fields(r); tot = sum(a for a, _ in F); right = W * r.uniform(.93, 1.0); X = X0 + np.cumsum([0] + [a / tot for a, _ in F]) * (right - X0)
    # a third of clerks write right on the printed line, which hides the foot of a 2
    pen = Pen(r, gap * r.uniform(.34, .6)); INK = np.zeros((H, W), np.float32); y0 = ext + up; across = r.random() < .5; phase = (r.uniform(-.03, .06) if r.random() < .35 else r.uniform(.06, .3)) * gap; same = r.random() < .75; Pdmg = r.choice([0, .08, .25], p=[.4, .35, .25]); PRT = np.zeros((H, W), np.float32); hdr = r.random() < .12; pf = r.choice(PRINT); rows = []; ent = []; serial0 = int(r.integers(1, 160)); serdot = r.choice(['.', '', ')'], p=[.6, .3, .1]); unit = r.choice(UNITS); sep = r.choice([' / ', '/', ' ', ' - ']); dmg = []
    total_at = int(r.integers(0, n)) if r.random() < .25 else None; total_word = r.choice(['Total', 'B.F.', 'C.F.', 'Brought forward', 'Carried forward', 'C/F', 'B/F', 'Brought forward from page', 'Carried forward to page'])
    for i in range(-1, n + 1):      # the rows just above and below are drawn too, but only what the cut leaves of them is seen
        base = y0 + (i + 1) * gap - phase + r.normal(0, .02 * gap); inside = 0 <= i < n; out = []; L = None; j = 0; tr = i == total_at
        if hdr and i <= 0:      # printed column heads
            while j < len(F):
                k = F[j][1]; e = j + 2 if j + 1 < len(F) and F[j + 1][1] == '+' else j + 1; a, b = X[j], X[e]; t = str(r.choice(HEAD[k]))
                if t and i == 0:
                    z = int(.42 * gap); f = ImageFont.truetype(FD + pf + '.ttf', z); m = f.getlength(t)
                    if m > .92 * (b - a): f = ImageFont.truetype(FD + pf + '.ttf', max(9 * SS, int(z * .92 * (b - a) / m))); m = f.getlength(t)
                    if m > b - a: t = ''
                    else: bb = f.getbbox(t); im = Image.new('L', (bb[2] + 4, bb[3] + 4), 0); ImageDraw.Draw(im).text((0, 0), t, font=f, fill=255); q = np.asarray(im, np.float32) / 255; paste(PRT, q, (a + b - m) / 2, y0 + (i + .5) * gap - bb[3] / 2)
                out.append(t); j = e
            if inside: rows.append(out)
            continue
        def put(t, x, jcol, k, cent=None, limit=None):
            nonlocal INK
            if cent is not None:      # measure first, then place
                x = cent - width(t) / 2
            e, B = pen.draw(INK, t, x, base); 
            if inside: ent.append({'t': t, 'row': i, 'j': jcol, 'k': k, 'B': B, 'x0': x, 'x1': e, 'y': base})
            return e
        carry = tr and across and kind != 'ledger'
        def width(t):      # how wide this clerk writes t, without writing it
            tmp = np.zeros((int(pen.h * 2.4), int(pen.h * (len(t) * 1.6 + 3))), np.float32); st = r.bit_generator.state; e, _ = pen.draw(tmp, t, pen.h * .5, pen.h * 1.8); r.bit_generator.state = st; return e - pen.h * .5
        def fit(t, room):      # write smaller when the column is tight, as people do; False when it would be too small to read
            q = room / max(1, width(t))
            if q < 1: pen.h *= q * .97
            return pen.h >= max(11 * SS, .2 * gap)
        if carry:      # one line of writing straight across the printed columns, as clerks do for carried totals
            q = [z for z, (_, k) in enumerate(F) if k == 'qty'][0]; v = num(r, 'total'); u = r.choice([' ' + unit, '', ' ' + unit]); t = f"{r.choice(CARRY)} {r.choice([':-', '-', '=', ''])} "; t = ' '.join(t.split()) + ' '; hh = pen.h; room = X[min(len(F), q + 2)] - X[1]; ok = fit(t + v + u, room * .95)
            if ok:
                w0 = width(t + v + u); x = X[1] + r.uniform(0, max(1, room - w0)); e = put(t.strip(), x, 1, 'word') + pen.h * .4; e = put(v, e, q, 'carry') + pen.h * .3; put(u.strip(), e, q, 'word') if u else None; t = t + v + u
            else: t = ''
            pen.h = hh; rows.append(['', t] + [''] * (sum(k != '+' for _, k in F) - 2)) if inside else None; continue
        while j < len(F):
            w, k = F[j]; a, b = X[j], X[j + 1]; mid = (a + b) / 2; sp = j + 1 < len(F) and F[j + 1][1] == '+'; t = ''
            if tr and k not in ('words', 'pipe', 'qty', 'unit', 'total', 'money'): t = ''
            elif k == 'ser': t = f'{serial0 + i}{serdot}' if r.random() < .97 or kind == 'pipe' else ''; hh = pen.h; fit(t, (b - a) * .95) if t else None; put(t, None, j, k, cent=mid) if t else None; pen.h = hh
            elif k == 'pipe':
                if tr: t = total_word; hh = pen.h; fit(t, (b - a) * .9); put(t, a + pen.h * .3, j, 'word'); pen.h = hh
                else:
                    p1, p2, p3 = nzid(r, 5), num(r, 'date'), num(r, 'id'); q = r.random(); t = f'{p1} {p2}{sep}{p3}' if q < .75 else f'{p2}{sep}{p3}'; hh = pen.h; fit(t, (b - a) * .93); put(t, a + pen.h * r.uniform(.05, .2), j, k); pen.h = hh; t = ' '.join(t.split())
            elif k == 'words':
                t = total_word if tr else r.choice(WORDS); hh = pen.h; fit(t, (b - a) * .92); put(t, a + pen.h * .2, j, 'word'); pen.h = hh
            elif k == 'unit': t = unit if r.random() < .9 else ''; hh = pen.h; fit(t, (b - a) * 1.02) if t else None; put(t, a + pen.h * .15, j, 'word') if t else None; pen.h = hh
            elif k and k != '+':
                kk = {'decb': r.choice(['dec', 'dec0', 'blank'], p=[.45, .3, .25]), 'qty': 'total' if tr else 'dec'}.get(k, k)
                if kk != 'blank' and (tr or r.random() < .95):
                    t = num(r, kk)
                    if k == 'qty' and L and same and not tr and r.random() < .65: t = L
                    if k == 'dec': L = t
                    hh = pen.h; spl = sp and '.' in t; ok = (fit(t.split('.')[0] + '.', (b - a) * 1.05) and fit(t.split('.')[1], (X[j + 2] - b) * .93)) if spl else fit(t, ((X[j + 2] if sp else b) - a) * .95)
                    if not ok: t = ''; L = None if k == 'dec' else L
                    elif spl:      # the point sits near the line between the two columns
                        i_, d_ = t.split('.'); x = b - width(i_ + '.') + r.uniform(-.1, .2) * pen.h; n0 = len(ent); e = put(i_ + '.', x, j, k); e2 = put(d_, max(e, b + r.uniform(0, 1) * max(0, X[j + 2] - b - width(d_))), j, k)
                        if inside: A, C = ent[n0], ent.pop(); A.update(t=t, B=A['B'] + C['B'], x1=e2)
                    else: put(t, None, j, k, cent=(a + X[j + 2]) / 2 if sp else mid + np.clip(r.normal(0, .3), -.45, .45) * max(0, b - a - width(t)))
                    pen.h = hh
            out.append(t); j += 2 if sp and '.' in t else 1
        if inside: rows.append(out)
    # hide some digits: '?' only when nearly all of the digit is gone; a light touch leaves the truth as it is
    MASK = np.zeros((H, W), np.float32); BLOT = np.zeros((H, W), np.float32)
    for e in ent:
        if e['k'] in ('word', 'ser') or r.random() > Pdmg: continue
        ds = [q for q, b in enumerate(e['B']) if b[0].isdigit()]
        if not ds: continue
        q = int(r.choice(ds)); _, a, c, b, d = e['B'][q]; hard = r.random() < .6; w, h = b - a, d - c; tgt = MASK if r.random() < .4 else BLOT; cx = (a + b) / 2; before = INK[int(max(0, c)):int(d) + 1, int(a):int(b) + 1].sum()
        if hard and tgt is BLOT and r.random() < .6:      # scratched out with the pen
            m = int(r.integers(7, 13)); pts = np.stack([np.linspace(a - .1 * w, b + .1 * w, m) + r.normal(0, .04 * w, m), np.where(np.arange(m) % 2, c - .05 * h, d + .05 * h) + r.normal(0, .06 * h, m)], 1); cv2.polylines(tgt, [np.int32(pts)], False, 1., max(3, int(1.5 * w / m)), cv2.LINE_AA); cv2.polylines(tgt, [np.int32(pts[::-1] + r.normal(0, .08 * w, pts.shape))], False, 1., max(3, int(1.3 * w / m)), cv2.LINE_AA)
        elif hard: cv2.ellipse(tgt, (int(cx), int((c + d) / 2)), (int(w * .62 + 3), int(h * .62 + 2)), r.uniform(-20, 20), 0, 360, 1., -1, cv2.LINE_AA)
        else: cv2.ellipse(tgt, (int(cx + r.choice([-1, 1]) * w * .55), int(c + h * r.uniform(.1, .9))), (max(2, int(w * .2)), max(2, int(h * .16))), 0, 0, 360, 1., -1, cv2.LINE_AA)
        if hard:
            for q2, bb in enumerate(e['B']):      # neighbours that vanish with it
                if bb[0].isdigit():
                    s = (slice(int(max(0, bb[2])), int(bb[4]) + 1), slice(int(bb[1]), int(bb[3]) + 1)); i0 = INK[s].sum() + 1e-6; gone = (INK[s] * np.maximum(MASK[s], BLOT[s])).sum() / i0
                    if gone > .72: bb = ('?',) + bb[1:]; e['B'][q2] = bb
                    elif gone > .3: e['bad'] = True      # neither clear nor hidden: never used as a training target
            t = list(e['t']); pos = [p for p, ch in enumerate(t) if ch.isdigit()]; bd = [bb for bb in e['B'] if bb[0].isdigit() or bb[0] == '?']
            if len(pos) == len(bd):
                for p, bb in zip(pos, bd): t[p] = bb[0]
                e['t2'] = ''.join(t)
            else: e['bad'] = True
    bad_rows = any(e.get('bad') for e in ent)
    # paper, printed lines, ink
    tint = np.array([r.uniform(222, 254), r.uniform(230, 254), r.uniform(222, 252)], np.float32); I = np.ones((H, W, 3), np.float32) * tint; I += (noise(r, H, W, int(r.uniform(40, 300)), r.uniform(0, 5)) + noise(r, H, W, 3, r.uniform(0, 3)))[..., None]
    RUL = np.zeros((H, W), np.float32); lw = max(1, int(r.uniform(1, 3.2) * SS)); lc = r.choice([25, 60, 100, 140]); lcol = np.array([lc + r.choice([0, 0, 60]), lc, lc], np.float32)
    for i in range(-2, n + 3): y = y0 + i * gap; cv2.line(RUL, (int(X0 if r.random() < .5 else 0), int(y)), (int(right), int(y + r.normal(0, 1.5))), 1., lw, cv2.LINE_AA)
    if r.random() < .94:
        for x in X: cv2.line(RUL, (int(x), 0), (int(x + r.normal(0, 1.5)), H), 1., lw, cv2.LINE_AA)
    RUL = np.maximum(RUL, PRT); I = I * (1 - .9 * RUL[..., None]) + lcol * .9 * RUL[..., None]
    if r.random() < .15: back = np.fliplr(np.roll(INK, int(r.integers(20, 200)), 0)); I = I * (1 - r.uniform(.04, .14) * back[..., None])      # writing showing through from the other side
    press = np.clip(.88 + noise(r, H, W, int(pen.h), .12), .45, 1) * r.uniform(.55, 1.); A = np.clip(INK * press, 0, 1); SM = cv2.GaussianBlur(A, (0, 0), max(3, pen.h * .28)) * 1.6 + .1 * MASK; A = np.maximum(A * (1 - MASK) + np.clip(SM, 0, .8) * MASK, BLOT * r.uniform(.8, 1))[..., None]; I = I * (1 - A) + pen.col * A
    if r.random() < .55:      # checker's ticks in other colours, over the figures
        T = np.zeros((H, W), np.float32); tc = np.array([[40, 40, 215], [60, 160, 40], [40, 110, 220]][int(r.integers(0, 3))], np.float32); js = [e for e in ent if e['k'] in ('qty', 'dec', 'pipe', 'total', 'money')]; tj = r.choice(['qty', 'pipe', 'dec']); off = r.uniform(-.3, 1.1)
        for e in js:
            if e['k'] != tj or r.random() < .12: continue
            x = e['x0'] + off * (e['x1'] - e['x0']) + r.normal(0, .1 * pen.h); y = e['y'] - pen.h * r.uniform(.2, .8); s = pen.h * r.uniform(.6, 1.2); t = max(2, int(pen.sw * r.uniform(.7, 1.2))); q = r.random()
            if q < .5: cv2.line(T, (int(x), int(y + s * .5)), (int(x + s * r.uniform(.3, .9)), int(y - s * .5)), .9, t, cv2.LINE_AA)
            elif q < .8: cv2.line(T, (int(x), int(y - s * .5)), (int(x + s * .8), int(y + s * .5)), .9, t, cv2.LINE_AA)
            else: cv2.polylines(T, [np.int32([(x, y), (x + s * .3, y + s * .4), (x + s, y - s * .5)])], False, .9, t, cv2.LINE_AA)
        I = I * (1 - .85 * T[..., None]) + tc * .85 * T[..., None]
    I = np.clip(I, 0, 255); I = cv2.resize(I, (W // SS, H // SS), interpolation=cv2.INTER_AREA)
    # scanner
    k = r.random(); f = r.uniform(.55, 1) if r.random() < .35 else 1
    if f < 1: h_, w_ = I.shape[:2]; I = cv2.resize(cv2.resize(I, None, fx=f, fy=f, interpolation=cv2.INTER_AREA), (w_, h_), interpolation=cv2.INTER_CUBIC)
    if r.random() < .5: I = cv2.GaussianBlur(I, (0, 0), r.uniform(.4, 1.0))
    if k < .22: I = np.repeat(I.mean(2, keepdims=True), 3, 2)
    if k < .06: g = I[..., 0]; I = np.repeat(np.where(g < cv2.GaussianBlur(g, (0, 0), 15) - r.uniform(12, 28), 20, 250)[..., None], 3, 2).astype(np.float32); I = cv2.GaussianBlur(I, (0, 0), .6)      # photocopy
    c = r.uniform(.75, 1.1); I = (I - 128) * c + 128 + r.uniform(-6, 10) + r.normal(0, r.uniform(0, 5), I.shape[:2])[..., None]; I = np.clip(I, 0, 255).astype(np.uint8); I = cv2.imdecode(cv2.imencode('.jpg', I, [1, int(r.uniform(45, 96))])[1], 1)
    if abs(q := r.normal(0, .12)) > .02: h_, w_ = I.shape[:2]; I = cv2.warpAffine(I, cv2.getRotationMatrix2D((w_ / 2, h_ / 2), q, 1), (w_, h_), borderValue=tuple(float(v) for v in tint))
    for e in ent:
        if 't2' in e and not e.get('bad'): rows[e['row']] = [e['t2'] if x == e['t'] and e['k'] != 'carry' and jj == col_of(rows[e['row']], e, F) else (x.replace(e['t'], e['t2']) if e['k'] in ('pipe', 'carry') and jj == 1 else x) for jj, x in enumerate(rows[e['row']])]
    s0 = int((ext) / SS); s1 = int((y0 + n * gap + dn) / SS); pic = I[s0:s1]; html = '<table>' + ''.join('<tr>' + ''.join(f'<td>{c}</td>' for c in o) + '</tr>' for o in rows) + '</table>'
    cells = []; g = gap / SS
    good = [e for e in ent if e['k'] not in ('word', 'ser') and not e.get('bad') and (sum(c.isdigit() for c in e['t']) >= 2)]
    for e in [good[i] for i in r.permutation(len(good))[:3]]:
        ys = [b[2] for b in e['B']] + [b[4] for b in e['B']]; m = (min(ys) + max(ys)) / 2 / SS + r.normal(0, .05) * g; hh = .56 * g; t = e.get('t2', e['t'])
        if e['k'] == 'pipe':
            sl = [i for i, b in enumerate(e['B']) if b[0] == '/']; cutc = sep.strip() or None
            if cutc != '/' or not sl or e['t'].count('/') != 1: continue
            b = e['B'][sl[-1]]; x0 = b[1] / SS - r.uniform(.2, 2.2) * pen.h / SS; x1 = X[e['j'] + 1] / SS + 8; t = t.split('/')[-1].strip()
        elif e['k'] == 'carry': x0 = e['x0'] / SS - r.uniform(2, 10); x1 = e['x1'] / SS + r.uniform(3, 60)
        else:
            a = X[e['j']]; x0 = min(a, e['x0']) / SS - r.uniform(2, 14); hi = e['j'] + (2 if e['j'] + 1 < len(F) and F[e['j'] + 1][1] == '+' else 1); nx = min(len(F), hi + int(r.integers(0, 3))); near = [z['x0'] for z in ent if z['row'] == e['row'] and z['x0'] > e['x0'] + 1 and z['k'] != 'word'] + [1e9]; x1 = min(max(X[min(hi, len(F))], e['x1']) / SS + 8 if nx == hi else X[nx] / SS + 8, min(near) / SS - 2); x1 = max(x1, e['x1'] / SS + 2)
        a = I[int(max(0, m - hh)):int(m + hh), int(max(0, x0)):int(min(I.shape[1], x1))]
        if a.shape[0] < 20 or a.shape[1] < 30: continue
        cells.append((up3(a), t))
    if r.random() < .12:      # an empty cell
        bl = [j for j, (w, k) in enumerate(F) if k == '']
        if bl: j = int(r.choice(bl)); i = int(r.integers(0, n)); m = (y0 + (i + .7) * gap) / SS; a = I[int(m - .56 * g):int(m + .56 * g), int(X[j] / SS):int(X[j + 1] / SS)]; cells.append((up3(a), 'EMPTY')) if a.shape[1] > 30 and not any(z['x1'] > X[j] + 3 and z['x0'] < X[j + 1] - 3 for z in ent if abs(z['row'] - i) <= 0) else None
    return pic, None if bad_rows else html, cells
def nzid(r, n): return str(r.integers(1, 10)) + ''.join(str(x) for x in r.integers(0, 10, n - 1))
def col_of(o, e, F):
    """index in the written-out row of the field that starts at ruled column e['j']"""
    j = 0
    for q, t in enumerate(o):
        if j == e['j']: return q
        j += 2 if j + 1 < len(F) and F[j + 1][1] == '+' and '.' in t else 1
    return -1
def up3(a): return cv2.copyMakeBorder(cv2.resize(a, None, fx=3, fy=3, interpolation=cv2.INTER_CUBIC), 30, 30, 30, 30, cv2.BORDER_CONSTANT, value=(255, 255, 255))
def job(a):
    global bank
    out, seeds, split = a; cv2.setNumThreads(1)
    if bank is None: bank = Bank(split)
    R = []; err = 0
    for s in seeds:
        try: pic, html, cells = strip(s)
        except Exception as e: err += 1; last = repr(e)[:200]; continue
        if html: f = f'{out}/s{s}.jpg'; cv2.imwrite(f, pic, [1, 95]); R.append({'img': f, 'q': PAGE, 'a': html, 'k': 'strip'})
        for i, (im, t) in enumerate(cells):
            f = f'{out}/c{s}_{i}.jpg'; cv2.imwrite(f, im, [1, 95]); old = s % 5 == 0 and '?' not in t; R.append({'img': f, 'q': NUM if old else CELL, 'a': ('UNREADABLE' if t == 'EMPTY' else t) if old else t, 'k': 'cell'})
    return R, err, last if err else ''
if __name__ == '__main__':
    from concurrent.futures import ProcessPoolExecutor
    out, n, seed, split = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]; wk = int(sys.argv[5]) if len(sys.argv) > 5 else 7; os.makedirs(out, exist_ok=True); t = time.time(); S = list(range(seed, seed + n)); E = 0; k = 0
    with ProcessPoolExecutor(wk) as ex, open(f'{out}/index.jsonl', 'w') as f:
        for R, e, l in ex.map(job, [(out, S[i:i + 20], split) for i in range(0, n, 20)]):
            E += e; k += len(R); [f.write(json.dumps(x, ensure_ascii=False) + '\n') for x in R]
            if l and E < 40: print('failed:', l)
    print(split, n, 'strips ->', k, 'examples, failures', E, round(time.time() - t, 1), 's')
