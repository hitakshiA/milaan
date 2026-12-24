"""A clerk's handwriting for the demo pages: the digits are strokes of real people (NIST SD19 and UCI pen digits, writers held back from all training), the words are open handwriting fonts.
Uses the page maker's own clerk class, gen.Pen, unchanged, with its made-up 1, 2 and 7 shapes (style17, style2) switched off: every digit here is a real person's stroke."""
import os, sys, numpy as np, cv2
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'page_maker'))      # a frozen copy of research/pipeline/tune/gen.py, so a later change there cannot change these pages
import gen as G
cv2.setNumThreads(1); SS = 2
MARKS = '.-/,+:()='
# samples left out by eye (see glyphs_try.py), because a careful person could take them for another digit. clerk seed: {digit: sample numbers dropped}
DROP = {19: {4: (0,), 5: (4,), 6: (0, 3, 8, 9, 10)}, 27: {7: (4,), 8: (6,)}, 18: {4: (3,), 5: (1, 2, 4, 6, 7, 8, 9, 10, 14, 15, 16, 17, 19), 1: (2, 5, 8, 20), 8: (19,)}, 5: {5: (3,), 8: (6,), 9: (1,)}, 3: {1: (19,), 4: (19,), 6: (2, 12), 8: (5, 6, 11, 12, 14, 19, 20), 9: (1, 2, 4, 6, 7, 9, 11, 12, 13, 17, 19, 21)}, 23: {0: (2, 8), 2: (0, 2, 3, 4, 7), 3: (1, 6, 8), 6: (0, 1, 5), 8: (2,), 9: (3,)}}
def bank():
    if G.bank is None: G.bank = G.Bank('val')      # the validation split only
    return G.bank
class Clerk:
    def __init__(s, seed, h, font, col, **k):
        bank(); s.r = np.random.default_rng(seed); p = s.p = G.Pen(s.r, h * SS); p.font = False; p.st = p.s2 = None; p.wordfont = True; p.tail = False; p.dot = 'base'; p.sw = max(p.sw, .1 * p.h); p.thick = max(p.thick, .12); p.fn = G.ImageFont.truetype(G.FD + font + '.ttf', p.fz); p.col = np.array(col, np.float32); s.h0 = p.h; p.pool = {d: np.array([g for j, g in enumerate(v[:22]) if j not in DROP.get(seed, {}).get(d, ())]) for d, v in p.pool.items()}; [setattr(p, a, b) for a, b in k.items()]
    def page(s, seed): s.r = s.p.r = np.random.default_rng(seed); return s
    def raw(s, L, t, x, y):
        """-> right edge, [boxes of the pieces]"""
        B = []; p = s.p
        for tok in t.split(' '):
            if not tok: continue
            n = len(B); strokes = all(c.isdigit() or c in MARKS for c in tok) and any(c.isdigit() for c in tok); x, b = p.draw(L, tok, x, y); B += b; want = len(tok) if strokes else 1
            assert len(b) >= want, ('a character was dropped', tok, t)
            x += p.h * s.r.uniform(.3, .5)
        return x - p.h * .4, B
    def width(s, t):
        q = s.r.bit_generator.state; tmp = np.zeros((int(s.p.h * 3), int(s.p.h * (len(t) * 1.7 + 4))), np.float32); e, _ = s.raw(tmp, t, s.p.h * .5, s.p.h * 2); s.r.bit_generator.state = q; return e - s.p.h * .5
    def write(s, L, t, x, y, room, align='left', least=.62, size=1.):
        """writes smaller when the box is tight, as people do. All in canvas pixels. -> box (x0, y0, x1, y1)"""
        p = s.p; p.h = s.h0 * size
        for _ in range(3):
            q = room / max(1, s.width(t))
            if q < 1: p.h *= q * .98
        assert p.h > least * s.h0, ('too small to read', t, p.h / s.h0)
        w = s.width(t); x = x if align == 'left' else x + (room - w) * (.5 if align == 'mid' else 1.); e, B = s.raw(L, t, x, y); p.h = s.h0
        return min(b[1] for b in B), min(b[2] for b in B), max(b[3] for b in B), max(b[4] for b in B)
def lay(I, INK, col, r, h, a=.92):
    """ink on paper: uneven pressure, never fully flat"""
    H, W = INK.shape; A = np.clip(INK * np.clip(.9 + G.noise(r, H, W, int(h), .1), .5, 1) * a, 0, 1)[..., None]; I *= 1 - A; I += np.asarray(col, np.float32) * A; return I
def tick(L, x, y, s, r, t):
    P = [(x, y), (x + .28 * s, y + .38 * s), (x + 1.15 * s, y - .62 * s)]; P = [(a + r.normal(0, .05 * s), b + r.normal(0, .05 * s)) for a, b in P]; cv2.polylines(L, [np.int32(P)], False, .9, t, cv2.LINE_AA)
