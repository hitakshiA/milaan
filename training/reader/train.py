"""Tune Patram 1.5 with LoRA on the text model, the adapter and the vision tower. One GPU, bf16.
usage: train.py out_dir steps lr index.jsonl[:share] ...   e.g. train.py /opt/dlami/nvme/w/r1 600 1e-4 tr1/index.jsonl keep/index.jsonl
The answer tokens only are trained on. Every eval is 'all answer tokens right', which is the same as an exact match with greedy reading."""
import sys, json, time, random, math, os, torch, numpy as np, torch.nn.functional as F
from torch.utils.data import DataLoader, Dataset; from torch.utils.checkpoint import checkpoint; from PIL import Image
from transformers import AutoModelForImageTextToText, AutoProcessor; from peft import LoraConfig, get_peft_model
import cv2; from sizes import fit; from ledger import Ledger
BASE = os.environ.get('BASE', '/opt/dlami/nvme/patram'); W = '/opt/dlami/nvme/w/'; SIZES = [float(z) for z in os.environ.get('SIZES', '0').split(',')]; VSIZE = float(os.environ.get('VSIZE', 0)); WARP = float(os.environ.get('WARP', 0))
def warp(a, k, r):
    """A page is never flat: slow waves, a little turn and perspective, uneven light. Small enough that no figure leaves its row."""
    h, w = a.shape[:2]; y, x = np.mgrid[0:h, 0:w].astype(np.float32); f = tuple(float(v) for v in np.median(a.reshape(-1, 3), 0))
    if k == 'cell': A = np.deg2rad(r.normal(0, 2.5)); s = r.normal(0, .06); u, v = x - w / 2, y - h / 2; x2 = w / 2 + (u * np.cos(A) - v * np.sin(A) + s * v) * r.uniform(.94, 1.08); y2 = h / 2 + (u * np.sin(A) + v * np.cos(A)) * r.uniform(.94, 1.08)
    else: L = w * r.uniform(.7, 2.5); q = r.uniform(0, 6.3); y2 = y + r.uniform(0, .05) * h * (np.sin(6.283 * x / L + q) - np.sin(q)) + r.normal(0, .006) * (x - w / 2) + r.uniform(-.02, .02) * (y - h / 2) * (x - w / 2) / w * 2; x2 = x + r.uniform(0, .006) * w * np.sin(6.283 * y / (h * r.uniform(1.5, 4)) + q)
    a = cv2.remap(a, np.float32(x2), np.float32(y2), cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=f)
    if r.random() < .5: g = 1 + r.uniform(-.22, .06) * np.clip((x / w if r.random() < .5 else 1 - x / w) * r.uniform(.5, 1.2) + r.uniform(-.2, .3) * y / h, 0, 1); a = np.clip(a * g[..., None], 0, 255).astype(np.uint8)
    if r.random() < .25: a = cv2.GaussianBlur(a, (0, 0), r.uniform(.4, .9))
    return a
def prompt(q): return f'<|image|><|im_start|>user\n{q}<|im_end|>\n<|im_start|>assistant\n'
class DS(Dataset):
    def __init__(s, batches, proc): s.b = batches; s.p = proc; s.m = proc.tokenizer.encode('<|im_start|>assistant\n', add_special_tokens=False)
    def __len__(s): return len(s.b)
    def pic(s, x, seed):
        im = Image.open(x['img']).convert('RGB'); w, z = x.get('warp'), x.get('z')
        if not w and not z: return im
        a = np.asarray(im)
        if w: a = warp(a, x['k'], np.random.default_rng([seed, int(w)]))
        return Image.fromarray(fit(a, z)[0] if z else a)
    def __getitem__(s, i):
        torch.set_num_threads(1); B = s.b[i]; im = [s.pic(x, i * 64 + k) for k, x in enumerate(B)]; o = s.p(text=[prompt(x['q']) + x['a'] + '<|im_end|>' for x in B], images=im, return_tensors='pt', padding=True, padding_side='right', return_mm_token_type_ids=True); y = torch.full_like(o['input_ids'], -100)
        for k, ids in enumerate(o['input_ids'].tolist()):
            n = int(o['attention_mask'][k].sum()); m = len(s.m); a = next(j for j in range(n - m, -1, -1) if ids[j:j + m] == s.m) + m; y[k, a:n] = o['input_ids'][k, a:n]
        o = dict(o); o['labels'] = y; o['kind'] = [x['k'] for x in B]; o['set'] = [x.get('v', '') for x in B]; o['zoom'] = B[0].get('z', 0); o['bent'] = sum('warp' in x for x in B); o['ans'] = [x['a'] for x in B]; return o
