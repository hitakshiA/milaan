"""The third demo file: a village road and drain in Marathi, written with Devanagari digits, with an English laboratory report in it. ANSWER KEY and drawing in one place.
usage: village.py key | draw      key writes ../key/village.json (papers, money); draw (on the Linux machine) writes ../papers/village/*.jpg and ../key/village_pages.json

Planted: G1 a slip of the pen in item 1 (14.40 written as 14.80). G2 the bill claims 77.13 for item 2, the book has 71.13. G3 item 4 is billed at 435, the agreement says 395. G4 no cube test for the concrete of 19-11-26."""
import json, sys
from decimal import Decimal as D
from pathlib import Path
R0 = Path(__file__).resolve().parents[1]; sys.path[:0] = [str(R0 / 'key'), str(R0 / 'make')]
import truth as T
UP = str.maketrans('0123456789', '०१२३४५६७८९'); dn = lambda t: str(t).translate(UP); r2, money = T.r2, T.money
GP, FIRM, WORK, NO = 'ग्रामपंचायत नवगाव', 'तेजोमय बांधकाम', 'शाळा रस्ता व गटार बांधणे, नवगाव', 'NGP/2026-27/09'
ITEMS = {'1': ('गटारासाठी खोदकाम, १.० मी खोलीपर्यंत', 'घ.मी.', '240.00', '90.00'), '2': ('मुरूम भराव टाकून दाबणे', 'घ.मी.', '465.00', '95.00'), '3': ('सिमेंट काँक्रीट M20, गटार तळ व भिंत', 'घ.मी.', '7650.00', '46.00'), '4': ('शटरिंग बसविणे व काढणे', 'चौ.मी.', '395.00', '320.00'), '5': ('आर.सी.सी. झाकण स्लॅब पुरविणे व बसविणे', 'चौ.मी.', '1120.00', '80.00')}
BILLED = {'2': '77.13'}; BILLRATE = {'4': '435.00'}; L_, U_ = 'डावी बाजू', 'उजवी बाजू'
def m(d, n, L, B='', H='', date='', q=None, kind='measurement'):
    p = D(1)
    for v in (n, L, B, H):
        if v: p *= D(v)
    assert (p * 1000) % 10 != 5, ('rounding tie', d); return dict(kind=kind, d=d, n=n, L=L, B=B, D=H, date=date, q=q or f'{r2(p):.2f}')
