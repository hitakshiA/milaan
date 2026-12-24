"""The ink witness: a tiny network (about 2 million numbers against Patram's 7.8 billion) that looks at one cell and gives a probability to every possible figure.
It is trained only on random made-up figures, knows no words and no usual values, so it can't guess from habit. It never replaces Patram; it is evidence for the solver.
usage: ink.py train out.pt index.jsonl ...   |   ink.py test model.pt val/index.jsonl ...   |   ink.py cells model.pt cells.pkl out.npz"""
import sys, json, io, time, random, pickle, re, numpy as np, cv2, torch, torch.nn as nn, torch.nn.functional as F
from concurrent.futures import ProcessPoolExecutor
AB = '0123456789./-'; IX = {c: i + 1 for i, c in enumerate(AB)}; H, W = 48, 256
def prep(a):      # grey, 48 high, up to 256 wide, even paper
    if a.ndim == 3: a = a.min(2)      # darkest channel: any pen colour shows as dark
    h, w = a.shape; a = a[int(.06 * h):int(.94 * h)]; k = H / a.shape[0]; w = max(16, min(W, int(a.shape[1] * k))); a = cv2.resize(a, (w, H), interpolation=cv2.INTER_AREA).astype(np.float32); hi = np.percentile(a, 90); lo = np.percentile(a, 1); a = np.clip((hi - a) / max(25, hi - lo), 0, 1.2) / 1.2; o = np.zeros((H, W), np.uint8); o[:, :w] = (a * 255).astype(np.uint8); return o, w
def one(l):
    x = json.loads(l) if isinstance(l, str) else l; a = cv2.imread(x['img']); t = re.sub(r'[,\s]', '', x['a']); t = '' if t in ('EMPTY', 'UNREADABLE') else t.replace('/-', '')
    if a is None or any(c not in IX for c in t) or len(t) > 12: return None
    return (*prep(a[30:-30, 30:-30]), t)      # the white frame around every cell carries nothing
def load(fs):
    L = [l for f in fs for l in open(f) if '"cell"' in l]
    with ProcessPoolExecutor(6) as ex: R = [r for r in ex.map(one, L, chunksize=64) if r]
    return torch.from_numpy(np.stack([r[0] for r in R])), np.array([r[1] for r in R]), [r[2] for r in R]
class Res(nn.Module):
    def __init__(s, a, b, st): super().__init__(); s.f = nn.Sequential(nn.Conv2d(a, b, 3, st, 1, bias=False), nn.BatchNorm2d(b), nn.SiLU(), nn.Conv2d(b, b, 3, 1, 1, bias=False), nn.BatchNorm2d(b)); s.k = nn.Conv2d(a, b, 1, st, bias=False) if a != b or st != 1 else nn.Identity()
    def forward(s, x): return F.silu(s.f(x) + s.k(x))
class Net(nn.Module):
    def __init__(s): super().__init__(); s.c = nn.Sequential(Res(1, 32, 1), Res(32, 64, 2), Res(64, 96, (2, 2)), Res(96, 128, (2, 1)), Res(128, 160, (2, 1)), Res(160, 192, (3, 1))); s.r = nn.LSTM(192, 128, 1, bidirectional=True, batch_first=True); s.o = nn.Linear(256, len(AB) + 1); s.d = nn.Dropout(.2)
    def forward(s, x): h = s.c(x); return s.o(s.d(s.r(h.squeeze(2).transpose(1, 2))[0]))      # one step per 4 pixels
def aug(x):      # shift, shear, stretch, thickness, blur, stray lines
    n = len(x); d = x.device; r = lambda a: (torch.rand(n, device=d) * 2 - 1) * a; th = torch.zeros(n, 2, 3, device=d); th[:, 0, 0] = 1 + r(.12); th[:, 1, 1] = 1 + r(.15); th[:, 0, 1] = r(.06); th[:, 0, 2] = r(.03); th[:, 1, 2] = r(.12); x = F.grid_sample(x, F.affine_grid(th, x.shape, align_corners=False), align_corners=False, padding_mode='border')
    m = torch.rand(n, 1, 1, 1, device=d); x = torch.where(m < .15, F.max_pool2d(x, 3, 1, 1), torch.where(m < .3, -F.max_pool2d(-x, (2, 2), 1, 1)[..., :H, :W], torch.where(m < .5, F.avg_pool2d(x, 3, 1, 1), x))); return (x * (1 + r(.2).view(-1, 1, 1, 1)) + torch.randn_like(x) * torch.rand(n, 1, 1, 1, device=d) * .08).clamp(0, 1)
