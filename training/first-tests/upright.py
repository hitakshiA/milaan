"""Which way up is the page? Printed headings are small and sharp, so vote with Tesseract's orientation test and with how many printed words it finds each way. Returns degrees to turn clockwise. Reading is still Patram's job."""
import cv2, numpy as np, os, re, subprocess, tempfile; from concurrent.futures import ThreadPoolExecutor
os.environ['OMP_THREAD_LIMIT'] = '1'
W = set('measurement book number length breadth depth contents quantity total rate date page name work description brought forward carried item reference last dimensions contractor nature agency commencement serial full etc from to order and of rule the for with providing cement concrete no amount'.split())
def turned(im, d): return im if d == 0 else cv2.rotate(im, {90: cv2.ROTATE_90_CLOCKWISE, 180: cv2.ROTATE_180, 270: cv2.ROTATE_90_COUNTERCLOCKWISE}[d])
def words(a):
    with tempfile.NamedTemporaryFile(suffix='.png') as f:
        cv2.imwrite(f.name, a)
        try: t = subprocess.run(['tesseract', f.name, '-', '--psm', '11', '-l', 'eng', 'tsv'], capture_output=True, text=True, timeout=30).stdout
        except subprocess.TimeoutExpired: return 0
    s = 0
    for l in t.splitlines()[1:]:
        c = l.split('\t')
        if len(c) > 11 and float(c[10]) > 30: w = re.sub(r'[^a-z]', '', c[11].lower()); s += (len(w) if w in W and len(w) > 2 else 0) * float(c[10]) / 100
    return s
def upright(im):
    k = 1800 / max(im.shape[:2]); im = cv2.resize(im, None, fx=k, fy=k, interpolation=cv2.INTER_AREA if k < 1 else cv2.INTER_CUBIC); g = cv2.cvtColor(im, cv2.COLOR_BGR2GRAY)
    s = {d: words(turned(g, d)) for d in (0, 90, 180, 270)}; b = max(s, key=s.get); o = sorted(s.values()); return b, o[-1] >= 1.5 * o[-2] + 3, {k: round(v, 1) for k, v in s.items()}
def tilt(im):
    """Small tilt left after the quarter turn, from the longest straight lines on the page (printed ruling)."""
    k = 1400 / max(im.shape[:2]); g = cv2.cvtColor(cv2.resize(im, None, fx=k, fy=k, interpolation=cv2.INTER_AREA if k < 1 else cv2.INTER_CUBIC), cv2.COLOR_BGR2GRAY)
    b = cv2.adaptiveThreshold(g, 255, cv2.ADAPTIVE_THRESH_MEAN_C, cv2.THRESH_BINARY_INV, 31, 9); seg = cv2.HoughLinesP(b, 1, np.pi / 720, 120, minLineLength=140, maxLineGap=6)
    if seg is None: return 0.
    v = seg.reshape(-1, 4).astype(float); a = (np.degrees(np.arctan2(v[:, 3] - v[:, 1], v[:, 2] - v[:, 0])) + 45) % 90 - 45; L = np.hypot(v[:, 2] - v[:, 0], v[:, 3] - v[:, 1]); ok = abs(a) < 35
    if not ok.any(): return 0.
    h, e = np.histogram(a[ok], bins=140, range=(-35, 35), weights=L[ok] ** 2); h = np.convolve(h, [1, 2, 1], 'same'); c = (e[h.argmax()] + e[h.argmax() + 1]) / 2; m = ok & (abs(a - c) < 1.5); return float(np.average(a[m], weights=L[m] ** 2))
def spin(im, t):
    h, w = im.shape[:2]; M = cv2.getRotationMatrix2D((w / 2, h / 2), t, 1); c, s = abs(M[0, 0]), abs(M[0, 1]); W2, H2 = int(h * s + w * c), int(h * c + w * s); M[0, 2] += W2 / 2 - w / 2; M[1, 2] += H2 / 2 - h / 2
    return cv2.warpAffine(im, M, (W2, H2), flags=cv2.INTER_CUBIC, borderValue=(255, 255, 255))
def fix(im):
    """Upright, then level. A big tilt can hide the headings, so if no way up is clear, level first and vote again."""
    b, sure, s = upright(im); t0 = 0.
    if not sure:
        t0 = tilt(im); im2 = spin(im, t0); b2, sure2, s2 = upright(im2)
        if max(s2.values()) > max(s.values()): return turned(im2, b2), b2, t0, sure2, s2      # already level; the white corners would fool a second pass
    im = turned(im, b); t = tilt(im); im = spin(im, t) if abs(t) > .3 else im; return im, b, t, sure, s
if __name__ == '__main__':
    import sys, glob, collections
    jobs = [(f, r) for f in sorted(sys.argv[1:]) for r in (0, 90, 180, 270)]
    def go(j):
        f, r = j; b, sure, s = upright(turned(cv2.imread(f), r)); return f.split('/')[-1][:14], r, (r + b) % 360, sure, s
    with ThreadPoolExecutor(6) as ex: out = list(ex.map(go, jobs))
    for n in dict.fromkeys(o[0] for o in out): v = [o for o in out if o[0] == n]; print(n, [(o[2], o[3]) for o in v], v[0][4])