note = lambda d, item, date='': dict(kind='note', d=d, item=item, date=date)
def book():
    a, b, c, d, e = '05-11-26', '07-11-26', '12-11-26', '19-11-26', '18-11-26'; S = lambda R: sum((D(x['q']) for x in R if x['kind'] == 'measurement'), D(0)); tot = lambda i, q: dict(kind='total', d='एकूण', q=f'{q:.2f}', u=ITEMS[i][1])
    i1 = [m(f'शाळा रस्ता {L_} ० ते ३०', '1', '30.00', '0.60', '0.80', q='14.80'), m(f'शाळा रस्ता {L_} ३० ते ५५', '1', '25.00', '0.60', '0.80'), m(f'शाळा रस्ता {U_} ० ते ३०', '1', '30.00', '0.60', '0.85'), m(f'शाळा रस्ता {U_} ३० ते ५५', '1', '25.00', '0.60', '0.82'), m('मंदिर चौक आडवी गटार', '1', '8.40', '0.70', '0.90'), m('चेंबर खड्डे', '4', '1.20', '1.10', '1.00')]
    i2 = [m('शाळा रस्ता ० ते ३०', '1', '30.00', '3.00', '0.35'), m('शाळा रस्ता ३० ते ५५', '1', '25.00', '3.00', '0.35'), m('मंदिर चौक', '1', '9.00', '4.20', '0.30'), m('चेंबर बाजू', '4', '1.20', '0.50', '0.85')]
    i3 = [m(f'तळ {L_} ० ते ३०', '1', '30.00', '0.55', '0.12', c), m(f'तळ {L_} ३० ते ५५', '1', '25.00', '0.55', '0.12', c), m(f'तळ {U_} ० ते ३०', '1', '30.00', '0.55', '0.12', c), m(f'तळ {U_} ३० ते ५५', '1', '25.00', '0.55', '0.12', c), m('तळ आडवी गटार', '1', '8.40', '0.65', '0.12', c), m('तळ चेंबर', '4', '1.00', '0.90', '0.12', c), m(f'भिंत {L_} ० ते ३०', '2', '30.00', '0.12', '0.55', d), m(f'भिंत {L_} ३० ते ५५', '2', '25.00', '0.12', '0.55', d), m(f'भिंत {U_} ० ते ३०', '2', '30.00', '0.12', '0.55', d), m(f'भिंत {U_} ३० ते ५५', '2', '25.00', '0.12', '0.55', d)]
    i3b = [m('भिंत आडवी गटार', '2', '8.40', '0.12', '0.60', d), m('भिंत चेंबर', '8', '1.00', '0.12', '0.80', d)]; cf = S(i3); u = ITEMS['3'][1]
    i4 = [m(f'भिंतीच्या बाजू {L_}', '4', '55.00', '', '0.55'), m(f'भिंतीच्या बाजू {U_}', '4', '55.00', '', '0.55'), m('आडवी गटार', '4', '8.40', '', '0.60'), m('चेंबर भिंत', '8', '1.00', '', '0.90', kind='struck'), m('चेंबर भिंत', '8', '1.00', '', '0.80')]
    i5 = [m(L_, '110', '0.50', '0.60'), m(U_, '104', '0.50', '0.60'), m('चेंबर झाकण', '4', '0.90', '0.90')]
    return {7: [note('बाब १ : गटारासाठी खोदकाम', '1', a), *i1, tot('1', S(i1)), note('बाब २ : मुरूम भराव', '2', b), *i2, tot('2', S(i2))],
            8: [note('बाब ३ : सिमेंट काँक्रीट एम २०', '3'), *i3, dict(kind='carried_forward', d='पुढील पानावर', q=f'{cf:.2f}', u=u)],
            9: [dict(kind='brought_forward', d='मागील पानावरून', q=f'{cf:.2f}', u=u, item='3'), *i3b, tot('3', cf + S(i3b)), note('बाब ४ : शटरिंग', '4', e), *i4, tot('4', S(i4)), note('बाब ५ : झाकण स्लॅब', '5', '02-12-26'), *i5, tot('5', S(i5))]}
