"""What a phone or an office scanner does to a flat page. Every bend is a plain formula, so each figure's box can be followed exactly from the flat page to the picture."""
import numpy as np, cv2
from ink import G
CLEAR = []      # flat boxes of the printed figures: no speck of dirt may land beside one and look like a decimal point
class Warp:
    """flat page -> picture. curl moves a point up by c(x); then a plane tilt (homography)."""
    def __init__(s, H, curl=None, size=None): s.H = np.float64(H); s.c = curl or (lambda x: 0 * x); s.size = size
    def fwd(s, P):
        P = np.float64(P); q = np.stack([P[:, 0], P[:, 1] - s.c(P[:, 0]), np.ones(len(P))], 1) @ s.H.T; return q[:, :2] / q[:, 2:]
    def back(s):
        W, H = s.size; x, y = np.meshgrid(np.arange(W, dtype=np.float64), np.arange(H, dtype=np.float64)); K = np.linalg.inv(s.H); w = K[2, 0] * x + K[2, 1] * y + K[2, 2]; a = (K[0, 0] * x + K[0, 1] * y + K[0, 2]) / w; b = (K[1, 0] * x + K[1, 1] * y + K[1, 2]) / w; return a.astype(np.float32), (b + s.c(a)).astype(np.float32)
    def box(s, b, shape):
        """flat box in pixels -> four corners and the upright box around it, as fractions of the picture"""
        x0, y0, x1, y1 = b; u = np.linspace(0, 1, 9); E = np.concatenate([np.stack([x0 + u * (x1 - x0), y0 + 0 * u], 1), np.stack([x0 + u * (x1 - x0), y1 + 0 * u], 1)]); W, H = s.size; Q = s.fwd([(x0, y0), (x1, y0), (x1, y1), (x0, y1)]) / (W, H); E = s.fwd(E) / (W, H); f = lambda v: round(float(np.clip(v, 0, 1)), 5)
        return dict(box=[f(E[:, 0].min()), f(E[:, 1].min()), f(E[:, 0].max()), f(E[:, 1].max())], quad=[[f(a), f(c)] for a, c in Q], flat_box=[f(x0 / shape[1]), f(y0 / shape[0]), f(x1 / shape[1]), f(y1 / shape[0])])
