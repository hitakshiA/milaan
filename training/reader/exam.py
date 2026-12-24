"""Exam on made-up pages by writers never used in training. usage: exam.py val/index.jsonl out.jsonl port [own|num]
cells: whole number right. strips: every figure of every row compared in place. '?' cells: did it admit it, or make up a digit?"""
import sys, json, re, base64, time, urllib.request, collections, difflib
from concurrent.futures import ThreadPoolExecutor
NUM = 'Read the handwritten number exactly as it is written, digit by digit, even if it looks like a mistake. Reply with the number only. If it cannot be read, reply UNREADABLE.'
f, out, port, mode = sys.argv[1], sys.argv[2], sys.argv[3], (sys.argv[4] if len(sys.argv) > 4 else 'own'); L = [json.loads(l) for l in open(f)]; t0 = time.time()
def ask(x):
    q = NUM if mode == 'num' and x['k'] == 'cell' else x['q']; body = {'model': 'patram', 'temperature': 0, 'max_tokens': 24 if x['k'] == 'cell' else 1600, 'messages': [{'role': 'user', 'content': [{'type': 'image_url', 'image_url': {'url': 'data:image/jpeg;base64,' + base64.b64encode(open(x['img'], 'rb').read()).decode()}}, {'type': 'text', 'text': q}]}]}
    try: return {**x, 'r': json.load(urllib.request.urlopen(urllib.request.Request(f'http://localhost:{port}/v1/chat/completions', json.dumps(body).encode(), {'Content-Type': 'application/json'}), timeout=200))['choices'][0]['message']['content']}
    except Exception as e: return {**x, 'r': '', 'err': repr(e)[:100]}
with ThreadPoolExecutor(64) as ex: R = list(ex.map(ask, L))
open(out, 'w').write('\n'.join(json.dumps(r, ensure_ascii=False) for r in R)); n = lambda s: re.sub(r'[\s,]|Rmt\.?|/-$|\.$', '', re.sub(r'<[^>]*>', '', s)); C = [r for r in R if r['k'] == 'cell']; S = [r for r in R if r['k'] == 'strip']
clear = [r for r in C if '?' not in r['a'] and r['a'] not in ('EMPTY', 'UNREADABLE')]; hid = [r for r in C if '?' in r['a']]; emp = [r for r in C if r['a'] in ('EMPTY', 'UNREADABLE')]; dg = lambda s: re.sub(r'\D', '', s)
print('clear cells', len(clear), 'right', sum(n(r['r']) == n(r['a']) for r in clear), f"{sum(n(r['r']) == n(r['a']) for r in clear) / max(1, len(clear)):.1%}", '| hidden digit cells', len(hid), 'exact with ?', sum(n(r['r']) == n(r['a']) for r in hid), 'admits', sum('?' in r['r'] or 'UNREAD' in r['r'] for r in hid), 'invents a digit', sum('?' not in r['r'] and 'UNREAD' not in r['r'] and len(dg(r['r'])) >= len(re.sub(r'[^\d?]', '', r['a'])) for r in hid), '| empty', len(emp), 'said so', sum(not dg(r['r']) for r in emp), '| errors', sum('err' in r for r in R))
def rows(h): return [[re.sub(r'\s+', ' ', c).strip() for c in re.findall(r'<td[^>]*>(.*?)</td>', x, re.S)] for x in re.findall(r'<tr>(.*?)</tr>', h, re.S)]
def fg(rs): return [x for o in rs for c in o for x in re.findall(r'[\d?]+(?:\.[\d?]+)?', c.replace(',', '')) if len(re.sub(r'\D', '', x)) >= 3]      # figures of three digits or more, in reading order
a = b = c = 0
for r in S: T, P = fg(rows(r['a'])), fg(rows(r['r'])); m = sum(q.size for q in difflib.SequenceMatcher(None, T, P, autojunk=False).get_matching_blocks()); a += m; b += len(T); c += len(P)
print('strips', len(S), 'whole table exact', sum(rows(r['a']) == rows(r['r']) for r in S), f'| figures right {a}/{b} = {a / b:.1%}, extra or wrong figures {c - a}', round(time.time() - t0, 1), 's')