CUBES = [('Drain bed, School Road', '540', '24.00'), ('Drain bed, School Road', '558', '24.80'), ('Drain bed, School Road', '522', '23.20')]
def world():
    c = T.Maker('village'); P = book(); draw = {}; Q = {}
    a = c.paper('v-agreement', 'agreement', 'Agreement with rate list', ['v-agreement-1'], NO, dn('15-10-2026'), FIRM); c.field(a, 'agreement_no', NO); tot = D(0)
    for i, (d, u, rate, q) in ITEMS.items(): am = r2(D(q) * D(rate)); tot += am; c.row(a, f'item-{i}', 'v-agreement-1', 'rate_line', d, i, unit=u, quantity=dn(q), rate=dn(money(rate)), amount=dn(money(am)))
    c.field(a, 'total', dn(money(tot)))
    b = c.paper('v-mb', 'measurement_book', 'Measurement book 18, pages 7 to 9', [f'v-mb-{p}' for p in P], 'MB 18', None, GP)
    for pg, L in P.items():
        item = None
        for j, x in enumerate(L):
            item = x.get('item') or item; k = x['kind']; rid = f'p{pg}-r{j + 1:02d}'; u = x.get('u') or ITEMS[item][1]
            r = c.row(b, rid, f'v-mb-{pg}', k, x['d'], item, unit=u, **{k: dn(x['q'])}) if k in ('total', 'carried_forward', 'brought_forward') else c.row(b, rid, f'v-mb-{pg}', {'struck': 'note'}.get(k, k), ('Struck out: ' if k == 'struck' else '') + x['d'], item, unit=u, **{n: dn(x[z]) if x.get(z) else None for n, z in (('date', 'date'), ('number', 'n'), ('length', 'L'), ('breadth', 'B'), ('depth', 'D'), ('quantity', 'q'))})
            draw[r['id']] = dict(x, unit=u)
            if k == 'total': Q[item] = D(x['q'])
    t = c.paper('v-cube', 'test_report', 'Cube test report', ['v-cube-1'], 'PTH/C/0958', '12-12-2026', 'Parikshan Demo Test House'); c.field(t, 'report_no', 'PTH/C/0958')
    for j, (d, load, s) in enumerate(CUBES): c.row(t, f'cube-{j + 1}', 'v-cube-1', 'test_line', d, '3', load=load, strength=s, date='12-11-2026', test_date='10-12-2026')
    v = c.paper('v-bill', 'running_bill', 'RA Bill 1', ['v-bill-1'], 'RA Bill 1', dn('15-12-2026'), FIRM); S = D(0); c.field(v, 'bill_no', dn('1')); c.field(v, 'agreement_no', NO); c.field(v, 'date', dn('15-12-2026'))
    for i, (d, u, rate, q) in ITEMS.items(): n, w = BILLED.get(i, f'{Q[i]:.2f}'), BILLRATE.get(i, rate); am = r2(D(n) * D(w)); S += am; c.row(v, f'item-{i}', 'v-bill-1', 'bill_line', d, i, unit=u, qty_this_bill=dn(n), rate=dn(money(w)), amount=dn(money(am)))
    cut = {k: r2(S * p / 100) for k, p in (('security_deposit', 5), ('income_tax', 2), ('labour_cess', 1))}; [c.field(v, k, dn(money(x))) for k, x in (('total', S), *cut.items(), ('net_payable', S - sum(cut.values())))]
    fix = D('14.80') - D('14.40'); held = {'1': r2(fix * 240), '2': r2((D('77.13') - Q['2']) * 465), '4': r2(Q['4'] * 40)}; day2 = sum((D(x['q']) for p in P.values() for x in p if x.get('date') == '19-11-26'), D(0)); wait = r2(day2 * 7650)
    for p in c.papers: [f.update(value=str(T.val(f['text'].translate(str.maketrans('०१२३४५६७८९', '0123456789')))) if f['value'] is not None else None) for f in [*p['fields'].values(), *(f for r in p['rows'] for f in r['figures'].values())]]
    return dict(id='village', name='शाळा रस्ता, नवगाव', pack='construction', papers=c.papers), draw, dict(claimed=str(S), held={k: str(x) for k, x in held.items()}, waiting=str(wait), payable=str(S - sum(held.values()) - wait), planted=['G1', 'G2', 'G3', 'G4'])
if sys.argv[1] == 'key':
    q, _, k = world(); (R0 / 'key/village.json').write_text(json.dumps(dict(project=q, money=k), ensure_ascii=False, indent=1)); print(len(q['papers']), 'papers', sum(len(p['rows']) for p in q['papers']), 'rows', k); sys.exit()
# ---------------------------------------------------------------- drawing
import numpy as np, cv2; sys.path.insert(0, str(R0 / 'make/page_maker')); import ink, lens, hand, printed, gen_dev as V
from ink import G, SS, words, tick, scribble
DV = '/opt/dlami/nvme/deva/fonts/'; X_ = {'d': 'Mukta-Regular', 'D': 'Mukta-Medium', 's': 'TiroDevanagariMarathi-Regular'}; _f = printed.font
printed.font = lambda n, z: printed.F.setdefault((n, z), G.ImageFont.truetype(DV + X_[n] + '.ttf', z)) if n in X_ else _f(n, z)
class Clerk(ink.Clerk):
    """Real Devanagari digits (UCI set, its test half, never used in training) and an open Devanagari hand font for words."""
    def __init__(s, seed, h, font, col):
        ink.bank(); V.dev.update(on=True, bank=V.Digits('val'), split='val'); s.r = np.random.default_rng(seed); p = s.p = V.Pen(s.r, h * SS); p.font = False; p.st = p.s2 = None; p.wordfont = True; p.tail = False; p.dot = 'base'; p.sw = max(p.sw, .1 * p.h); p.thick = max(p.thick, .12); p.fn = G.ImageFont.truetype(DV + font + '.ttf', p.fz); p.col = np.array(col, np.float32); s.h0 = p.h
    def write(s, L, t, *a, **k): return super().write(L, t.translate(str.maketrans('०१२३४५६७८९', '0123456789')) if not any(c.isalpha() for c in t) else t, *a, **k)
