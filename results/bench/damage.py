"""Own stress set for Track 3: the same twelve book pages, damaged in seven ways at three strengths. The answer key stays the same, so every wrong figure that is accepted shows.
usage: damage.py in_folder out_folder      writes out_folder/<kind><strength>/<same file names>"""
import sys, os, cv2, numpy as np
from concurrent.futures import ProcessPoolExecutor

def noise(sh, scale, r):      # smooth random field, 0 to 1
    h, w = sh[:2]; n = r.random((max(2, h // scale), max(2, w // scale))).astype(np.float32); return cv2.resize(n, (w, h), interpolation=cv2.INTER_CUBIC).clip(0, 1)
def small(im, s, r):          # scanned at a low resolution and saved small
    m = [1100, 850, 680][s - 1]; z = m / max(im.shape[:2]); a = cv2.resize(im, None, fx=z, fy=z, interpolation=cv2.INTER_AREA); return cv2.imdecode(cv2.imencode('.jpg', a, [1, [70, 55, 45][s - 1]])[1], 1)
def blur(im, s, r):           # phone moved, or out of focus
    k = [5, 9, 13][s - 1] * max(im.shape[:2]) // 2200 | 1; a = np.zeros((k, k), np.float32); cv2.line(a, (0, k // 2 - r.integers(0, k // 3 + 1)), (k - 1, k // 2 + r.integers(0, k // 3 + 1)), 1, 1); a /= a.sum(); return cv2.GaussianBlur(cv2.filter2D(im, -1, a), (0, 0), [.8, 1.4, 2.][s - 1])
def copy(im, s, r):           # photocopy of a photocopy: hard contrast, dirt, broken strokes
    g = cv2.cvtColor(im, cv2.COLOR_BGR2GRAY).astype(np.float32)
    for _ in range(s):
        g = cv2.GaussianBlur(g, (0, 0), .9); bg = cv2.GaussianBlur(g, (0, 0), 40); g = 255 / (1 + np.exp(-(g / bg - .82) * 22)); g += r.normal(0, 9, g.shape); d = r.random(g.shape); g[d < .0009] = 0; g[d > .9985] = 255; g = g.clip(0, 255).astype(np.float32)
    return cv2.cvtColor(g.astype(np.uint8), cv2.COLOR_GRAY2BGR)
def fold(im, s, r):           # folded, bent and photographed at an angle in bad light
    h, w = im.shape[:2]; y, x = np.mgrid[0:h, 0:w].astype(np.float32); a = [.004, .008, .013][s - 1] * w; mx = x + a * np.sin(y / h * 7 + r.random() * 6) ; my = y + a * np.sin(x / w * 6 + r.random() * 6); o = cv2.remap(im, mx, my, cv2.INTER_LINEAR, borderValue=(190, 195, 200)); d = [.02, .045, .07][s - 1]
    q = np.float32([[0, 0], [w, 0], [w, h], [0, h]]); p = q + np.float32([[r.uniform(0, d) * w * sx, r.uniform(0, d) * h * sy] for sx, sy in ((1, 1), (-1, 1), (-1, -1), (1, -1))]); o = cv2.warpPerspective(o, cv2.getPerspectiveTransform(q, p), (w, h), borderValue=(95, 105, 110)); L = 1 - [.25, .45, .6][s - 1] * noise(im.shape, 700, r)
    for f in (.33, .66): c = int(h * f + r.integers(-40, 40)); L *= 1 - .3 * np.exp(-((y - c) / (6 + 4 * s)) ** 2)
    return (o * L[..., None]).clip(0, 255).astype(np.uint8)
def stain(im, s, r):          # tea, damp and ink over part of the page
    h, w = im.shape[:2]; o = im.astype(np.float32)
    for _ in range(2 * s):
        c = (int(r.uniform(.1, .9) * w), int(r.uniform(.15, .85) * h)); m = np.zeros((h, w), np.float32); cv2.ellipse(m, c, (int(r.uniform(.05, .13) * w), int(r.uniform(.03, .08) * h)), r.uniform(0, 180), 0, 360, 1, -1); m = cv2.GaussianBlur(m, (0, 0), 9) * (.55 + .45 * noise(im.shape, 60, r)); e = np.abs(cv2.Laplacian(cv2.GaussianBlur(m, (0, 0), 6), cv2.CV_32F)); m = m * [.35, .5, .62][s - 1] + (e / (e.max() + 1e-6)) * .25; o *= 1 - m[..., None] * np.float32([.75, .5, .32])
    if s == 3: c = (int(r.uniform(.35, .8) * w), int(r.uniform(.3, .7) * h)); cv2.circle(o, c, int(.018 * w), (70, 35, 25), -1)
    return o.clip(0, 255).astype(np.uint8)
def fade(im, s, r):           # sun-bleached pen
    a = [.55, .38, .26][s - 1]; bg = cv2.medianBlur(cv2.resize(im, None, fx=.12, fy=.12, interpolation=cv2.INTER_AREA), 31); bg = cv2.resize(bg, (im.shape[1], im.shape[0]), interpolation=cv2.INTER_CUBIC).astype(np.float32); m = (a + .25 * (noise(im.shape, 400, r) - .5))[..., None].clip(.12, 1); return (bg + (im - bg) * m + r.normal(0, 3.5, im.shape)).clip(0, 255).astype(np.uint8)
def scrawl(im, s, r):         # ticks, a rubber stamp and pen strokes of the checker across the figures
    h, w = im.shape[:2]; o = im.copy(); red = (45, 35, 190)
    for _ in range(4 * s): x, y = int(r.uniform(.3, .92) * w), int(r.uniform(.15, .9) * h); z = int(w * r.uniform(.012, .025)); cv2.polylines(o, [np.int32([[x, y], [x + z, y + z], [x + 3 * z, y - 2 * z]])], False, red, max(2, w // 700), cv2.LINE_AA)
    for _ in range(s): c = (int(r.uniform(.3, .85) * w), int(r.uniform(.25, .8) * h)); L = o.copy(); R = int(.055 * w); cv2.circle(L, c, R, (150, 60, 90), max(3, w // 400), cv2.LINE_AA); cv2.circle(L, c, int(.72 * R), (150, 60, 90), max(2, w // 800), cv2.LINE_AA); cv2.putText(L, 'CHECKED', (c[0] - int(.62 * R), c[1] + int(.1 * R)), cv2.FONT_HERSHEY_DUPLEX, R / 95, (150, 60, 90), max(1, w // 900), cv2.LINE_AA); o = cv2.addWeighted(L, .62, o, .38, 0)
    return o
KINDS = dict(small=small, blur=blur, copy=copy, fold=fold, stain=stain, fade=fade, scrawl=scrawl)
def one(a):
    i, k, s, src, dst = a; im = cv2.imread(src); os.makedirs(os.path.dirname(dst), exist_ok=True); cv2.imwrite(dst, KINDS[k](im, s, np.random.default_rng(1000 * s + 17 * i + sum(map(ord, k)))), [1, 90]); return dst
if __name__ == '__main__':
    F = sorted(f for f in os.listdir(sys.argv[1]) if f.lower().endswith(('.jpg', '.png'))); W = [(i, k, s, f'{sys.argv[1]}/{f}', f'{sys.argv[2]}/{k}{s}/{f}') for k in KINDS for s in (1, 2, 3) for i, f in enumerate(F)]
    with ProcessPoolExecutor(5) as ex: print(len(list(ex.map(one, W, chunksize=2))), 'pictures')
