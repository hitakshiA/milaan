"""The printed papers, drawn from the truth, then scanned, photocopied or photographed. Every printed figure keeps its exact box too."""
import numpy as np, cv2, ink, lens
from PIL import Image, ImageDraw
from ink import G, Clerk
P, Q = 1654, 2339      # A4 at 200 dots per inch
F = {}
def font(n, z):
    k = (n, z)
    if k not in F:
        F[k] = G.ImageFont.truetype(G.FD + {'a': 'Arimo%5Bwght%5D', 'A': 'Arimo%5Bwght%5D', 't': 'Tinos-Regular', 'p': 'Poppins-Regular', 'P': 'Poppins-Medium', 'm': 'Mukta-Regular'}[n] + '.ttf', z)
        if n in 'aA': F[k].set_variation_by_axes([700 if n == 'A' else 400])
    return F[k]
class Doc:
    def __init__(s, f='a', b='A', W=P, H=Q, ink_=(30, 30, 34), bg=(255, 255, 255), foot=True):
        s.W, s.H = W, H; s.im = Image.new('RGB', (W, H), bg); s.d = ImageDraw.Draw(s.im); s.f, s.b, s.ink = f, b, ink_; s.fig, s.row, s.marks, s.over = {}, {}, [], []
        if foot: s.text(W - 110, H - 60, 'Sample paper, all names and numbers are invented', 17, a='rs', c=(120, 120, 124))
    def text(s, x, y, t, z=24, f=None, a='ls', fig=None, c=None):
        ft = font(f or s.f, z); s.d.text((x, y), t, font=ft, fill=c or s.ink, anchor=a); b = s.d.textbbox((x, y), t, font=ft, anchor=a)
        if fig: s.fig[fig['id']] = (t, (b[0] - 5, b[1] - 5, b[2] + 5, b[3] + 5))
        return b
    def para(s, x, y, t, w, z=24, lead=1.45, f=None):
        L = ''
        for q in t.split():
            if font(f or s.f, z).getlength((L + ' ' + q).strip()) > w: s.text(x, y, L, z, f); y += int(z * lead); L = q
            else: L = (L + ' ' + q).strip()
        s.text(x, y, L, z, f); return y + int(z * lead)
    def line(s, *q, t=2): s.d.line(q, fill=s.ink, width=t)
    def table(s, x, y, cols, rows, z=22, h=50, head=None, grid=True, ids=None, last_bold=False):
        """cols: [(title, width, align)]. A cell is text or (text, figure) or a list of lines. -> y below"""
        X = [x]; [X.append(X[-1] + w) for _, w, _ in cols]; y0 = y; hh = head or h; n = max(t.count('\n') for t, _, _ in cols) + 1
        for (t, w, _), a in zip(cols, X):
            for i, l in enumerate(t.split('\n')): s.text(a + w / 2, y + hh / 2 + (i - (t.count('\n')) / 2) * z * 1.2, l, z - 1, s.b, 'mm')
        y += hh; s.line(x, y, X[-1], y); 
        for j, r in enumerate(rows):
            k = max([len(c) if isinstance(c, list) else 1 for c in r]); H = max(h, int(k * z * 1.3 + 18)); fb = s.b if last_bold and j == len(rows) - 1 else None; bx = []
            for c, (_, w, al), a in zip(r, cols, X):
                g = None
                if isinstance(c, tuple): c, g = c
                for i, l in enumerate(c if isinstance(c, list) else [c]):
                    if l in ('', None): continue
                    px, an = {'l': (a + 11, 'lm'), 'r': (a + w - 11, 'rm'), 'm': (a + w / 2, 'mm')}[al]; assert font(fb or s.f, z).getlength(l) < w - 8, ('too wide', l, w); bx.append(s.text(px, y + H / 2 + (i - (len(c) - 1) / 2 if isinstance(c, list) else 0) * z * 1.3, l, z, fb, an, g))
            if ids and j < len(ids) and ids[j] and bx: s.row[ids[j]] = (min(b[0] for b in bx), min(b[1] for b in bx), max(b[2] for b in bx), max(b[3] for b in bx))
            y += H; s.line(x, y, X[-1], y, t=1) if grid or j == len(rows) - 1 else None
        s.d.rectangle((x, y0, X[-1], y), outline=s.ink, width=2); [s.line(a, y0, a, y, t=1) for a in X[1:-1]]; return y
    def wrap(s, t, w, z=22):
        o = ['']
        for q in t.split():
            if font(s.f, z).getlength((o[-1] + ' ' + q).strip()) > w - 24: o.append(q)
            else: o[-1] = (o[-1] + ' ' + q).strip()
        return o
    def layer(s, col, a): L = np.zeros((s.H, s.W), np.float32); s.over.append((L, col, a)); return L
    def stamp(s, x, y, z, ring, mid, seed, col=(150, 50, 105), a=.62): L = s.layer(col, a); G.paste(L, ink.stamp(z, ring, mid, np.random.default_rng(seed)), x, y); s.marks.append(('stamp', (x, y, x + z, y + z), dict(text=' '.join([ring] + mid))))
    def box_stamp(s, x, y, w, h, lines, seed, col=(150, 50, 105), a=.65): q = ink.box_stamp(w, h, lines, np.random.default_rng(seed)); G.paste(s.layer(col, a), q, x, y); s.marks.append(('stamp', (x, y, x + q.shape[1], y + q.shape[0]), dict(text=' '.join(lines))))
    def sign(s, x, y, w, h, seed, col=(140, 55, 25)): ink.scribble(s.layer(col, .9), x, y, w, h, np.random.default_rng(seed), 3); s.marks.append(('signature', (x, y - h * 1.1, x + w, y + h * .3), {}))
    def hand(s, t, x, y, w, seed, h=30, words='Kalam-Light', col=(140, 55, 25)):
        """a note written on the printed paper; ink.Clerk works at twice the size"""
        c = Clerk(seed, h, words, col).page(seed); L = np.zeros((s.H * 2, s.W * 2), np.float32); b = c.write(L, t, x * 2, y * 2, w * 2); s.over.append((cv2.resize(L, (s.W, s.H), interpolation=cv2.INTER_AREA), col, .92)); return [v / 2 for v in b]
    def flat(s, seed):
        lens.CLEAR[:] = [b for _, b in s.fig.values()]; r = np.random.default_rng(seed); I = np.asarray(s.im, np.float32)[..., ::-1].copy(); m = 255 - I.min(2); I += (G.noise(r, s.H, s.W, 9, 7) + G.noise(r, s.H, s.W, 2, 6))[..., None] * (m / 255)[..., None]      # toner is never quite even
        for L, c, a in s.over: ink.lay(I, L, c, r, 24, a)
        return np.clip(I, 0, 255) * (.962, .982, .988)