def W(L, t, x, y, z, a='ls', f='d'):      # printed Marathi words into a layer
    old = G.FD; G.FD = DV; b = words(L, t, x, y, z, X_[f], a); G.FD = old; return b
COLS = [('दिनांक', .1), ('कामाचा तपशील', .33), ('नग', .07), ('लांबी', .095), ('रुंदी', .095), ('खोली / उंची', .095), ('परिमाण', .125), ('शेरा', .09)]; BLUE, BLACK = hand.BLUE, hand.BLACK
SHOTS = {7: dict(tilt=.016, turn=.7, curl=.014, dark=.25), 8: dict(tilt=.026, turn=-1.2, curl=.018, dark=.32, spot=.2), 9: dict(tilt=.02, turn=1.0, curl=.012, dark=.28, noise=4.5)}
def page(pg, rows, draw):
    s = hand.Sheet(9500 + pg, 1700, 2400, (212, 232, 240)); r = s.r; c = Clerk(11, 31, 'Kalam-Regular', BLUE).page(810 + pg); INK, PR, RU, RD = (s.layer(n) for n in ('ink', 'print', 'rule', 'red')); x0, x1, top, gap = 62 * SS, 1640 * SS, 262 * SS, 82 * SS; X = x0 + np.cumsum([0] + [w for _, w in COLS]) * (x1 - x0); n = 24; bot = top + n * gap
    W(PR, 'मोजमाप पुस्तक', s.W / 2, 92 * SS, 44 * SS, 'ms'); W(PR, 'पान क्र. ' + dn(pg), x1 - 12 * SS, 96 * SS, 34 * SS, 'rs'); W(PR, 'पुस्तक क्र. १८', x0, 92 * SS, 28 * SS); W(PR, f'{GP}   नमुना (काल्पनिक)', x0, s.H - 40 * SS, 21 * SS); W(PR, 'मोजमापे मीटरमध्ये', x1, s.H - 40 * SS, 21 * SS, 'rs')
    for i, (t, _) in enumerate(COLS): W(PR, t, (X[i] + X[i + 1]) / 2, 216 * SS, 27 * SS, 'ms')
    for y, t in ((150 * SS, 3), (top - 14 * SS, 3), (bot, 3)): cv2.line(PR, (int(x0), int(y)), (int(x1), int(y)), .85, t, cv2.LINE_AA)
    for x in X: cv2.line(PR, (int(x), 150 * SS), (int(x), int(bot)), .8, 3, cv2.LINE_AA)
    [cv2.line(RU, (int(x0), int(top + (i + 1) * gap)), (int(x1), int(top + (i + 1) * gap)), .8, 2, cv2.LINE_AA) for i in range(n)]; i = 0
    for q, row in enumerate(rows):
        x = draw[row['id']]; k = x['kind']; F = {a: b for a, b in row['figures'].items()}; head = k == 'note'; tot = k in ('total', 'carried_forward', 'brought_forward'); i += head and q > 1; y = top + (i + .72) * gap + r.normal(0, .025 * gap); i += 1; B = []
        def put(f, t, a, align='mid', wide=.9, size=1.):
            if not t: return None
            w = X[a + 1] - X[a]; b = c.write(INK, t, X[a] + w * (1 - wide) / 2, y + r.normal(0, .015 * gap), w * wide, align, .4, size); B.append(b)
            if f in F: s.keep(F[f]['id'], t, b)
            return b
        put('date', F['date']['text'] if 'date' in F else '', 0, wide=.98); b = put('d', x['d'], 1, 'right' if tot else 'left', .94, .95 if tot or head else .8)
        if head: yy = b[3] + 6 * SS; cv2.line(INK, (int(b[0]), int(yy)), (int(b[2]), int(yy + r.normal(0, 2 * SS))), .85, int(1.5 * SS), cv2.LINE_AA)
        for a, f in ((2, 'number'), (3, 'length'), (4, 'breadth'), (5, 'depth')): put(f, F[f]['text'] if f in F else '', a)
        f = k if tot else 'quantity'
        if f in F:
            w = X[7] - X[6]
            if tot: b = c.write(INK, F[f]['text'], X[6] + .05 * w, y, .6 * w, 'left', .4); B += [b, c.write(INK, x['u'], b[2] + .05 * w, y, X[7] - b[2] - .08 * w, 'left', .3)]; [cv2.line(INK, (int(X[6] + 8 * SS), int(yy)), (int(X[7] - 8 * SS), int(yy)), .85, int(1.5 * SS), cv2.LINE_AA) for yy in (b[1] - 9 * SS, b[3] + 8 * SS)] if k != 'brought_forward' else None
            else: b = c.write(INK, F[f]['text'], X[6] + .06 * w, y, .68 * w, 'mid', .45); B.append(b)
            s.keep(F[f]['id'], F[f]['text'], b)
            if k == 'measurement': z = w * .13; ty = (b[1] + b[3]) / 2; tx = X[7] - z * 1.5; tick(RD, tx, ty, z, r, int(2.2 * SS)); s.mark('tick', (tx, ty - z * .7, tx + z * 1.2, ty + z * .45), colour='red')
        b = (min(v[0] for v in B), min(v[1] for v in B), max(v[2] for v in B), max(v[3] for v in B)); s.row[row['id']] = b
        if k == 'struck': mid = (b[1] + b[3]) / 2; u = np.linspace(b[0] - 14 * SS, X[7] - 10 * SS, 40); [cv2.polylines(INK, [np.int32(np.stack([u, mid + o * SS + 2.5 * SS * np.sin(u / 330 + o) + r.normal(0, 1, 40)], 1))], False, .95, int(1.8 * SS), cv2.LINE_AA) for o in (-3, 4)]; s.mark('struck_out', b)
    y = min(top + (i + 2.2) * gap, s.H - 80 * SS); sx = X[1] + 60 * SS; scribble(s.layer('eng'), sx, y, 270 * SS, 70 * SS, np.random.default_rng(58), int(2 * SS)); s.mark('signature', (sx, y - 90 * SS, sx + 280 * SS, y + 24 * SS)); c.write(INK, 'शाखा अभियंता', sx + 320 * SS, y, 260 * SS)
    s.I *= (1 - .045 * cv2.GaussianBlur(np.fliplr(np.roll(INK, int(.4 * gap), 0)), (0, 0), 2 * SS))[..., None]; I = s.done(dict(ink=(BLUE,), print=((66, 58, 54), .85), rule=((205, 176, 140), .75), red=(hand.RED, .85), eng=(BLACK,))); pic, wp, q = lens.photo(I, 500 + pg, spine='left' if pg % 2 else 'right', width=2000, **SHOTS[pg]); o = hand.finish(s, pic, wp); o['drawn'] = True; return pic, q, o