def lens(w): return torch.as_tensor(np.minimum(W // 4, np.ceil(w / 4).astype(int) + 2))
def greedy(lg, w):
    P = lg.argmax(-1).cpu().numpy(); n = lens(w).numpy(); return [''.join(AB[p - 1] for j, p in enumerate(r[:k]) if p and (j == 0 or p != r[j - 1])) for r, k in zip(P, n)]
def run(m, X, bs=1024):
    m.eval()
    with torch.no_grad(), torch.autocast('cuda', torch.bfloat16): return torch.cat([m(X[i:i + bs].cuda()[:, None].float() / 255).float() for i in range(0, len(X), bs)])
def evl(m, X, w, T): G = greedy(run(m, X), w); return np.mean([a == b for a, b in zip(G, T)]), np.mean([a.replace('.', '') == b.replace('.', '') for a, b in zip(G, T)]), G
if __name__ == '__main__':
    t0 = time.time()
    if sys.argv[1] == 'train':
        X, w, T = load(sys.argv[3:]); V = [load([f'/opt/dlami/nvme/w/{v}/index.jsonl']) for v in ('val', 'val2')]; print(len(T), 'cells loaded', round(time.time() - t0), 's', flush=True); X = X.cuda(); m = Net().cuda(); print(sum(p.numel() for p in m.parameters()), 'weights'); E = 40; B = 256; n = len(T) // B; o = torch.optim.AdamW(m.parameters(), 2e-3, weight_decay=.03); s = torch.optim.lr_scheduler.OneCycleLR(o, 3e-3, E * n, pct_start=.15); Y = [torch.tensor([IX[c] for c in t], dtype=torch.long) for t in T]
        for e in range(E):
            m.train(); p = np.random.permutation(len(T)); q = 0.
            for i in range(n):
                b = p[i * B:(i + 1) * B]; x = aug(X[torch.from_numpy(b).cuda()][:, None].float() / 255)
                with torch.autocast('cuda', torch.bfloat16): lg = m(x)
                l = F.ctc_loss(lg.float().log_softmax(-1).transpose(0, 1), torch.cat([Y[j] for j in b]), lens(w[b]), torch.tensor([len(Y[j]) for j in b]), zero_infinity=True); o.zero_grad(); l.backward(); nn.utils.clip_grad_norm_(m.parameters(), 2.); o.step(); s.step(); q += float(l.detach())
            if e % 4 == 3: print(e + 1, 'loss', round(q / n, 4), 'unseen writers, whole figure right:', [f'{a:.1%} ({b:.1%} without the point)' for a, b, _ in [evl(m, *v) for v in V]], round(time.time() - t0), 's', flush=True)
        torch.save(m.state_dict(), sys.argv[2])
    else:
        m = Net().cuda(); m.load_state_dict(torch.load(sys.argv[2], weights_only=True))
        if sys.argv[1] == 'test':
            for f in sys.argv[3:]: X, w, T = load([f]); a, b, G = evl(m, X, w, T); print(f, len(T), f'{a:.1%} {b:.1%}')
        else:      # real cells: the greedy figure, and the log-likelihood of every length from 0.01 to 19.99 m
            C = [r for r in pickle.load(open(sys.argv[3], 'rb')) if r['cell'] in ('L', 'Qc', 'ID')]; P = [prep(cv2.imdecode(np.frombuffer(r['jpg'], np.uint8), 1)[30:-30, 30:-30]) for r in C]; X = torch.from_numpy(np.stack([p[0] for p in P])); w = np.array([p[1] for p in P]); lg = run(m, X); G = greedy(lg, w); lp = lg.log_softmax(-1); n = lens(w); K = [f'{v // 100}.{v % 100:02d}' for v in range(1, 2000)]; LL = np.zeros((len(C), 2000), np.float32) - 99
            tg = [[IX[c] for c in k] for k in K]; tl = torch.tensor([len(x) for x in tg]).cuda(); tt = torch.zeros(len(K), 5, dtype=torch.long); [tt.__setitem__((i, slice(0, len(x))), torch.tensor(x)) for i, x in enumerate(tg)]; tt = tt.cuda(); nod = [[IX[c] for c in k.replace('.', '')] for k in K]; nl = torch.tensor([len(x) for x in nod]).cuda(); nt = torch.zeros(len(K), 4, dtype=torch.long); [nt.__setitem__((i, slice(0, len(x))), torch.tensor(x)) for i, x in enumerate(nod)]; nt = nt.cuda()
            for i, r in enumerate(C):
                if r['cell'] == 'ID': continue
                q = lp[i, :int(n[i])][:, None].expand(-1, len(K), -1); il = torch.full((len(K),), int(n[i])).cuda(); LL[i, 1:] = torch.logaddexp(-F.ctc_loss(q, tt, il, tl, reduction='none'), -F.ctc_loss(q, nt, il, nl, reduction='none')).cpu().numpy()      # the point may sit on a ruled line, so with or without it
            np.savez_compressed(sys.argv[4], page=[r['page'] for r in C], band=[r['band'] for r in C], cell=[r['cell'] for r in C], text=G, LL=LL.astype(np.float16)); print(len(C), 'cells', round(time.time() - t0), 's', G[:12])
