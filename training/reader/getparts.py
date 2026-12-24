"""Fetch one big file in parts at the same time, then check its md5. usage: getparts.py url out md5 [parts]"""
import sys, os, hashlib, subprocess, urllib.request
from concurrent.futures import ThreadPoolExecutor
U, O, M = sys.argv[1:4]; K = int(sys.argv[4]) if len(sys.argv) > 4 else 6
r = subprocess.run(['curl', '-sL', '-D', '-', '-o', '/dev/null', '-r', '0-0', U], capture_output=True, text=True).stdout; n = int([l for l in r.splitlines() if l.lower().startswith('content-range')][-1].split('/')[-1]); print(n, 'bytes', flush=True); S = -(-n // K)
def part(i):
    a, b = i * S, min(n, (i + 1) * S) - 1; f = f'{O}.{i}'
    for _ in range(20):
        h = os.path.getsize(f) if os.path.exists(f) else 0
        if h >= b - a + 1: return f
        with open(f, 'ab') as w: subprocess.run(['curl', '-sL', '--fail', '-r', f'{a + h}-{b}', U], stdout=w)
    raise SystemExit(f'part {i} failed')
with ThreadPoolExecutor(K) as ex: F = list(ex.map(part, range(K)))
h = hashlib.md5()
with open(O, 'wb') as w:
    for f in F:
        with open(f, 'rb') as r:
            while c := r.read(1 << 22): w.write(c); h.update(c)
[os.remove(f) for f in F]; print('md5 right', h.hexdigest() == M, flush=True)