P, H_ = printed.P, printed.Q; Doc, cell = printed.Doc, printed.cell
def agreement(p):
    a = Doc('d', 'D'); x = 120; F = p['fields']; a.text(P / 2, 150, GP, 46, 'D', 'ms'); a.text(P / 2, 196, 'तालुका देवगाव (काल्पनिक नमुना)', 25, a='ms'); a.line(x, 222, P - x, 222, t=3); a.text(P / 2, 292, 'कामाचा करारनामा व दरपत्रक', 36, 'D', 'ms'); y = 360
    for l, t, f in (('करार क्र.', NO, F['agreement_no']), ('दिनांक', p['date'], None), ('कामाचे नाव', WORK, None), ('ठेकेदाराचे नाव', FIRM, None), ('कामाची मुदत', dn('4') + ' महिने', None)): a.text(x, y, l, 27, 'D'); a.text(x + 260, y, ':', 27); a.text(x + 290, y, t, 27, fig=f); y += 46
    y += 14
    for i, t in enumerate(('दरपत्रकातील परिमाणापेक्षा जास्त कामाचे पैसे लेखी मंजुरीशिवाय दिले जाणार नाहीत.', 'काँक्रीटचे पैसे प्रत्येक दिवसाच्या घन चाचणी अहवालाशिवाय दिले जाणार नाहीत.', 'प्रत्येक देयकातून सुरक्षा ठेव ५%, आयकर २% व कामगार उपकर १% वजा केला जाईल.')): a.text(x, y, dn(i + 1) + '.', 26); y = a.para(x + 46, y, t, P - 2 * x - 60, 26, 1.5) + 8
    R = p['rows']; y = a.table(x, y + 16, [('बाब क्र.', 100, 'm'), ('कामाचा तपशील', 560, 'l'), ('परिमाण', 170, 'r'), ('एकक', 110, 'm'), ('दर (रु.)', 200, 'r'), ('रक्कम (रु.)', 274, 'r')], [[dn(r['item_no']), a.wrap(r['description'], 560, 25), cell(r, 'quantity'), r['figures']['quantity']['unit'], cell(r, 'rate'), cell(r, 'amount')] for r in R], 25, 84, 66, ids=[r['id'] for r in R])
    a.text(1180, y + 50, 'एकूण', 28, 'D', 'rs'); a.text(x + 1414 - 11, y + 50, F['total']['text'], 28, 'D', 'rs', fig=F['total']); y = 2080; a.sign(x + 30, y, 300, 90, 81); a.sign(1070, y, 330, 90, 82, (60, 44, 40)); a.text(x, y + 62, 'ठेकेदार', 26); a.text(1070, y + 62, 'ग्रामसेवक', 26); return [printed.end(a, lens.scan(a.flat(51), 51, .6, dots=1))]
