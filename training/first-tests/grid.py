"""Find the printed ruling of a measurement-book page: straighten it, then return column and row boundaries."""
import cv2, numpy as np
def trim(im):
    g = cv2.resize(cv2.cvtColor(im, cv2.COLOR_BGR2GRAY), (170, 170 * im.shape[0] // im.shape[1])); k = im.shape[1] / 170
    ys = np.where(g.mean(1) > 90)[0]; xs = np.where(g.mean(0) > 90)[0]
    return im[int(ys[0] * k):int((ys[-1] + 1) * k), int(xs[0] * k):int((xs[-1] + 1) * k)] if len(ys) and len(xs) else im
def ink(im):
    g = cv2.cvtColor(im, cv2.COLOR_BGR2GRAY); return cv2.adaptiveThreshold(g, 255, cv2.ADAPTIVE_THRESH_MEAN_C, cv2.THRESH_BINARY_INV, 41, 11)
def lines(b, axis, frac, size):
    """Ruled lines as (position, start, end); axis 0 = horizontal."""
    h, w = b.shape; L = int(size * (w if axis == 0 else h)); k = np.ones((1, L) if axis == 0 else (L, 1), np.uint8)
    m = cv2.dilate(cv2.morphologyEx(cv2.dilate(b, np.ones((3, 1) if axis == 0 else (1, 3), np.uint8)), cv2.MORPH_OPEN, k), np.ones((5, 1) if axis == 0 else (1, 5), np.uint8))
    n, _, st, ce = cv2.connectedComponentsWithStats(m); r = []
    for i in range(1, n):
        x, y, ww, hh, _ = st[i]; r.append((ce[i][1], x, x + ww) if axis == 0 else (ce[i][0], y, y + hh))
    r.sort(); out = []
    for p, a, z in r:
        if out and p - out[-1][0] < .008 * h: q = out[-1]; out[-1] = ((q[0] + p) / 2, min(q[1], a), max(q[2], z), q[3] + z - a)
        else: out.append((p, a, z, z - a))
    return [(p, a, z) for p, a, z, t in out if t > frac * (w if axis == 0 else h)]
def straighten(im):
    b = ink(im); h, w = b.shape; seg = cv2.HoughLinesP(b, 1, np.pi / 1440, 300, minLineLength=int(.25 * w), maxLineGap=12); a = []
    if seg is not None:
        for x1, y1, x2, y2 in seg.reshape(-1, 4):
            t = np.degrees(np.arctan2(y2 - y1, x2 - x1))
            if abs(t) < 6: a.append(t)
    t = float(np.median(a)) if a else 0.
    if abs(t) < .05: return im, 0.
    M = cv2.getRotationMatrix2D((w / 2, h / 2), t, 1); return cv2.warpAffine(im, M, (w, h), flags=cv2.INTER_CUBIC, borderValue=(255, 255, 255)), t
def grid(im):
    im, t = straighten(trim(im)); b = ink(im); H = lines(b, 0, .35, .06); V = lines(b, 1, .22, .03); return im, t, H, V
def fill(H):
    """Rows are evenly spaced; add the ones the ink hid. Returns y positions of the data area."""
    y = [p for p, *_ in H]
    if len(y) < 6: return y
    d = np.diff(y); s = float(np.median([x for x in d if x > 20])); out = [y[0]]
    for a, b in zip(y, y[1:]):
        k = round((b - a) / s)
        if k > 1 and abs((b - a) / s - k) < .28: out += [a + (b - a) * i / k for i in range(1, k)]
        out.append(b)
    return out
if __name__ == '__main__':
    import sys
    for f in sys.argv[2:]:
        im, t, H, V = grid(cv2.imread(f)); Y = fill(H); v = im.copy()
        for y in Y: cv2.line(v, (0, int(y)), (v.shape[1], int(y)), (0, 0, 255), 3)
        for x, a, z in V: cv2.line(v, (int(x), int(a)), (int(x), int(z)), (255, 0, 0), 5)
        n = f.split('/')[-1][:20]; cv2.imwrite(f'{sys.argv[1]}/grid_{n}.png', cv2.resize(v, None, fx=.42, fy=.42, interpolation=cv2.INTER_AREA)); print(n, 'tilt', round(t, 2), 'rows', len(H), '->', len(Y), 'gap', round(float(np.median(np.diff(Y))), 1) if len(Y) > 1 else None, 'cols', [int(x) for x, *_ in V])