def desk(r, H, W):
    """a table top out of focus: laminate, wood or cloth"""
    k = r.integers(0, 3); c = np.array([[88, 116, 150], [120, 124, 122], [70, 82, 104]][k], np.float32); I = np.ones((H, W, 3), np.float32) * c; g = G.noise(r, H, W, 90, 7); g += cv2.resize(r.normal(0, 1, (H // 5 + 1, 6)).astype(np.float32), (W, H), interpolation=cv2.INTER_CUBIC) * (6 if k != 1 else 1); return I + g[..., None]
def photo(I, seed, tilt=.02, turn=0., curl=0., spine=None, dark=.2, blur=.7, shade=None, grey=False, cream=(214, 232, 238), width=1800, noise=3.5, q=88, spot=.0):
    """a phone photo. spine='left'/'right' shows an open book with its neighbour page."""
    r = np.random.default_rng(seed); h, w = I.shape[:2]; W = width; m = .05 * W; k = (W - 2 * m) / w; H = int(h * k + 2 * m); j = lambda: r.uniform(-1, 1) * tilt * W; src = np.float32([(0, 0), (w, 0), (w, h), (0, h)]); f = r.choice([-1, 1]); s = tilt * W * .9
    dst = np.float32([(m + max(0, f) * s + j() * .3, m + j() * .4), (W - m - max(0, f) * s + j() * .3, m + j() * .4), (W - m - max(0, -f) * s + j() * .3, H - m + j() * .4), (m + max(0, -f) * s + j() * .3, H - m + j() * .4)])
    if turn: M = cv2.getRotationMatrix2D((W / 2, H / 2), turn, 1 - abs(turn) * .012); dst = np.float32((M @ np.c_[dst, np.ones(4)].T).T)
    e = r.uniform(.12, .2); A = curl * h; c = None if not curl else (lambda x: A * np.exp(-np.clip((x if spine == 'left' else w - x) / w, -.3, 2) / e) * -1 + .25 * A * np.sin(np.pi * np.clip(x / w, -.2, 1.2)))
    wp = Warp(cv2.getPerspectiveTransform(src, dst), c, (W, H)); a, b = wp.back(); O = cv2.remap(I, a, b, cv2.INTER_AREA if k < .5 else cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE); D = desk(r, H, W); ins = np.clip(np.minimum(np.minimum(a, w - a), np.minimum(b, h - b)) * k + .5, 0, 1); far = np.clip(np.minimum(np.minimum(a, w - a), np.minimum(b, h - b)), -200, 0); D *= (1 - .45 * np.exp(far / 26))[..., None]
    if spine:      # the page across the fold
        u = -a if spine == 'left' else a - w; on = ((u > 0) & (b > 0) & (b < h)).astype(np.float32); on = cv2.GaussianBlur(on, (0, 0), 1); D = D * (1 - on[..., None]) + np.float32(cream) * (.62 + .3 * np.clip(u / (.12 * w), 0, 1))[..., None] * on[..., None]
    O = O * ins[..., None] + D * (1 - ins[..., None]); x, y = np.meshgrid(np.linspace(0, 1, W, dtype=np.float32), np.linspace(0, 1, H, dtype=np.float32))
    if spine: u = np.clip((a if spine == 'left' else w - a) / w, 0, 1); O *= (1 - .42 * np.exp(-u / .055) - .1 * np.exp(-u / .2))[..., None]
    t = r.uniform(0, 2 * np.pi) if shade is None else shade; g = (x - .5) * np.cos(t) + (y - .5) * np.sin(t); O *= np.clip(1 - dark * (g + .5) - .1 * dark * G.noise(r, H, W, 500, 1), .3, 1.1)[..., None]
    if spot: cx, cy = r.uniform(.1, .9), r.uniform(.75, 1.05); d = ((x - cx) / .5) ** 2 + ((y - cy) / .3) ** 2; O *= (1 - spot * np.exp(-d))[..., None]      # shadow of the hand and phone
    if grey: O = np.repeat(O @ np.float32([.114, .587, .299])[..., None], 3, 2)
    if blur: O = cv2.GaussianBlur(O, (0, 0), blur)
    O = O * 1.02 + r.normal(0, noise, (H, W, 1)).astype(np.float32) + r.normal(0, noise * .4, (H, W, 3)).astype(np.float32); return np.clip(O, 0, 255).astype(np.uint8), wp, q
def scan(I, seed, turn=.5, grey=False, dirt=.5, fold=None, edge=.6, contrast=1.05, width=1654, q=85, blur=.55, dots=0):
    """an office scanner or a photocopier"""
    r = np.random.default_rng(seed); h, w = I.shape[:2]; k = width / w; W, H = width, int(round(h * k)); M = np.eye(3); M[:2] = cv2.getRotationMatrix2D((w / 2, h / 2), turn, 1); M = np.diag([k, k, 1]) @ M; wp = Warp(M, None, (W, H)); I = I.copy()
    if fold:
        y = np.arange(h, dtype=np.float32)[:, None]
        for f in np.atleast_1d(fold): d = (y / h - f) * h + 3 * np.sin(np.arange(w, dtype=np.float32) / w * 7)[None]; I *= (1 - .17 * np.exp(-(d / 5) ** 2) - .055 * np.exp(-np.abs(d - 14) / 34) * (d > 0))[..., None]; I += 22 * np.exp(-((d + 7) / 5) ** 2)[..., None]
    a, b = wp.back(); O = cv2.remap(I, a, b, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=(205, 208, 208) if not grey else (120, 120, 120)); x = np.arange(W, dtype=np.float32)[None] / W; O *= (1 - edge * .5 * np.exp(-x / .012) - edge * .12 * np.exp(-(1 - x) / .03))[..., None]
    if grey: g = O @ np.float32([.114, .587, .299]); g = cv2.GaussianBlur(g, (0, 0), .5); g = (g - 128) * 1.22 + 138 + G.noise(r, H, W, 260, 5); O = np.repeat(g[..., None], 3, 2)
    n = int(dirt * 120)
    B = [(*wp.fwd([(b[0], b[1])])[0] - 26, *wp.fwd([(b[2], b[3])])[0] + 26) for b in CLEAR]
    for _ in range(n):
        x_, y_, z, c = r.integers(0, W), r.integers(0, H), int(r.integers(1, 3)), float(r.uniform(60, 170))
        if not any(b[0] < x_ < b[2] and b[1] < y_ < b[3] for b in B): cv2.circle(O, (int(x_), int(y_)), z, (c, c, c), -1, cv2.LINE_AA)
    if dots: [cv2.circle(O, (int(.032 * W), int(H * v)), int(.013 * W), (70., 70., 72.), -1, cv2.LINE_AA) for v in (.36, .64)]      # punch holes
    O = cv2.GaussianBlur(O, (0, 0), blur) if blur else O; O = (O - 128) * contrast + 128 + r.normal(0, 2.4, (H, W, 1)).astype(np.float32); return np.clip(O, 0, 255).astype(np.uint8), wp, q
