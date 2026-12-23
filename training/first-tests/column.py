"""Second look: only the quantity column, zoomed. Runs on the GPU machine. usage: column.py out.jsonl"""
import sys, json, pathlib; sys.argv = [sys.argv[0], 'samples', sys.argv[1]] ; src = open('variants.py').read().split("t = time.time()\nwith ThreadPoolExecutor(8)")[0]; exec(src)
im = trim(Image.open(next(S.glob('04_*'))).convert('RGB')); w, h = im.size; jobs = []; print(w, h)
for name, x0, x1 in (('qty', .74, .90), ('len', .47, .66), ('both', .47, .90)):
    for n in (4, 7, 10):
        y0, y1 = .24 * h, .97 * h; bh = (y1 - y0) / n
        for i in range(n):
            c = im.crop((int(x0 * w), int(y0 + i * bh - .008 * h), int(x1 * w), int(y0 + (i + 1) * bh + .008 * h))); jobs.append(('04', f'{name}{n}', i, 'text', b64(c)))
with ThreadPoolExecutor(48) as ex, out.open('w') as f:
    for r in ex.map(ask, jobs): f.write(json.dumps(r) + '\n')