def scribble(L, x, y, w, h, r, t):
    """A signature-like squiggle made from random waves. It spells nothing and belongs to nobody."""
    n = 420; u = np.linspace(0, 1, n); f = r.uniform(2.2, 7.); ph = r.uniform(0, 6); warp = u ** r.uniform(.75, 1.3); big = np.exp(-(u / r.uniform(.14, .24)) ** 2); amp = r.uniform(.08, .26) + r.uniform(.4, .8) * big + .22 * np.exp(-((u - r.uniform(.5, .8)) / .09) ** 2); jit = sum(r.uniform(.02, .07) * np.sin(2 * np.pi * r.uniform(5, 12) * u + r.uniform(0, 6)) for _ in range(3))
    X = x + w * (.08 + .84 * warp + (r.uniform(.02, .1) + r.uniform(.05, .2) * big) * np.sin(2 * np.pi * f * warp + ph + r.uniform(.8, 1.8)) + jit * .25); Y = y - h * (.34 + amp * np.cos(2 * np.pi * f * warp + ph) + jit * (1 - big)) - r.uniform(-.1, .25) * h * u
    cv2.polylines(L, [np.int32(np.stack([X, Y], 1))], False, .92, t, cv2.LINE_AA); v = np.linspace(0, 1, 40); q = np.stack([X[-1] + (x + w * r.uniform(.05, .35) - X[-1]) * v ** .8, Y[-1] + (y + h * r.uniform(.12, .3) - Y[-1]) * np.sin(v * np.pi / 2) ** 2], 1); q = np.concatenate([q, np.stack([q[-1, 0] + v * w * r.uniform(.5, .9), q[-1, 1] - v * h * r.uniform(.05, .25)], 1)]); cv2.polylines(L, [np.int32(q)], False, .9, t, cv2.LINE_AA)
def words(L, t, x, y, size, font='Poppins-Regular', anchor='ls', v=1., wght=None):
    """printed words into a layer, canvas pixels"""
    from PIL import Image, ImageDraw
    f = G.ImageFont.truetype(G.FD + font + '.ttf', int(size)); 
    if wght: f.set_variation_by_axes([wght])
    b = f.getbbox(t, anchor=anchor); im = Image.new('L', (int(b[2] - b[0]) + 6, int(b[3] - b[1]) + 6), 0); ImageDraw.Draw(im).text((3 - b[0], 3 - b[1]), t, font=f, fill=255, anchor=anchor); G.paste(L, np.asarray(im, np.float32) / 255 * v, x + b[0] - 3, y + b[1] - 3); return x + b[0], y + b[1], x + b[2], y + b[3]
def stamp(size, ring, middle, r):
    """a round rubber stamp as a layer of ink, 0 to 1"""
    from PIL import Image, ImageDraw
    n = int(size); L = np.zeros((n, n), np.float32); c = n / 2; t = max(2, n // 90); cv2.circle(L, (n // 2, n // 2), int(n * .47), 1., t * 2, cv2.LINE_AA); cv2.circle(L, (n // 2, n // 2), int(n * .33), 1., t, cv2.LINE_AA); f = G.ImageFont.truetype(G.FD + 'Poppins-Medium.ttf', int(n * .088)); txt = ring + '  *  '; tw = sum(f.getlength(ch) for ch in txt); R = n * .375; a = -np.pi * .5
    for ch in txt:
        w = f.getlength(ch) / tw * 2 * np.pi; m = a + w / 2; im = Image.new('L', (int(n * .16),) * 2, 0); ImageDraw.Draw(im).text((n * .08, n * .08), ch, font=f, fill=255, anchor='mm'); q = np.asarray(im.rotate(-np.degrees(m) - 90, resample=Image.BICUBIC), np.float32) / 255; G.paste(L, q, c + R * 1.06 * np.cos(m) - q.shape[1] / 2, c + R * 1.06 * np.sin(m) - q.shape[0] / 2); a += w
    for i, t_ in enumerate(middle): words(L, t_, c, c + (i - (len(middle) - 1) / 2) * n * .11, n * .085, 'Poppins-Medium', 'mm')
    M = cv2.getRotationMatrix2D((c, c), r.uniform(-28, 28), 1); L = cv2.warpAffine(L, M, (n, n)); return L * np.clip(.78 + G.noise(r, n, n, max(4, n // 14), .2) + G.noise(r, n, n, 3, .1), .25, 1)
def box_stamp(w, h, lines, r):
    L = np.zeros((int(h), int(w)), np.float32); cv2.rectangle(L, (4, 4), (int(w) - 5, int(h) - 5), 1., max(2, int(h // 40)), cv2.LINE_AA)
    for i, t in enumerate(lines): words(L, t, w / 2, h * (i + .5) / len(lines) * .84 + h * .08, h / len(lines) * .5, 'Poppins-Medium', 'mm')
    p = int(w * .2); L = np.pad(L, p); H, W = L.shape; L = cv2.warpAffine(L, cv2.getRotationMatrix2D((W / 2, H / 2), r.uniform(-9, 9), 1), (W, H)); return L * np.clip(.8 + G.noise(r, H, W, 20, .2) + G.noise(r, H, W, 3, .1), .25, 1)
