import json,re,html,sys,collections,pathlib
sys.path.insert(0,str(pathlib.Path(__file__).parent.parent/'cpu-ocr-test'))
R=pathlib.Path(__file__).parent; key=[k for k in json.load(open(R.parent/'samples/contractor-running-bill-check/key.json')) if 'NOT ON PAGE' not in str(k['answer'])]
def variants(a):
    a=str(a).strip().lower(); o={re.sub(r'[^a-z0-9.]','',a).strip('.')}
    if re.fullmatch(r'[\s₹rs.,/\-\d%()]+',a): o.add(re.sub(r'[^\d.]','',a).strip('.'))
    return {v for v in o if v}
def hit(a,raw):
    raw=html.unescape(re.sub(r'<[^>]+>',' ',raw)).lower(); flat=re.sub(r'[^a-z0-9.]','',raw); t={re.sub(r'[^\d.]','',x).strip('.') for x in re.split(r'[\s|]+',raw)}
    return any((v in t) if re.fullmatch(r'[\d.]+',v) else (v in flat) for v in variants(a))
rows=[json.loads(l) for l in open(sys.argv[1])]; T=collections.defaultdict(str)
for r in rows: T[r['cut'],r['prompt'],r['page']]+=r['text']+'\n'
print('not finished:',collections.Counter((r['cut'],r['prompt'],r['finish']) for r in rows if r['finish']!='stop'))
print('tokens',sum(r['out'] for r in rows)); hand=lambda p:p[:2] in ('01','02','03','04','05','10','11','12')
got={}
for c in ('whole','s3','s4','s6'):
    for p in ('text','md','care'):
        ok=[hit(k['answer'],T[c,p,k['page']]) for k in key]; got[c,p]=ok
        print(f"{c:6s}{p:5s} all {sum(ok):2d}/35  handwritten {sum(o for o,k in zip(ok,key) if hand(k['page'])):2d}/25")
import itertools
best=sorted(((sum(a or b for a,b in zip(got[x],got[y])),x,y) for x,y in itertools.combinations(got,2)),reverse=True)[:5]; print('best pairs (either reading has it):',best)
print('never read by any:',[ (k['page'][:2],k['answer'],k['question'][:60]) for i,k in enumerate(key) if not any(v[i] for v in got.values())])