def bill(p):
    a = Doc('d', 'D'); x = 110; F = p['fields']; a.text(P / 2, 140, GP, 42, 'D', 'ms'); a.text(P / 2, 196, 'चालू देयकाचा गोषवारा', 32, 'D', 'ms'); a.line(x, 222, P - x, 222, t=3); a.text(x, 286, 'देयक क्र.', 26, 'D'); a.text(x + 190, 286, F['bill_no']['text'], 27, fig=F['bill_no']); a.text(1010, 286, 'दिनांक', 26, 'D'); a.text(1130, 286, F['date']['text'], 26, fig=F['date']); a.text(x, 330, 'करार क्र.', 26, 'D'); a.text(x + 190, 330, F['agreement_no']['text'], 26, fig=F['agreement_no']); a.text(1010, 330, 'ठेकेदार', 26, 'D'); a.text(1130, 330, FIRM, 26); a.text(x, 374, 'कामाचे नाव', 26, 'D'); a.text(x + 190, 374, WORK, 26); R = p['rows']; pg = {'1': '७', '2': '७', '3': '८, ९', '4': '९', '5': '९'}
    y = a.table(x, 420, [('बाब क्र.', 90, 'm'), ('कामाचा तपशील', 470, 'l'), ('एकक', 100, 'm'), ('पुस्तक\nपान', 110, 'm'), ('या देयकातील\nपरिमाण', 200, 'r'), ('दर (रु.)', 190, 'r'), ('रक्कम (रु.)', 274, 'r')], [[dn(r['item_no']), a.wrap(r['description'], 470, 25), r['figures']['qty_this_bill']['unit'], pg[r['item_no']], cell(r, 'qty_this_bill'), cell(r, 'rate'), cell(r, 'amount')] for r in R], 25, 88, 88, ids=[r['id'] for r in R]); y += 52
    for l, k in (('एकूण', 'total'), ('सुरक्षा ठेव ५% वजा', 'security_deposit'), ('आयकर २% वजा', 'income_tax'), ('कामगार उपकर १% वजा', 'labour_cess'), ('देय रक्कम', 'net_payable')): z = 'D' if k in ('total', 'net_payable') else None; a.text(1240, y, l, 27, z, 'rs'); a.text(x + 1434 - 11, y, F[k]['text'], 27, z, 'rs', fig=F[k]); y += 48
    a.text(x, 1560, 'सोबत : मोजमाप पुस्तक पान ७ ते ९, घन चाचणी अहवाल', 25); a.sign(150, 1900, 290, 80, 81); a.text(150, 1958, 'ठेकेदार', 26); a.sign(1090, 1900, 290, 80, 58, (60, 44, 40)); a.text(1090, 1958, 'शाखा अभियंता', 26); return [printed.end(a, lens.photo(a.flat(52), 52, tilt=.018, turn=-.8, dark=.24, width=1900))]