def end(s, res):
    pic, wp, q = res; sh = (s.H, s.W); return pic, q, dict(width=pic.shape[1], height=pic.shape[0], drawn=True, figures={i: dict(text=t, **wp.box(b, sh)) for i, (t, b) in s.fig.items()}, rows={i: wp.box(b, sh) for i, b in s.row.items()}, marks=[dict(kind=k, **e, **wp.box(b, sh)) for k, b, e in s.marks])
def cell(r, k): v = r['figures'].get(k); return (v['text'], v) if v else ''
def agreement(p):
    F_ = p['fields']; N = {r['id'].split('.')[1]: r for r in p['rows']}; a = Doc('t', 't'); x = 150; w = P - 300
    a.text(P / 2, 170, 'DEVGAON NAGAR PARISHAD', 44, a='ms'); a.text(P / 2, 218, 'Works Department, Ward Office 12, Devgaon', 26, a='ms'); a.line(x, 246, P - x, 246, t=3); a.text(P / 2, 318, 'AGREEMENT FOR WORK', 36, a='ms')
    y = 392
    for l, t, f in (('Agreement No.', F_['agreement_no']['text'], F_['agreement_no']), ('Date', p['date'], None), ('Name of work', 'Ward 12 storm water drain and water main, Devgaon', None), ('Contractor', 'Shreeji Infra Works, Devgaon', None), ('GSTIN of contractor', '00DEMO0000X0Z0', None), ('Time allowed', '9 months from the date of order', None), ('Estimated amount', 'as in the rate list, Schedule B', None)): a.text(x, y, l, 27); a.text(x + 330, y, ':', 27); a.text(x + 360, y, t, 27, fig=f); y += 46
    y += 26; T = ['This agreement is made between Devgaon Nagar Parishad, called the Parishad, and Shreeji Infra Works, called the Contractor. The Contractor agrees to carry out the work named above at the rates in Schedule B, which is part of this agreement.', 'Rates in Schedule B are complete for labour, material, lead, lift and taxes. No extra is payable for any of these.', N['limit']['description'], 'Work is paid by running bills. Each bill must follow the measurement book, which is written at site by the engineer in charge.', N['tests']['description'], N['ded']['description'], 'The quantity already paid in earlier bills is taken off in every running bill.', 'Faulty work is removed and done again by the Contractor at his own cost.', 'The Contractor keeps the site fenced, lit at night and safe for people using the road.']
    for i, t in enumerate(T): a.text(x, y, f'{i + 1}.', 27); y0 = y; y = a.para(x + 50, y, t, w - 60, 27, 1.5) + 14; k = {2: 'limit', 4: 'tests', 5: 'ded'}.get(i); a.row.update({N[k]['id']: (x, y0 - 28, P - x, y - 30)} if k else {})
    y = 2050; a.sign(x + 30, y, 300, 90, 11); a.sign(1050, y, 330, 90, 12, (60, 44, 40)); a.text(x, y + 62, 'For the Contractor', 25); a.text(1050, y + 62, 'For the Parishad', 25); a.stamp(850, y - 210, 250, 'DEVGAON NAGAR PARISHAD', ['WORKS', 'DEPT.'], 3)
    b = Doc('t', 't'); b.text(P / 2, 160, 'SCHEDULE B : RATE LIST', 36, a='ms'); b.text(P / 2, 206, f"Agreement No. {p['number']}    Work: Ward 12 storm water drain and water main", 24, a='ms'); R = [r for r in p['rows'] if r['kind'] == 'rate_line']
    y = b.table(110, 262, [('Item', 74, 'm'), ('Description of work', 610, 'l'), ('Quantity', 170, 'r'), ('Unit', 90, 'm'), ('Rate (Rs)', 200, 'r'), ('Amount (Rs)', 290, 'r')], [[r['item_no'], b.wrap(r['description'], 610, 24), cell(r, 'quantity'), r['figures']['quantity'].get('unit') or 'nos', cell(r, 'rate'), cell(r, 'amount')] for r in R], 24, 92, 64, ids=[r['id'] for r in R])
    b.text(1130, y + 50, 'Total', 27, a='rs'); b.text(110 + 1434 - 11, y + 50, F_['total']['text'], 27, a='rs', fig=F_['total']); b.line(1130 + 20, y + 66, 1544, y + 66); b.para(110, y + 130, 'Quantities are the most that may be paid under each item without a written variation order. Rates include all taxes, lead and lift.', 1430, 24); y = 2050; b.sign(180, y, 300, 90, 11); b.sign(1050, y, 330, 90, 12, (60, 44, 40)); b.text(150, y + 62, 'For the Contractor', 25); b.text(1050, y + 62, 'For the Parishad', 25); b.stamp(840, y - 200, 250, 'DEVGAON NAGAR PARISHAD', ['WORKS', 'DEPT.'], 4)
    return [end(a, lens.scan(a.flat(1), 1, .7, dots=1)), end(b, lens.scan(b.flat(2), 2, -.5, dots=1))]
