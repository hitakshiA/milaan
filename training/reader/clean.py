"""Find wrongly labelled digits in the glyph bank: 3-fold small CNN split by writer, so no digit is judged by a network that saw its writer.
Keeps odd but honest shapes; drops only digits the network is sure are something else, and scraps no one could read. Output: good.npy (bool per glyph)."""
import numpy as np, torch, time, collections, zipfile, torch.nn as nn, torch.nn.functional as F
D = '/opt/dlami/nvme/nist/'; t = time.time(); z = np.load(D + 'glyphs.npz'); G = np.load(D + 'glyphs.npy', mmap_mode='r'); w, c = z['w'], z['c']; I = np.nonzero((c >= 48) & (c <= 57))[0]
bits = torch.from_numpy(np.asarray(G[I])).cuda(); y = torch.from_numpy(c[I] - 48).long().cuda(); fold = torch.from_numpy(np.random.RandomState(0).randint(0, 3, w.max() + 1)[w[I]]).cuda()
def im(b):      # crop to the ink, 32x32
    x = ((b[:, :, None] >> torch.arange(7, -1, -1, device=b.device, dtype=torch.uint8)) & 1).reshape(-1, 128, 128).float(); r = torch.arange(128, device=b.device).float(); ys, xs = x.amax(2), x.amax(1)
    lo = lambda m: torch.where(m > 0, r, 999.).amin(1); hi = lambda m: torch.where(m > 0, r, -1.).amax(1); y0, y1, x0, x1 = lo(ys), hi(ys), lo(xs), hi(xs); s = torch.maximum(y1 - y0, x1 - x0) * .62 + 2; cy, cx = (y0 + y1) / 2, (x0 + x1) / 2
    th = torch.stack([torch.stack([s / 64, 0 * s, cx / 63.5 - 1], 1), torch.stack([0 * s, s / 64, cy / 63.5 - 1], 1)], 1); return F.grid_sample(x[:, None], F.affine_grid(th, (len(x), 1, 32, 32), align_corners=False), align_corners=False)
X = torch.cat([im(bits[i:i + 8192]).half() for i in range(0, len(bits), 8192)]); print('digits', len(X), round(time.time() - t, 1), 's'); P = torch.zeros(len(X), 10, device='cuda')
for f in range(3):
    tr = torch.nonzero(fold != f)[:, 0]; te = torch.nonzero(fold == f)[:, 0]; C = lambda a, b: nn.Sequential(nn.Conv2d(a, b, 3, padding=1), nn.BatchNorm2d(b), nn.ReLU(), nn.Conv2d(b, b, 3, padding=1), nn.BatchNorm2d(b), nn.ReLU(), nn.MaxPool2d(2)); m = nn.Sequential(C(1, 48), C(48, 96), C(96, 192), nn.Flatten(), nn.Dropout(.3), nn.Linear(192 * 16, 10)).cuda(); E = 5; n = len(tr) // 512; o = torch.optim.AdamW(m.parameters(), 2e-3, weight_decay=.02); s = torch.optim.lr_scheduler.OneCycleLR(o, 4e-3, E * n)
    for e in range(E):
        p = tr[torch.randperm(len(tr), device='cuda')]
        for i in range(n): b = p[i * 512:(i + 1) * 512]; l = F.cross_entropy(m(X[b].float()), y[b], label_smoothing=.03); o.zero_grad(); l.backward(); o.step(); s.step()
    m.eval()
    with torch.no_grad(): P[te] = torch.cat([m(X[te[i:i + 4096]].float()).softmax(1) for i in range(0, len(te), 4096)])
P = P.cpu().numpy(); Y = y.cpu().numpy(); a = P.argmax(1); own = P[np.arange(len(Y)), Y]; bad = (own < .08) & (P.max(1) > .7); bad |= P.max(1) < .35; good = np.ones(len(c), bool); good[I[bad]] = False; np.save(D + 'good.npy', good)
print('agree', round((a == Y).mean(), 5), 'dropped', bad.sum(), round(bad.mean(), 5), 'top label->looks like', collections.Counter(f'{p}->{q}' for p, q in zip(Y[bad], a[bad])).most_common(10), round(time.time() - t, 1), 's')
bw = collections.Counter(w[I[bad]]); print('worst writers (dropped digits)', bw.most_common(5))