def cube(p):
    a = Doc('a', 'A'); x = 110; F = p['fields']; a.text(P / 2, 150, p['party'].upper(), 40, 'A', 'ms'); a.text(P / 2, 192, 'Invented laboratory for a sample file', 22, a='ms'); a.line(x, 220, P - x, 220, t=3); a.text(P / 2, 290, 'CUBE STRENGTH TEST REPORT', 32, 'A', 'ms'); y = 360
    for l, t, f in (('Report No.', F['report_no']['text'], F['report_no']), ('Date', p['date'], None), ('Work', 'School road and drain, Navgaon Gram Panchayat', None), ('Concrete', 'M20, cubes 150 x 150 x 150 mm, tested at 28 days', None)): a.text(x, y, l, 24, 'A'); a.text(x + 190, y, t, 24, fig=f); y += 42
    y = a.table(x, y + 10, [('Sr.', 64, 'm'), ('Place of concrete', 420, 'l'), ('Cast on', 210, 'm'), ('Tested on', 210, 'm'), ('Load\n(kN)', 230, 'm'), ('Strength\n(N/sq mm)', 300, 'm')], [[str(i + 1), r['description'], cell(r, 'date'), cell(r, 'test_date'), cell(r, 'load'), cell(r, 'strength')] for i, r in enumerate(p['rows'])], 24, 66, 84, ids=[r['id'] for r in p['rows']]); a.para(x, y + 70, 'Needed for M20: every cube 20.00 N/sq mm or more. All cubes in this report pass. The report covers only the casting date printed above.', 1420, 24); a.stamp(760, 1880, 240, 'PARIKSHAN DEMO TEST HOUSE', ['TESTED'], 24, (120, 90, 30)); a.sign(1130, 2010, 300, 86, 79); a.text(1130, 2070, 'Signed for the laboratory', 23); return [printed.end(a, lens.scan(a.flat(53), 53, -.7, grey=True, dirt=1.))]
q, draw, _ = world(); PP = {p['id']: p for p in q['papers']}; O = R0 / 'papers/village'; O.mkdir(parents=True, exist_ok=True); out = {}
def save(pid, f, pic, ql, meta): cv2.imwrite(str(O / f), pic, [cv2.IMWRITE_JPEG_QUALITY, ql]); out[pid] = dict(file=f'village/{f}', pdf_page=None, **meta); print(pid, pic.shape, len(meta['figures']), flush=True)
for pid in PP['v-mb']['page_ids']: pg = int(pid.split('-')[-1]); save(pid, f'mojmap_pustak_{pg}.jpg', *page(pg, [r for r in PP['v-mb']['rows'] if r['page_id'] == pid], draw))
for p, f, n in (('v-agreement', agreement, 'karar.jpg'), ('v-bill', bill, 'deyak_1.jpg'), ('v-cube', cube, 'cube_test_report_0958.jpg')): save(PP[p]['page_ids'][0], n, *f(PP[p])[0])
(R0 / 'key/village_pages.json').write_text(json.dumps(out, ensure_ascii=False))
