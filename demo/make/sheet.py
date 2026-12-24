"""Contact sheet of finished pages. usage: sheet.py out.jpg columns width files..."""
import sys, cv2, numpy as np
o, n, w = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); T = []
for f in sys.argv[4:]:
    if f.endswith('.pdf'):      # our own PDFs hold plain JPEG pictures
        b = open(f, 'rb').read(); i = 0; I = []
        while (i := b.find(b'\xff\xd8\xff', i)) >= 0: j = b.find(b'endstream', i); I.append(cv2.imdecode(np.frombuffer(b[i:j], np.uint8), 1)); i = j
    else: I = [cv2.imread(f)]
    T += [cv2.resize(x, (w, int(x.shape[0] * w / x.shape[1])), interpolation=cv2.INTER_AREA) for x in I]
R = []
for i in range(0, len(T), n):
    r = T[i:i + n]; h = max(x.shape[0] for x in r); r = [cv2.copyMakeBorder(x, 0, h - x.shape[0] + 8, 0, 8, cv2.BORDER_CONSTANT, value=(255, 255, 255)) for x in r] + [np.full((h + 8, w + 8, 3), 255, np.uint8)] * (n - len(r)); R.append(np.hstack(r))
cv2.imwrite(o, np.vstack(R), [1, 85])