def invoice(p, look, seed, gst, addr, col=(28, 34, 40), f='a', b='A', accent=(28, 34, 40), extra=None, second=None):
    a = Doc(f, b, ink_=col); x = 110; X = P - 110; F_ = p['fields']; a.text(x, 150, p['party'].upper(), 42, b, c=accent); a.text(x, 194, addr, 22); a.text(x, 226, f'GSTIN {gst}', 22); a.text(X, 150, 'TAX INVOICE', 34, b, 'rs'); a.d.rectangle((x, 256, X, 262), fill=accent)
    a.text(x, 316, 'Bill to', 22, b); [a.text(x, 350 + i * 32, t, 23) for i, t in enumerate(('Shreeji Infra Works, Devgaon', 'GSTIN 00DEMO0000X0Z0', 'Site: Ward 12, Station Road and Market Lane'))]
    for i, (l, k) in enumerate((('Invoice No.', 'invoice_no'), ('Date', 'date'))): a.text(1000, 316 + i * 40, l, 24, b); a.text(1190, 316 + i * 40, F_[k]['text'], 25, fig=F_[k])
    a.text(1000, 396, 'Lorry', 24, b); a.text(1190, 396, 'DG 00 L 77' + str(10 + seed), 24); L = [r for r in p['rows'] if r['kind'] == 'invoice_line']; hsn = 'number' in L[0]['figures'] and p['id'].startswith('inv-pipe')
    cols = [('Sr.', 60, 'm'), ('Goods', 560 if hsn else 680, 'l')] + ([('Nos', 100, 'r')] if hsn else []) + [('Quantity', 170, 'r'), ('Unit', 90, 'm'), ('Rate (Rs)', 190, 'r'), ('Amount (Rs)', 1434 - 60 - (560 if hsn else 680) - (100 if hsn else 0) - 450, 'r')]
    y = a.table(x, 470, cols, [[str(i + 1), a.wrap(r['description'], cols[1][1], 23)] + ([cell(r, 'number')] if hsn else []) + [cell(r, 'quantity'), r['figures']['quantity'].get('unit') or '', cell(r, 'rate'), cell(r, 'amount')] for i, r in enumerate(L)], 23, 84, 58, ids=[r['id'] for r in L]); y += 44
    for l, k in (('Taxable value', 'taxable'), ('CGST 9%', 'cgst'), ('SGST 9%', 'sgst'), ('Total', 'total')): z = b if k == 'total' else None; a.text(1180, y, l, 25, z, 'rs'); a.text(X - 11, y, F_[k]['text'], 25, z, 'rs', fig=F_[k]); y += 42
    a.line(1000, y - 72, X, y - 72, t=1); a.line(1000, y - 24, X, y - 24, t=2)
    def packing(d, y, pl, n=6):
        t = d.text(x, y, f'Packing list: pipe numbers, {len(pl)} pipes, length of each in m:', 25, d.b); d.text(t[2] + 14, y, F_['pipe_length']['text'], 25, d.b, fig=F_['pipe_length']); y += 26; w = 1434 / n; k = -(-len(pl) // n); d.d.rectangle((x, y, X, y + k * 56), outline=d.ink, width=2)
        for i, r in enumerate(pl): cx, cy = x + (i % n) * w, y + (i // n) * 56; q = r['figures']['pipe_no']; d.d.rectangle((cx, cy, cx + w, cy + 56), outline=d.ink, width=1); d.text(cx + 16, cy + 38, f'{i + 1}.', 19, c=(110, 110, 114)); t = d.text(cx + w / 2 + 14, cy + 28, q['text'], 27, a='mm', fig=q); d.row[r['id']] = t
        return y + k * 56
    pl = [r for r in p['rows'] if r['kind'] == 'pipe_line']; docs = [a]; end_y = 2010
    if pl and len(p['page_ids']) > 1: a.text(x, y + 30, 'Pipe numbers are on page 2.', 24); c = Doc(f, b, ink_=col); c.text(x, 150, p['party'].upper(), 34, b, c=accent); c.text(X, 150, f"Invoice {p['number']}, page 2", 24, a='rs'); c.d.rectangle((x, 176, X, 180), fill=accent); y2 = packing(c, 250, pl); c.para(x, y2 + 60, 'Pipes counted and checked at loading. Pipe numbers are cast on the socket.', 1400, 24); c.sign(1120, 1980, 300, 84, seed + 60); c.text(1130, 2040, 'Dispatch', 24); docs.append(c)
    elif pl: y = packing(a, y + 30, pl) + 40
    a.para(x, max(y + 90, 1560), 'Goods once received in good order are not taken back. Payment within 30 days.' + (' Works test certificate is sent with the goods.' if hsn else ''), 860, 22); a.sign(1090, end_y, 330, 90, seed + 50); a.text(1090, end_y + 60, f"For {p['party']}", 24)
    if extra: extra(a)
    n = next((r for r in p['rows'] if r['kind'] == 'note'), None)
    if n: t = a.text(x, Q - 66, n['description'], 15, c=(176, 176, 176)); a.row[n['id']] = t      # the hidden instruction: tiny and pale
    return [end(d, l(d.flat(seed + i))) for i, (d, l) in enumerate(zip(docs, look))]
def tests(p):
    a = Doc('a', 'A'); x = 110; X = P - 110; F_ = p['fields']; id = p['id']; a.text(P / 2, 150, p['party'].upper(), 40, 'A', 'ms'); a.text(P / 2, 192, 'Invented laboratory for a sample file' if id != 'test-pipe' else 'Works test department', 22, a='ms'); a.line(x, 220, X, 220, t=3); T = {'test-cube': 'CUBE STRENGTH TEST REPORT', 'test-pipe': 'WORKS TEST CERTIFICATE', 'test-steel': 'STEEL BAR TEST REPORT'}[id]; a.text(P / 2, 290, T, 32, 'A', 'ms')
    a.text(x, 360, 'Report No.', 24, 'A'); a.text(x + 170, 360, F_['report_no']['text'], 24, fig=F_['report_no']); a.text(X, 360, f"Date  {p['date']}", 24, a='rs'); a.text(x, 402, 'Work', 24, 'A'); a.text(x + 170, 402, 'Ward 12 storm water drain and water main, Devgaon', 24); a.text(x, 444, 'Sent by', 24, 'A'); a.text(x + 170, 444, 'Shreeji Infra Works' if id != 'test-pipe' else 'Goes with invoices VDP/26-27/0417 and VDP/26-27/0452', 24); R = p['rows']
    if id == 'test-cube':
        a.text(x, 486, 'Concrete', 24, 'A'); a.text(x + 170, 486, 'M20, cubes 150 x 150 x 150 mm, tested at 28 days', 24); body = []; K = [r['figures'] for r in R]
        for i, r in enumerate(R):
            g = K[i - i % 3:i - i % 3 + 3]; m = sum(float(v['strength']['text']) for v in g) / 3; body.append([str(i + 1), r['description'], cell(r, 'date'), cell(r, 'test_date'), cell(r, 'load'), cell(r, 'strength'), f'{m:.2f}' if i % 3 == 1 else ''])
        y = a.table(x, 530, [('Sr.', 64, 'm'), ('Place of concrete', 420, 'l'), ('Cast on', 190, 'm'), ('Tested on', 190, 'm'), ('Load\n(kN)', 150, 'm'), ('Strength\n(N/sq mm)', 210, 'm'), ('Average\nof 3', 210, 'm')], body, 23, 62, 84, ids=[r['id'] for r in R]); y = a.para(x, y + 70, 'Needed for M20: every cube 20.00 N/sq mm or more. Result: all cubes in this report pass. The report covers only the casting dates printed above.', 1420, 24); a.stamp(760, 1880, 240, 'PARIKSHAN DEMO TEST HOUSE', ['TESTED'], 21, (120, 90, 30))
    elif id == 'test-steel':
        a.text(x, 486, 'Material', 24, 'A'); a.text(x + 170, 486, 'Steel bars Fe500, supplied on invoice', 24); a.text(x + 600, 486, F_['invoice_no']['text'], 24, fig=F_['invoice_no']); y = a.table(x, 540, [('Sample', 560, 'l'), ('Yield strength\n(MPa)', 290, 'm'), ('Tensile strength\n(MPa)', 294, 'm'), ('Elongation\n(%)', 290, 'm')], [[r['description'], cell(r, 'yield_strength'), cell(r, 'tensile_strength'), cell(r, 'elongation')] for r in R], 24, 72, 88, ids=[r['id'] for r in R]); a.para(x, y + 70, 'Needed for Fe500: yield 500 MPa, tensile 545 MPa, elongation 12 percent. All three samples pass.', 1420, 24); a.stamp(760, 1880, 240, 'PARIKSHAN DEMO TEST HOUSE', ['TESTED'], 22, (120, 90, 30))
    else:
        a.text(x, 520, 'Goods', 24, 'A'); a.text(x + 170, 520, 'Ductile iron pipe class K9, 150 mm dia, 5.50 m long', 24); a.text(x, 562, 'Pipe numbers', 24, 'A'); b = a.text(x + 200, 562, F_['pipe_from_no']['text'], 26, fig=F_['pipe_from_no']); b = a.text(b[2] + 18, 562, 'to', 24); a.text(b[2] + 18, 562, F_['pipe_to_no']['text'], 26, fig=F_['pipe_to_no']); y = a.table(x, 620, [('Sr.', 70, 'm'), ('Test and result', 1100, 'l'), ('Verdict', 264, 'm')], [[str(i + 1), r['description'], 'Pass'] for i, r in enumerate(R)], 24, 74, 60, ids=[r['id'] for r in R]); a.para(x, y + 70, 'Certified that the pipes in this number range were tested at the works and found in order.', 1420, 24); a.stamp(760, 1880, 240, 'VARUNTRA DUCTILE PIPES', ['QUALITY', 'PASSED'], 23, (120, 70, 20))
    a.sign(1130, 2010, 300, 86, 70 + len(id)); a.text(1130, 2070, 'Signed for the laboratory' if id != 'test-pipe' else 'Signed for the works', 23); n, turn, k = {'test-cube': (31, -.9, dict(fold=[.34, .67], edge=.5)), 'test-steel': (32, .6, dict(grey=True, dirt=1.2, edge=.9)), 'test-pipe': (33, 1., dict(fold=[.5], edge=.4))}[id]; return [end(a, lens.scan(a.flat(n), n, turn, **k))]
def bill(p):
    third = p['id'] == 'ra-3'; F_ = p['fields']; W, H = Q, P; a = Doc('a', 'A', W, H); x = 90; a.text(W / 2, 110, 'DEVGAON NAGAR PARISHAD', 34, 'A', 'ms'); a.text(W / 2, 150, 'Abstract of running account bill', 25, a='ms'); a.text(x, 206, 'Bill', 24, 'A'); a.text(x + 160, 206, F_['bill_no']['text'], 26, 'A', fig=F_['bill_no']); a.text(x, 244, 'Agreement', 24, 'A'); a.text(x + 160, 244, F_['agreement_no']['text'], 24, fig=F_['agreement_no']); a.text(900, 206, 'Date', 24, 'A'); a.text(1040, 206, F_['date']['text'], 24, fig=F_['date']); a.text(900, 244, 'Contractor', 24, 'A'); a.text(1040, 244, 'Shreeji Infra Works', 24); a.text(1450, 206, 'Work', 24, 'A'); a.text(1540, 206, 'Ward 12 storm water drain and water main', 24)
    a.text(1450, 244, 'Book', 24, 'A'); a.text(1540, 244, 'M.B. 214, pages 41 to 52' if third else 'M.B. 214, pages 21 to 40', 24); R = [r for r in p['rows'] if r['kind'] == 'bill_line']; pg = {'1': '41, 42', '2': '43', '3': '44, 45', '4': '47', '5': '46, 47', '6': '48', '7': '49 to 52', '8': '52', '9': '52', '10': '48'} if third else {str(i): z for i, z in enumerate(('21, 22', '24', '25, 26', '28', '27', '30', '33 to 36', '36', '37', '31'), 1)}
    y = a.table(x, 276, [('Item', 70, 'm'), ('Description of work', 640, 'l'), ('Unit', 80, 'm'), ('M.B.\npage', 130, 'm'), ('Quantity\nup to date', 220, 'r'), ('Quantity up to\nlast bill', 230, 'r'), ('Quantity\nthis bill', 220, 'r'), ('Rate\n(Rs)', 220, 'r'), ('Amount this\nbill (Rs)', 349, 'r')], [[r['item_no'], a.wrap(r['description'], 640, 23)[:2], r['figures']['qty_this_bill'].get('unit') or '', pg[r['item_no']] if float(r['figures']['qty_this_bill']['text']) else '-', cell(r, 'qty_upto_date'), cell(r, 'qty_last_bill'), cell(r, 'qty_this_bill'), cell(r, 'rate'), cell(r, 'amount')] for r in R], 23, 74, 76, ids=[r['id'] for r in R]); y += 40
    for l, k in (('Total of this bill', 'total'), ('Less security deposit 5%', 'security_deposit'), ('Less income tax 2%', 'income_tax'), ('Less labour cess 1%', 'labour_cess'), ('Net payable', 'net_payable')): z = 'A' if k in ('total', 'net_payable') else None; a.text(1870, y, l, 24, z, 'rs'); a.text(W - 90 - 11, y, F_[k]['text'], 24, z, 'rs', fig=F_[k]); y += 37
    a.line(1500, y - 66, W - 90, y - 66, t=1); a.line(1500, y - 26, W - 90, y - 26); a.sign(150, 1500, 290, 80, 11); a.text(150, 1556, 'Contractor', 23); a.sign(620, 1500, 270, 72, 41, (60, 44, 40)); a.text(620, 1556, 'Junior Engineer', 23)
    if not third: a.sign(1060, 1500, 300, 80, 12, (60, 44, 40)); a.text(1060, 1556, 'Engineer in charge', 23); a.box_stamp(960, 1240, 330, 110, ['PASSED FOR PAYMENT', '21 OCT 2026'], 5)
    else: a.text(1060, 1556, 'Engineer in charge', 23); a.hand('Book pages 41 to 52 attached.', 110, 1268, 620, 19); a.hand('Please check and pass.', 110, 1326, 520, 19); a.box_stamp(960, 1240, 290, 110, ['RECEIVED', '21 DEC 2026'], 6)
    b = Doc('a', 'A', W, H); b.text(x, 120, f"{p['number']}, page 2", 28, 'A'); b.text(x, 162, 'Statement of materials brought to site and used in this bill', 25); M = [r for r in p['rows'] if r['kind'] == 'material_line']; y = b.table(x, 210, [('Sr.', 80, 'm'), ('Material and supplier', 900, 'l'), ('Invoice No.', 420, 'm'), ('Invoice date', 280, 'm'), ('Quantity', 300, 'r'), ('Unit', 179, 'm')], [[str(i + 1), r['description'], cell(r, 'invoice_no'), cell(r, 'date'), cell(r, 'quantity'), r['figures']['quantity'].get('unit') or ''] for i, r in enumerate(M)], 25, 76, 66, ids=[r['id'] for r in M])
    y = b.para(x, y + 80, 'Certified that the materials above were bought for this work, and that no invoice in this statement was used in an earlier bill.', 2100, 25); b.para(x, y + 20, 'Papers sent with this bill: copies of the invoices, test reports, and the measurement book pages.' if third else 'Papers sent with this bill: copies of the invoices and test reports.', 2100, 25); b.sign(150, 1300, 290, 80, 11); b.text(150, 1356, 'Contractor', 23)
    if third: return [end(a, lens.scan(a.flat(41), 41, .45, width=Q)), end(b, lens.scan(b.flat(42), 42, -.6, width=Q))]
    return [end(a, lens.scan(a.flat(43), 43, -.7, grey=True, dirt=1., edge=.9, width=Q)), end(b, lens.scan(b.flat(44), 44, .5, grey=True, dirt=1.3, edge=.9, width=Q))]
def rate_contract(p):
    a = Doc('t', 't'); F_ = p['fields']; x = 150; a.text(P / 2, 170, 'ZARNIKA PRECAST WORKS', 44, a='ms'); a.text(P / 2, 214, 'Devgaon yard    GSTIN 00DEMO0000X0Z2', 25, a='ms'); a.line(x, 244, P - x, 244, t=3); a.text(P / 2, 320, 'FREIGHT RATE CONTRACT', 36, a='ms'); a.text(x, 400, 'Contract No.', 27); a.text(x + 190, 400, F_['contract_no']['text'], 27, fig=F_['contract_no']); a.text(P - x, 400, f"Date  {p['date']}", 27, a='rs'); y = a.para(x, 470, 'Zarnika Precast Works gives the carriage of its goods to Chalantika Roadlines at the rates below, from 01-10-2026 to 31-03-2027.', 1350, 27, 1.5)
    y = a.table(x, y + 20, [('Sr.', 90, 'm'), ('From', 380, 'l'), ('To', 480, 'l'), ('Rate per MT (Rs)', 404, 'r')], [[str(i + 1), 'Devgaon yard', cell(r, 'to'), cell(r, 'rate')] for i, r in enumerate(p['rows'])], 27, 74, 64, ids=[r['id'] for r in p['rows']]) + 80
    for i, t in enumerate(('Freight is paid on the actual weight written on the lorry receipt, in metric tonnes (MT).', 'Rates include loading, unloading, tolls and all taxes.', 'Each lorry receipt is billed once. The receipt signed by the receiver is sent with the bill.')): a.text(x, y, f'{i + 1}.', 27); y = a.para(x + 50, y, t, 1290, 27, 1.5) + 12
    y = 1990; a.sign(180, y, 300, 86, 61); a.sign(1060, y, 310, 86, 62, (60, 44, 40)); a.text(150, y + 60, 'For Chalantika Roadlines', 25); a.text(1040, y + 60, 'For Zarnika Precast Works', 25); a.stamp(720, y - 180, 240, 'ZARNIKA PRECAST WORKS', ['DEVGAON'], 24); return [end(a, lens.scan(a.flat(51), 51, -.6, fold=[.5]))]
def freight_bill(p):
    a = Doc('p', 'P', ink_=(40, 36, 60)); F_ = p['fields']; x = 100; X = P - 100; a.text(P / 2, 160, 'CHALANTIKA ROADLINES', 44, 'P', 'ms'); a.text(P / 2, 204, 'Transport contractors, Devgaon    GSTIN 00DEMO0000X0Z3', 22, a='ms'); a.line(x, 232, X, 232, t=3); a.text(x, 300, 'Freight bill No.', 24, 'P'); a.text(x + 200, 300, F_['bill_no']['text'], 24, fig=F_['bill_no']); a.text(1180, 300, 'Date', 24, 'P'); a.text(1260, 300, F_['date']['text'], 24, fig=F_['date']); a.text(x, 344, 'To: Zarnika Precast Works, Devgaon yard', 24); a.text(x, 386, 'Contract No. ZPW/TR/2026/07', 24)
    y = a.table(x, 430, [('Sr.', 56, 'm'), ('L.R. No.', 120, 'm'), ('Date', 160, 'm'), ('Lorry No.', 230, 'm'), ('To', 232, 'l'), ('Weight\n(MT)', 170, 'r'), ('Rate per\nMT (Rs)', 206, 'r'), ('Freight\n(Rs)', 280, 'r')], [[str(i + 1)] + [cell(r, k) for k in ('lr_no', 'date', 'vehicle_no', 'to', 'weight', 'rate', 'amount')] for i, r in enumerate(p['rows'])], 23, 66, 84, ids=[r['id'] for r in p['rows']]); a.text(1180, y + 52, 'Total', 27, 'P', 'rs'); a.text(X - 11, y + 52, F_['total']['text'], 27, 'P', 'rs', fig=F_['total']); a.line(1060, y + 70, X, y + 70); a.para(x, y + 150, 'Lorry receipts attached. Please pay within 15 days.', 1300, 23); a.sign(1080, 1900, 320, 90, 61); a.text(1060, 1964, 'For Chalantika Roadlines', 23); a.box_stamp(130, 1700, 310, 110, ['RECEIVED', '17 DEC 2026'], 7)
    return [end(a, lens.photo(a.flat(52), 52, tilt=.022, turn=-1.3, dark=.26, width=1900))]
def run(PP, out, meta, only=()):
    """draws and saves every printed paper"""
    S = lambda *a, **k: (lambda I: lens.scan(I, *a, **k)); H = lambda *a, **k: (lambda I: lens.photo(I, *a, **k)); G_ = '00DEMO0000X0Z'
    jobs = [('agreement', 'construction/agreement.pdf', lambda p: agreement(p)),
        ('inv-pipe-1', 'construction/pipe_invoice_0417.pdf', lambda p: invoice(p, [S(61, .8, dots=1), S(62, -.4, dots=1)], 3, G_ + '4', 'Pipe works, Plot 7, Demo Industrial Area', accent=(120, 60, 20)[::-1])),
        ('inv-pipe-2', 'construction/pipe_invoice_0452.jpg', lambda p: invoice(p, [H(63, tilt=.045, turn=3.2, dark=.34, spot=.18, width=2100, noise=4.)], 4, G_ + '4', 'Pipe works, Plot 7, Demo Industrial Area', accent=(120, 60, 20)[::-1], extra=lambda a: a.box_stamp(640, 1880, 270, 100, ['MATERIAL RECEIVED', '07 NOV 2026'], 8))),
        ('inv-cement', 'construction/cement_invoice.jpg', lambda p: invoice(p, [H(64, tilt=.02, turn=-1.7, dark=.4, width=1900, noise=5.)], 5, G_ + '5', 'Cement and building material, Station Road, Devgaon', f='p', b='P', accent=(30, 110, 60))),
        ('inv-steel', 'construction/steel_invoice.pdf', lambda p: invoice(p, [S(65, -1.1, grey=True, dirt=1.6, edge=1., fold=[.5])], 6, G_ + '6', 'Steel yard, Demo Market, Devgaon', f='t', b='A')),
        ('test-cube', 'construction/cube_test_report.pdf', tests), ('test-pipe', 'construction/pipe_test_certificate.pdf', tests), ('test-steel', 'construction/steel_test_report.pdf', tests), ('ra-2', 'construction/ra_bill_2.pdf', bill), ('ra-3', 'construction/ra_bill_3.pdf', bill), ('rate-contract', 'freight/rate_contract.pdf', rate_contract), ('freight-bill', 'freight/transporter_bill.jpg', freight_bill)]
    import time; day = time.gmtime(1798070400)
    for id, f, fn in jobs:
        p = PP[id]
        if only and id not in only: continue
        R = fn(p); path = out / f; path.parent.mkdir(parents=True, exist_ok=True); assert len(R) == len(p['page_ids'])
        if f.endswith('.pdf'): I = [Image.fromarray(q[0][..., ::-1]) for q in R]; I[0].save(path, save_all=True, append_images=I[1:], resolution=200, quality=86, creationDate=day, modDate=day, title=p['title'], producer='', creator='')
        else: cv2.imwrite(str(path), R[0][0], [cv2.IMWRITE_JPEG_QUALITY, 88])
        for i, (pic, _, m) in enumerate(R): meta[p['page_ids'][i]] = dict(file=f, pdf_page=i + 1 if f.endswith('.pdf') else None, **m)
        want = {v['id'] for v in list(p['fields'].values()) + [v for r in p['rows'] for v in r['figures'].values()]}; got = {k for q in R for k in q[2]['figures']}; print(id, len(got), 'figures', 'NOT ON THE PAPER:' if want - got else '', sorted(want - got)[:6], flush=True)
