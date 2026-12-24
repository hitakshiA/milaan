"""Sheet of candidate clerks, to pick readable ones by eye. usage: clerks_try.py first_seed out.png"""
import sys, numpy as np, cv2, ink; a = int(sys.argv[1]); n = 14; L = np.zeros((n * 230, 3300), np.float32)
for i in range(n):
    c = ink.Clerk(a + i, 30, 'Kalam-Light', (150, 60, 30)); y = i * 230 + 90
    for k in range(2): c.write(L, '0123456789  1177  4949  35.60  184.36  0.070  27.38', 260, y + k * 100, 2900)
    ink.words(L, f'{a + i} w{c.p.w}', 10, y, 40)
cv2.imwrite(sys.argv[2], cv2.resize(255 - (L * 255), None, fx=.5, fy=.5, interpolation=cv2.INTER_AREA))