def batches(X, seed, cost=int(os.environ.get('COST', 15000)), aug=True):      # pictures of like size together, a fixed amount of work per step
    r = random.Random(seed); X = [dict(x) for x in X]; r.shuffle(X); P = []
    for x in X:
        z = (r.choice(SIZES) if aug else VSIZE) if x['k'] == 'strip' else 0; x['c'] = {'cell': 950, 'strip': 3300, 'keep': 5200}[x['k']]
        if z: x['z'] = z; x['c'] = int(3300 * (.45 + .55 * min(z, 1.6) ** 1.6))
        if aug and WARP and x['k'] != 'keep' and r.random() < WARP: x['warp'] = r.randrange(1, 10 ** 9)
    for k in ('cell', 'strip', 'keep'):
        Y = [x for x in X if x['k'] == k]
        for i in range(0, len(Y), 320):
            q = []; c = 0
            for x in sorted(Y[i:i + 320], key=lambda x: (x['c'], len(x['a']))):
                if q and c + x['c'] > cost: P.append(q); q = []; c = 0
                q.append(x); c += x['c']
            if q: P.append(q)
    r.shuffle(P); return P
def fwd(core, b):
    y = b['labels'].cuda(non_blocking=True); inp = {k: v.cuda(non_blocking=True) for k, v in b.items() if torch.is_tensor(v) and k != 'labels'}
    h = core.model(**inp, use_cache=False).last_hidden_state; m = y[:, 1:] != -100; lg = core.lm_head(h[:, :-1][m]).float(); return lg, y[:, 1:][m], m
def ev(core, L):
    core.eval(); R = {}
    with torch.no_grad(), torch.autocast('cuda', torch.bfloat16):
        for b in L:
            lg, y, m = fwd(core, b); ok = lg.argmax(1) == y; ls = F.cross_entropy(lg, y, reduction='none'); i = 0
            for k, n in enumerate(m.sum(1).tolist()):
                for a in (R.setdefault(b['kind'][k], [0, 0, 0., 0, 0]), R.setdefault(b['kind'][k] + ':' + b['set'][k], [0, 0, 0., 0, 0])): a[0] += 1; a[1] += int(ok[i:i + n].all()); a[2] += float(ls[i:i + n].sum()); a[3] += n; a[4] += int(ok[i:i + n].sum())
                i += n
    core.train(); return {k: {'n': a[0], 'exact': round(a[1] / a[0], 4), 'token': round(a[4] / a[3], 4), 'loss': round(a[2] / a[3], 4)} for k, a in R.items()}
