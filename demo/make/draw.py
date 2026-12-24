"""Draws the papers from the truth. usage: draw.py hand|print|all [page ids...]   writes ../papers/, ../key/pages_part_*.json"""
import sys, json, os, numpy as np, cv2; from pathlib import Path
D = Path(__file__).resolve().parents[1]; sys.path[:0] = [str(D / 'key'), str(D / 'make')]; import truth
W = truth.world(truth.ALL); PP = {p['id']: p for q in W['projects'] for p in q['papers']}; what, only = sys.argv[1], sys.argv[2:]; out = {}
def save(pid, f, pic, q, meta): p = D / 'papers' / f; p.parent.mkdir(parents=True, exist_ok=True); cv2.imwrite(str(p), pic, [cv2.IMWRITE_JPEG_QUALITY, q]); out[pid] = dict(file=f, pdf_page=None, **meta); print(pid, pic.shape, len(meta['figures']), flush=True)
if what in ('hand', 'all'):
    import hand
    for pid in PP['mb']['page_ids']:
        if only and pid not in only: continue
        pg = int(pid[3:]); save(pid, f'measurement_book/mb_p{pg}.jpg', *hand.book_page(pg, [r for r in PP['mb']['rows'] if r['page_id'] == pid], W['draw'], truth.STAMPED[0]))
    for p in PP.values():
        if p['kind'] == 'lorry_receipt' and (not only or p['page_ids'][0] in only): save(p['page_ids'][0], f"freight/lr_{p['number']}.jpg", *hand.receipt(p))
if what in ('print', 'all'):
    import printed; printed.run(PP, D / 'papers', out, only)
import fcntl; lock = open(D / "key" / ".lock", "w"); fcntl.flock(lock, fcntl.LOCK_EX); part = D / 'key' / f'pages_part_{what}.json'; old = json.loads(part.read_text()) if part.exists() and only else {}; old.update(out); part.write_text(json.dumps(old))
