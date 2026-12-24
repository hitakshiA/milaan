"""Everything about one training run, written while it runs, so a paper can be written from it later. Used by train.py.
out/config.json   settings, data (files, counts, hashes, shares), seeds, packages, machine, sizes of the trained parts
out/steps.jsonl   one line per step: loss, kind of batch, pictures, tokens, learning rate, gradient, seconds, memory
out/gpu.csv       every 2 seconds: load, memory, power, heat
out/log.jsonl     every test during training, per test set and kind
out/code.tar.gz   the code as it was"""
import json, os, sys, time, hashlib, subprocess, tarfile, glob, collections, platform
KEYS = ('INIT BASE DIGITS RANK SIZES VSIZE WARP CKPT COST COMPILE F16VIT EVAL NV VAL SHOW MAX_S PYTORCH_ALLOC_CONF BETA').split()
def sha(f):
    h = hashlib.sha256()
    with open(f, 'rb') as g:
        for b in iter(lambda: g.read(1 << 22), b''): h.update(b)
    return h.hexdigest()
def packages():
    from importlib.metadata import distributions; return dict(sorted({d.metadata['Name']: d.version for d in distributions() if d.metadata['Name']}.items()))
class Ledger:
    def __init__(s, out, args):
        s.out = out; s.t = time.time(); s.f = open(out + '/steps.jsonl', 'w'); s.c = {'started': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), 'command': args, 'environment': {k: os.environ[k] for k in KEYS if k in os.environ}, 'packages': packages(), 'python': platform.python_version(), 'kernel': platform.release(), 'gpu': subprocess.run('nvidia-smi --query-gpu=name,driver_version,memory.total,power.limit --format=csv,noheader', shell=True, capture_output=True, text=True).stdout.strip()}
        d = os.path.dirname(os.path.abspath(__file__))
        with tarfile.open(out + '/code.tar.gz', 'w:gz') as t:
            for x in sorted(glob.glob(d + '/*.py') + glob.glob(d + '/*.sh') + glob.glob(d + '/uos/*.py')): t.add(x, os.path.relpath(x, d))
        s.g = subprocess.Popen(['bash', '-c', f'exec nvidia-smi --query-gpu=timestamp,utilization.gpu,memory.used,power.draw,temperature.gpu,clocks.sm --format=csv,noheader,nounits -l 2 > {out}/gpu.csv'])
    def data(s, sources, X, V):
        """sources: (file, share, examples in file, examples taken)"""
        cnt = lambda L: dict(collections.Counter(x['k'] for x in L)); s.c['data'] = [{'file': f, 'share': sh, 'in_file': n, 'taken': m, 'sha256': sha(f)} for f, sh, n, m in sources]; s.c['training_examples'] = cnt(X); s.c['answer_characters'] = sum(len(x['a']) for x in X); s.c['test_examples'] = {k: cnt([x for x in V if x['v'] == k]) for k in dict.fromkeys(x['v'] for x in V)}; s.save()
    def add(s, /, **k): s.c.update(k); s.save()
    def save(s): json.dump(s.c, open(s.out + '/config.json', 'w'), indent=1, default=str)
    def step(s, /, **k): s.f.write(json.dumps(k) + '\n'); (k['step'] % 20 == 0) and s.f.flush()
    def close(s, /, **k):
        s.f.close(); s.g.terminate(); P = []
        for l in open(s.out + '/gpu.csv'):
            try: P.append(float(l.split(',')[3]))
            except (ValueError, IndexError): pass
        s.add(finished=time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), seconds=round(time.time() - s.t, 1), mean_power_w=round(sum(P) / max(1, len(P)), 1), energy_kwh=round(sum(P) * 2 / 3.6e6, 4), **k)
