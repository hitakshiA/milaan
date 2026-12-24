"""UCI pen-digit strokes (CC BY 4.0, 44 writers in Turkey) -> 128 px glyphs beside the NIST bank. Many of these writers flag the 1 and cross the 7, which NIST writers rarely do.
usage: penbank.py folder_with_tra.txt_tes.txt out.npz [sheet.png]"""
import sys, re, numpy as np, cv2
def read(f, off):
    d = w = None; S = []; on = False
    for l in open(f, errors='ignore'):
        l = l.strip()
        if l.startswith('.SEGMENT'):
            if d is not None and S: yield d, w, S
            d = int(re.search(r'"(\d)"', l)[1]); S = []; on = False; w = None
        elif l.startswith('.COMMENT') and d is not None and w is None: w = off + int(l.split()[2])
        elif l.startswith('.PEN_DOWN'): on = True; S.append([])
        elif l.startswith('.PEN_UP'): on = False
        elif on and l and l[0] in '-0123456789': S[-1].append([float(v) for v in l.split()[:2]])
    if d is not None and S: yield d, w, S
def draw(S, h=96, t=9):
    P = np.concatenate([np.array(s) for s in S if s]); a, b = P.min(0), P.max(0); k = min(h / max(1, b[1] - a[1]), 112 / max(1, b[0] - a[0])); im = np.zeros((512, 512), np.uint8); o = (128 - (b - a) * k) / 2
    for s in S:
        q = np.array(s, float)
        if not len(q): continue
        q = (q - a) * k + o; q[:, 1] = 128 - q[:, 1]
        if len(q) > 2: u = np.linspace(0, len(q) - 1, len(q) * 4); q = np.stack([np.interp(u, np.arange(len(q)), cv2.GaussianBlur(q[:, j].reshape(-1, 1).astype(np.float32), (1, 3), 0, borderType=cv2.BORDER_REPLICATE)[:, 0]) for j in (0, 1)], 1)
        cv2.polylines(im, [np.int32(q * 4 * 16)], False, 255, t * 4, cv2.LINE_AA, 4) if len(q) > 1 else cv2.circle(im, tuple(np.int32(q[0] * 4)), t * 2, 255, -1)
    return cv2.resize(im, (128, 128), interpolation=cv2.INTER_AREA) > 127, (b[1] - a[1])
if __name__ == '__main__':
    G, C, W, H = [], [], [], []
    for f, off in (('tra.txt', 100000), ('tes.txt', 200000)):
        for d, w, S in read(sys.argv[1] + '/' + f, off): g, h = draw(S); G.append(np.packbits(g)); C.append(48 + d); W.append(w or off); H.append(h)
    W = np.array(W); print(len(G), 'glyphs', len(set(W)), 'writers'); np.savez(sys.argv[2], G=np.array(G), c=np.array(C, np.uint8), w=W, h=np.array(H, np.float32))
    if len(sys.argv) > 3:
        ws = sorted(set(W)); sh = np.full((len(ws) * 66, 20 * 66), 255, np.uint8); C = np.array(C)
        for i, w in enumerate(ws):
            for j, d in enumerate((1, 1, 1, 1, 7, 7, 7, 7, 2, 2, 2, 9, 9, 9, 4, 4, 0, 6, 8, 5)):
                ix = np.nonzero((W == w) & (C == 48 + d))[0]
                if len(ix): sh[i * 66 + 1:i * 66 + 65, j * 66 + 1:j * 66 + 65] = 255 - cv2.resize(np.unpackbits(G[ix[(j * 3) % len(ix)]]).reshape(128, 128) * 255, (64, 64), interpolation=cv2.INTER_AREA)
        cv2.imwrite(sys.argv[3], sh)