if __name__ == '__main__':
    out, steps, lr = sys.argv[1], int(sys.argv[2]), float(sys.argv[3]); os.makedirs(out, exist_ok=True); random.seed(1); torch.manual_seed(1); X = []; led = Ledger(out, sys.argv); src = []
    for a in sys.argv[4:]:
        f, _, s = a.partition(':'); L = [json.loads(l) for l in open(f)]; random.shuffle(L); T = L[:int(len(L) * float(s or 1))]; X += T; src.append((f, float(s or 1), len(L), len(T)))
    V = [{**json.loads(l), 'v': f} for f in os.environ.get('VAL', 'val').split(',') for l in open(W + f + '/index.jsonl')]; random.Random(2).shuffle(V); V = [x for x in V if x['k'] == 'cell'][:int(os.environ.get('NV', 200))] + [x for x in V if x['k'] == 'strip'][:int(os.environ.get('NV', 200)) // 5]; led.data(src, X, V)
    proc = AutoProcessor.from_pretrained(BASE, trust_remote_code=True)
    if os.environ.get('DIGITS'):      # numbers one digit at a time: 12044 is 1 2 0 4 4, not 120 44
        from tokenizers import Tokenizer; j = json.loads(proc.tokenizer.backend_tokenizer.to_str()); t0 = json.dumps(j['pre_tokenizer']); assert '\\\\p{N}{1,3}' in t0, t0; j['pre_tokenizer'] = json.loads(t0.replace('\\\\p{N}{1,3}', '\\\\p{N}')); proc.tokenizer._tokenizer = Tokenizer.from_str(json.dumps(j)); print('digits', proc.tokenizer.tokenize('12044 1.35'), proc.tokenizer.decode(proc.tokenizer.encode('12044 1.35')), flush=True)
    t = time.time(); model = AutoModelForImageTextToText.from_pretrained(BASE, trust_remote_code=True, dtype=torch.bfloat16, attn_implementation='sdpa').cuda(); model.config.use_cache = False
    r = int(os.environ.get('RANK', 32)); model = get_peft_model(model, LoraConfig(r=r, lora_alpha=r, lora_dropout=0., target_modules=r'.*(language_model\.layers\.\d+\..*(qkv_proj|o_proj|up_gate_proj|down_proj)|vision_tower\..*(q_proj|k_proj|v_proj|o_proj|fc1|fc2)|adapter\..*(q_proj|k_proj|v_proj|o_proj|gate_proj|up_proj|down_proj))')); core = model.base_model.model; model.print_trainable_parameters()
    if os.environ.get('INIT'):      # go on from a saved LoRA
        from peft import set_peft_model_state_dict; from safetensors.torch import load_file; q = set_peft_model_state_dict(model, load_file(os.environ['INIT'] + '/adapter_model.safetensors')); print('started from', os.environ['INIT'], 'unexpected', len(q.unexpected_keys), 'missing LoRA', sum('lora_' in k for k in q.missing_keys), flush=True)
    if os.environ.get('F16VIT'):      # the vision attention normally runs in float32; bf16 lets it use the fast kernel
        for q in core.model.vision_tower.modules():
            if hasattr(q, 'float32_attention'): q.float32_attention = False
    if os.environ.get('COMPILE'):
        for l in list(core.model.language_model.layers) + [q for q in core.model.vision_tower.modules() if type(q).__name__ == 'Patram15VisionLayer']: l.forward = torch.compile(l.forward, dynamic=True)
    ck = int(os.environ.get('CKPT', 2))
    for i, l in enumerate(core.model.language_model.layers):      # some of the text layers too, so a step can hold more pictures
        if ck and i % ck == 0: l.forward = (lambda f: lambda *a, **k: checkpoint(f, *a, use_reentrant=False, **k) if torch.is_grad_enabled() else f(*a, **k))(l.forward)
    for l in core.model.vision_tower.modules():      # the vision tower keeps nothing between forward and backward; it is recomputed
        if type(l).__name__ == 'Patram15VisionLayer': l.forward = (lambda f: lambda *a, **k: checkpoint(f, *a, use_reentrant=False, **k) if torch.is_grad_enabled() else f(*a, **k))(l.forward)
    vis = [p for n, p in model.named_parameters() if p.requires_grad and 'vision_tower' in n]; txt = [p for n, p in model.named_parameters() if p.requires_grad and 'vision_tower' not in n]; opt = torch.optim.AdamW([{'params': txt, 'lr': lr}, {'params': vis, 'lr': lr * .5}], betas=(.9, .98), weight_decay=.01, fused=True); wu = min(60, steps // 10); led.add(trained_numbers={'text and adapter': sum(p.numel() for p in txt), 'vision': sum(p.numel() for p in vis)}, all_numbers=sum(p.numel() for p in model.parameters()), rank=r, optimizer='AdamW fused, betas .9/.98, weight decay .01, gradient clip 1', learning_rate={'text and adapter': lr, 'vision': lr * .5}, schedule=f'{wu} warm-up steps, then half cosine down to 5%', planned_steps=steps, seeds={'sampling': 1, 'torch': 1, 'batches': '100 + pass', 'test choice': 2}); sch = torch.optim.lr_scheduler.LambdaLR(opt, lambda s: min(1, (s + 1) / wu) * (.05 + .95 * .5 * (1 + math.cos(math.pi * min(1, s / steps)))))
    col = lambda b: b[0]; VL = list(DataLoader(DS(batches(V, 0, aug=False), proc), 1, num_workers=6, collate_fn=col)); print('loaded', round(time.time() - t, 1), 's; training pool', len(X), 'val before', (e0 := ev(core, VL)), flush=True); led.add(before=e0); st = 0; ep = 0; t = time.time(); tok = 0; tk0 = (0, time.time()); run = []; skip = 0; log = open(out + '/log.jsonl', 'w'); lim = float(os.environ.get('MAX_S', 1e9))
    while st < steps and time.time() - t < lim:
        for b in DataLoader(DS(batches(X, 100 + ep), proc), 1, num_workers=7, prefetch_factor=4, collate_fn=col, pin_memory=True):
            try:
                with torch.autocast('cuda', torch.bfloat16): lg, y, m = fwd(core, b); loss = F.cross_entropy(lg, y)
                loss.backward()
            except torch.OutOfMemoryError:      # a rare big step is left out instead of ending the run
                lg = y = m = loss = None; opt.zero_grad(set_to_none=True); torch.cuda.empty_cache(); skip += 1; print('step too big, left out:', tuple(b['input_ids'].shape), b['kind'][0], 'so far', skip, flush=True); continue
            gn = torch.nn.utils.clip_grad_norm_(txt + vis, 1.); rate = sch.get_last_lr()[0]; opt.step(); sch.step(); opt.zero_grad(set_to_none=True); run.append(float(loss.detach())); nt = int(b['attention_mask'].sum()); tok += nt; st += 1
            led.step(step=st, loss=round(run[-1], 5), kind=b['kind'][0], pictures=len(b['kind']), zoom=b['zoom'], bent=b['bent'], tokens=nt, answer_tokens=int(m.sum()), lr=rate, grad=round(float(gn), 4), s=round(time.time() - t, 2), gb=round(torch.cuda.max_memory_allocated() / 1e9, 1), epoch=ep)
            if st % int(os.environ.get('SHOW', 25)) == 0: print(st, 'loss', round(np.mean(run[-25:]), 4), 'grad', round(float(gn), 2), 'tok/s', int(tok / (time.time() - t)), 'now', int((tok - tk0[0]) / (time.time() - tk0[1])), 'mem GB', round(torch.cuda.max_memory_allocated() / 1e9, 1), round(time.time() - t), 's', flush=True); tk0 = (tok, time.time())
            if st % int(os.environ.get('EVAL', 200)) == 0 or st == steps: e = ev(core, VL); log.write(json.dumps({'step': st, 'loss': float(np.mean(run[-50:])), 'val': e, 's': time.time() - t}) + '\n'); print('  val', st, {k: v for k, v in e.items() if ':' not in k}, flush=True); log.flush(); model.save_pretrained(f'{out}/lora')
            if st > .66 * steps and st % max(1, steps // 15) == 0: model.save_pretrained(f'{out}/save{st}')      # averaged afterwards
            if st >= steps or time.time() - t > lim: break
        ep += 1
    model.save_pretrained(f'{out}/lora'); model.save_pretrained(f'{out}/save{st}'); led.close(steps=st, passes=ep, tokens=tok, steps_left_out=skip, train_seconds=round(time.time() - t, 1)); print('trained', st, 'steps,', ep, 'passes', round(time.time() - t), 's', flush=True)
