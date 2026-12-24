"""Every digit sample one clerk may use, with its number, so doubtful ones can be left out by eye. usage: glyphs_try.py out.png seed..."""
import sys, numpy as np, cv2, ink
S = []
for seed in map(int, sys.argv[2:]):
    c = ink.Clerk(seed, 30, 'Kalam-Light', (0, 0, 0)); L = np.zeros((10 * 76 + 30, 24 * 80), np.float32); ink.words(L, f'clerk {seed} writer {c.p.w} own17={bool(c.p.st)}', 5, 22, 20)
    for d in range(10):
        ink.words(L, str(d), 4, 30 + d * 76 + 50, 26)
        for j, i in enumerate(c.p.pool[d][:22]):
            g = ink.G.bank.crop(i); k = 52 / g.shape[0]; ink.G.paste(L, cv2.resize(g, (max(2, int(min(50, g.shape[1] * k))), 52), interpolation=cv2.INTER_AREA), 40 + j * 80, 32 + d * 76); ink.words(L, str(j), 40 + j * 80 + 54, 30 + d * 76 + 20, 15)
    S.append(L)
cv2.imwrite(sys.argv[1], (255 - np.concatenate(S) * 255).astype(np.uint8))
