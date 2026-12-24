"""Draw what the finder sees. usage: look.py weights out.jpg cut page.png ..."""
import sys, cv2, numpy as np; from PIL import Image; sys.path.insert(0, '../tune')
from rfdetr import RFDETRSmall; C = ['row', 'number', 'length', 'breadth', 'depth', 'quantity', 'total', 'carry', 'rate', 'amount', 'pipe_no', 'tick', 'struck_out', 'stamp', 'signature', 'table']; col = [tuple(int(x) for x in np.random.RandomState(i + 3).randint(0, 220, 3)) for i in range(16)]
m = RFDETRSmall(pretrain_weights=sys.argv[1], num_classes=16, resolution=1024, num_queries=500, num_select=500); P = []
for f in sys.argv[4:]:
    i = cv2.imread(f); d = m.predict(Image.fromarray(i[..., ::-1]), threshold=float(sys.argv[3])); n = {}
    for b, c, s in zip(d.xyxy, d.class_id, d.confidence): x0, y0, x1, y1 = map(int, b); c = int(c); n[C[c]] = n.get(C[c], 0) + 1; cv2.rectangle(i, (x0, y0), (x1, y1), col[c], 1 if c == 0 else 2)
    print(f.split('/')[-1], n); k = min(1150 / i.shape[1], 900 / i.shape[0]); i = cv2.resize(i, None, fx=k, fy=k, interpolation=cv2.INTER_AREA); P.append(cv2.copyMakeBorder(i, 0, 900 - i.shape[0], 0, 1150 - i.shape[1], 0, value=(255, 255, 255)))
P += [np.full_like(P[0], 255)] * (-len(P) % 2); cv2.imwrite(sys.argv[2], np.vstack([np.hstack(P[i:i + 2]) for i in range(0, len(P), 2)]), [1, 85])
