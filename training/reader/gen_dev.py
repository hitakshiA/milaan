"""Marathi and Hindi site papers with exact truth: ruled book strips and single boxes, books without row lines, and whole bilingual papers (letters, forms, receipts, bills).
Digits are real handwriting (UCI Devanagari Handwritten Character Dataset, CC BY 4.0) or NIST's on papers that keep English digits; words are open handwriting and print fonts (OFL); sentences are Common Voice's (CC0).
What is written is what is taught: १२.५० stays १२.५०, never 12.50.
usage: gen_dev.py outdir n_ruled n_free n_pages seed split(train|val) [workers]"""
import glob, io, json, os, re, sys, time, zipfile
import cv2, numpy as np
from PIL import Image, ImageDraw, ImageFont
import gen as G, gen_free as F
V = '/opt/dlami/nvme/deva/'; FONTS = V + 'fonts/'; UP = str.maketrans('0123456789', '०१२३४५६७८९'); NIST_FD = G.FD
HANDS = ['Kalam-Regular', 'Kalam-Light', 'PlaypenSansDeva', 'Kalam-Regular', 'Tillana-Regular', 'Gotu-Regular']      # Dekko is left out: it does not join letters
HELD = 'Amita-Regular'
# Hind is left out: it draws १२ as 12
PRINTS = ['Mukta-Regular', 'Mukta-Medium', 'YatraOne-Regular', 'NotoSansDevanagari', 'NotoSerifDevanagari', 'TiroDevanagariMarathi-Regular', 'TiroDevanagariHindi-Regular']
MR = dict(words='खोदकाम|पी.सी.सी.|फुटिंग एफ1|फुटिंग एफ3|कॉलम सी2|कॉलम सी1 ते सी4|बीम बी3|प्लिंथ बीम|स्लॅब एस1|वजा दार डी1|वजा|खिडकी डब्ल्यू2|वीट बांधकाम|आतील गिलावा|डीआय पाईप टाकणे|150 मिमी व्यास|200 मिमी व्यास|चेंबर|मॅनहोल|डावी बाजू|उजवी बाजू|लांब भिंत|आखूड भिंत|तळमजला|पहिला मजला|खोली 1|खोली 2|शौचालय|जिना|रस्त्याची बाजू|साखळी 0 ते 30|मातीकाम|सेंट्रिंग|लोखंड 12 मिमी|लोखंड 8 मिमी|मुरूम भराव|कठीण खडक|मऊ खडक|पंप हाऊस|व्हॉल्व्ह|संरक्षक भिंत|गेट|गटार|मोरी|कर्ब|पेव्हर ब्लॉक|मंदिराजवळ|शाळेसमोर|स्टेशन रोड LHS|स्टेशन रोड RHS|RCC पाईप|M20 काँक्रीट|वळण|प्रभाग 12',
    ser='अ.क्र.|क्र.|अनु.क्र.|बाब क्र.', what='कामाचा तपशील|तपशील|बाबीचा तपशील|कामाचे वर्णन', nos='नग|संख्या|नग.', L='लांबी|लांबी (मी)|लां.', B='रुंदी|खोली|उंची|रुं.', Q='परिमाण|एकूण परिमाण|मात्रा|एकूण', unit='एकक|शेरा|परिमाण एकक', date='दिनांक|तारीख', bill='बिल क्र.|देयक क्र.', rate='दर|दर रु.', amt='रक्कम|रक्कम रु.', total='एकूण|आजपर्यंत', carry='मागील पानावरून पुढे|पुढील पानावर नेले|एकूण परिमाण|मागील एकूण|पुढे नेले|मागून आणले|एकंदर एकूण|मागील पान क्र. वरून',
    a='पुरविणे व बसविणे|खोदकाम करणे|पुरविणे व टाकणे|काढून टाकणे|भराव करणे|बांधकाम करणे|वाहतूक करणे|दुरुस्ती करणे', b='सिमेंट काँक्रीट|आर.सी.सी. गटार|डी.आय. पाईप लाईन|मुरूम व खडी|विटांचे बांधकाम|साधी माती|लोखंडी सळई|पेव्हर ब्लॉक', c='सर्व साहित्यासह|मजुरीसह संपूर्ण|अभियंत्याच्या निर्देशानुसार|50 मी पर्यंत वाहतुकीसह|तपशिलाप्रमाणे पूर्ण|पाणी मारणे इत्यादी|15 सेमी जाडीचे थर|उपसा व विल्हेवाट', limit='परिमाण मर्यादित', rs='रु.')
HI = dict(words='खुदाई|पी.सी.सी.|नींव एफ1|कॉलम सी2|कॉलम सी1 से सी4|बीम बी3|प्लिंथ बीम|स्लैब एस1|घटाएं दरवाजा डी1|घटाएं|खिड़की डब्ल्यू2|ईंट चिनाई|अंदर का प्लास्टर|डीआई पाइप बिछाना|150 मिमी व्यास|200 मिमी व्यास|चैंबर|मैनहोल|बाईं ओर|दाईं ओर|लंबी दीवार|छोटी दीवार|भूतल|प्रथम तल|कमरा 1|कमरा 2|शौचालय|सीढ़ी|सड़क किनारे|चेनेज 0 से 30|मिट्टी का काम|शटरिंग|सरिया 12 मिमी|सरिया 8 मिमी|मुरम भराई|कठोर चट्टान|पंप हाउस|वाल्व|चारदीवारी|गेट|नाली|पुलिया|कर्ब|पेवर ब्लॉक|मंदिर के पास|स्कूल के सामने|स्टेशन रोड LHS|मुख्य मार्ग RHS|RCC पाइप|M20 कंक्रीट|वार्ड 12',
    ser='क्र.|क्र.सं.|क्रम सं.|मद सं.', what='कार्य का विवरण|विवरण|मद का विवरण', nos='संख्या|नग|सं.', L='लंबाई|लंबाई (मी)|लं.', B='चौड़ाई|गहराई|ऊंचाई|चौ.', Q='मात्रा|कुल मात्रा|परिमाण|योग', unit='इकाई|टिप्पणी', date='दिनांक|तारीख', bill='बिल सं.|बिल क्रमांक', rate='दर|दर रु.', amt='राशि|राशि रु.', total='कुल|अब तक', carry='पिछले पृष्ठ से लाया गया|आगे ले जाया गया|कुल मात्रा|कुल योग|योग|पिछला योग',
    a='प्रदाय एवं स्थापित करना|खुदाई करना|प्रदाय एवं बिछाना|तोड़कर हटाना|भराई करना|निर्माण करना|परिवहन करना|मरम्मत करना', b='सीमेंट कंक्रीट|आर.सी.सी. नाली|डी.आई. पाइप लाइन|मुरम एवं गिट्टी|ईंट चिनाई|साधारण मिट्टी|लोहे की सरिया|पेवर ब्लॉक', c='समस्त सामग्री सहित|मजदूरी सहित पूर्ण|अभियंता के निर्देशानुसार|50 मी तक ढुलाई सहित|विनिर्देश के अनुसार|तराई इत्यादि सहित|15 सेमी मोटी परत|निकासी एवं निपटान', limit='मात्रा सीमित', rs='रु.')
UNIT = ['घ.मी.', 'चौ.मी.', 'मी.', 'नग', 'किलो', 'टन', 'र.मी.', 'Cum', 'Sqm', 'Rmt', 'घनमीटर']
KEEP_EN = {k: getattr(G, k) for k in ('HEAD', 'CARRY', 'WORDS', 'UNITS', 'HAND', 'PRINT')} | {k: getattr(F, k) for k in ('T1', 'T2', 'T3', 'PL')}
dev = {'on': False, 'bank': None, 'split': 'train', 'say': {}}


class Digits:
    """Real handwritten Devanagari digits. The set does not name its writers; neighbours in the file order are alike, so one clerk's digits come from one stretch of it."""
    def __init__(s, split):
        f = f'{V}digits_{split}.npz'
        if not os.path.exists(f):
            z = zipfile.ZipFile(V + 'd.zip'); d = {}
            for k in range(10):
                n = sorted((i for i in z.namelist() if f'/{"Test" if split == "val" else "Train"}/digit_{k}/' in i and i.endswith('.png')), key=lambda x: int(re.sub(r'\D', '', x.split('/')[-1]) or 0)); d[str(k)] = np.stack([cv2.imdecode(np.frombuffer(z.read(i), np.uint8), 0) for i in n])
            np.savez_compressed(f + f'.{os.getpid()}.npz', **d); os.replace(f + f'.{os.getpid()}.npz', f)
        z = np.load(f); s.d = [z[str(k)] for k in range(10)]
    def crop(s, k, i):
        a = s.d[k][i % len(s.d[k])].astype(np.float32) / 255; a = cv2.GaussianBlur(cv2.resize(a, None, fx=4, fy=4, interpolation=cv2.INTER_CUBIC), (0, 0), 1.6); g = np.clip((a - .32) * 4 + .5, 0, 1); y = np.nonzero((g > .5).any(1))[0]; x = np.nonzero((g > .5).any(0))[0]; return g[y[0]:y[-1] + 1, x[0]:x[-1] + 1] if len(y) and len(x) else g


class Pen(G.Pen):
    def __init__(s, r, h):
        super().__init__(r, h); name = HELD if dev['split'] == 'val' and r.random() < .4 else str(r.choice(HANDS)); s.fn = ImageFont.truetype(FONTS + name + '.ttf', s.fz); s.wordfont = True; s.name = name
        if dev['on']:
            s.st = s.s2 = None; s.tail = False; s.font = r.random() < .15; p = r.random(); s.at = [int(p * 1700 + r.integers(0, 40)) + np.arange(6) for _ in range(10)]; s.slant *= .5; s.med = np.median([dev['bank'].crop(d, int(s.at[d][0])).shape[0] for d in (0, 1, 4, 5, 8)])
    def glyph(s, ch):
        if not dev['on'] or not ch.isdigit(): return super().glyph(ch)
        r = s.r; k = int(ch); i = int(r.choice(s.at[k])); g = s.C.setdefault(('d', k, i), dev['bank'].crop(k, i)); q = s.h / s.med * r.normal(1, .06); hh, ww = int(np.clip(g.shape[0] * q, .6 * s.h, 1.45 * s.h)), max(4, int(g.shape[1] * q * s.asp * r.normal(1, .06))); g = np.pad(cv2.resize(g, (ww, hh), interpolation=cv2.INTER_AREA), 6); H, W = g.shape; sl = s.slant + r.normal(0, .04); ex = int(abs(sl) * H) + 2; return s.soft(cv2.warpAffine(g, np.float32([[1, -sl, ex / 2 + sl * H / 2], [0, 1, 0]]), (W + ex, H)))
    def text_font(s, t): return super().text_font(t.translate(UP) if dev['on'] else t)


def local(r):
    """Set the vocabulary of one paper: Marathi or Hindi, some English words left in, Devanagari digits on most."""
    D = MR if r.random() < .6 else HI; W = {k: v.split('|') for k, v in D.items()}; en = r.random() < .35; dev['on'] = r.random() < .72; mix = lambda a, b: a + (b if en else [])
    G.Pen = Pen; G.WORDS = mix(W['words'], KEEP_EN['WORDS'][:25]); G.CARRY = mix(W['carry'], KEEP_EN['CARRY'][:5]); G.UNITS = UNIT; G.HAND = HANDS; G.PRINT = PRINTS; G.FD = FONTS; H = {'ser': W['ser'], 'pipe': W['what'], 'words': W['what'], 'nos': W['nos'], 'dec': W['L'], 'decb': W['B'], 'qty': W['Q'], 'unit': W['unit'], '': ['', W['unit'][-1]], 'date': W['date'], 'id': W['bill'], 'dec3': ['वजन', 'R.L.'], 'int': W['rate'], 'money': W['amt'], 'total': W['total']}; G.HEAD = {k: mix(v, KEEP_EN['HEAD'][k][:1]) for k, v in H.items()}
    F.T1, F.T2, F.T3 = mix(W['a'], KEEP_EN['T1'][:4]), mix(W['b'], KEEP_EN['T2'][:4]), mix(W['c'], KEEP_EN['T3'][:4]); F.PL = W['words'] + ['LHS', 'RHS', '']; dev['say'] = {'Total': str(r.choice(W['total'][:1] + (['Total'] if en else []))), 'limit': W['limit'][0], 'rs': 'Rs' if r.random() < .5 else W['rs'][0], 'unit': str(r.choice(UNIT)) if r.random() < .7 else ''}; return W


_content = F.content
def content(r, n):
    s = dev['say']; o = _content(r, n)
    for c in o:
        for k, t in list(c.items()):
            if isinstance(k, int) and isinstance(t, str) and t:
                t = re.sub(r'^Total$', s['Total'], t); t = re.sub(r'^(Qty limited to|Qty Ltd to)', s['limit'], t); t = re.sub(r'(?<=\d) ?(cum|Cum|Sqm|sqm|Rmt|Mtr|Nos|kg|MT)$', (' ' + s['unit']) if s['unit'] else r' \1', t); c[k] = t if s['rs'] == 'Rs' or not t.startswith('Rs') else s['rs'] + t[2:]
    return o


SENT = {}
def sentences(l):
    if l not in SENT: L = [x.strip() for x in open(f'{V}text/{l}.txt', encoding='utf8')]; L = [x for x in L if 12 < len(x) < 150 and not re.search(r'[\u200c\u200d<>|]', x) and (l != 'hi' or x.endswith('।'))]; k = [i for i in range(len(L)) if (i % 20 == 0) == (dev['split'] == 'val')]; SENT[l] = [L[i] for i in k]
    return SENT[l]
FIELD = {'mr': [('दिनांक', 'Date', 'date'), ('बिल क्र.', 'Bill No.', 'id'), ('ठेकेदाराचे नाव', 'Contractor', 'firm'), ('कामाचे नाव', 'Name of work', 'work'), ('वाहन क्रमांक', 'Vehicle No.', 'veh'), ('पासून', 'From', 'place'), ('पर्यंत', 'To', 'place'), ('वजन (टन)', 'Weight (MT)', 'dec3'), ('नग', 'Nos', 'int'), ('माल', 'Goods', 'goods'), ('करारनामा क्र.', 'Agreement No.', 'ref'), ('प्रभाग क्र.', 'Ward No.', 'ward'), ('एकूण रक्कम रु.', 'Total Rs.', 'money'), ('मोजमाप पुस्तक क्र.', 'M.B. No.', 'id'), ('पान क्र.', 'Page No.', 'ward'), ('चालकाचे नाव', 'Driver', 'name'), ('मोजणी दिनांक', 'Date of measurement', 'date')],
    'hi': [('दिनांक', 'Date', 'date'), ('बिल सं.', 'Bill No.', 'id'), ('ठेकेदार का नाम', 'Contractor', 'firm'), ('कार्य का नाम', 'Name of work', 'work'), ('वाहन संख्या', 'Vehicle No.', 'veh'), ('कहां से', 'From', 'place'), ('कहां तक', 'To', 'place'), ('वजन (टन)', 'Weight (MT)', 'dec3'), ('नग', 'Nos', 'int'), ('माल का विवरण', 'Goods', 'goods'), ('अनुबंध सं.', 'Agreement No.', 'ref'), ('वार्ड सं.', 'Ward No.', 'ward'), ('कुल राशि रु.', 'Total Rs.', 'money'), ('माप पुस्तिका सं.', 'M.B. No.', 'id'), ('पृष्ठ सं.', 'Page No.', 'ward'), ('चालक का नाम', 'Driver', 'name'), ('माप की तिथि', 'Date of measurement', 'date')]}
PLACES = 'देवगाव|नवगाव फाटा|कमलपेठ|सोनवाडी|रामनगर|शिवाजी चौक|पिंपळवाडी|नदीकाठ|आनंदनगर|टेकडीवाडी|बेलापुर रोड|गांधी चौक|मालगाव डेपो|सुंदरपुर|हरिपुर'.split('|'); FIRMS = 'श्री साई कन्स्ट्रक्शन|शिवम एंटरप्रायझेस|जय मल्हार ट्रान्सपोर्ट|ओम रोडलाईन्स|सह्याद्री बिल्डर्स|गणेश ट्रेडिंग कंपनी|नवदीप इन्फ्रा|माँ नर्मदा कंस्ट्रक्शन|भारत रोडवेज|प्रगति इंजीनियर्स'.split('|'); GOODS = 'सिमेंट|सीमेंट|खडी|वाळू|मुरूम|गिट्टी|रेती|कर्ब स्टोन|आर.सी.सी. पाईप|डी.आय. पाईप|पेव्हर ब्लॉक|लोखंड|सरिया|ईंट|विटा'.split('|'); NAMES = 'सुरेश पाटील|रमेश जाधव|अनिल शिंदे|महेश कुमार|विजय यादव|दिनेश मोरे|संतोष पवार|राजेश वर्मा|गणेश कदम'.split('|'); BODY = {'mr': 'ग्रामपंचायत {p}|नगर परिषद {p}|सार्वजनिक बांधकाम उपविभाग {p}|{f}|पाणीपुरवठा विभाग {p}', 'hi': 'नगर पालिका परिषद {p}|ग्राम पंचायत {p}|लोक निर्माण विभाग {p}|{f}|जल प्रदाय विभाग {p}'}; TITLE = {'mr': 'पावती|देयक|मोजमाप पत्रक|साहित्य पुरवठा पावती|कार्यारंभ आदेश|लॉरी पावती|दरपत्रक|सूचना', 'hi': 'रसीद|बिल|माप पत्रक|सामग्री प्रदाय रसीद|कार्यादेश|बिल्टी|दर सूची|सूचना'}


def whole(seed):
    """One bilingual paper: heading, fields filled in by hand or typed, sentences, a table, signatures. -> picture, text as Patram writes a page: a line per written line, a blank line between parts, tables as rows and columns"""
    r = np.random.default_rng(seed); W = local(r); l = 'mr' if W['ser'][0] == 'अ.क्र.' else 'hi'; pick = lambda a: str(r.choice(a)); SS = 2; w = int(r.uniform(820, 1500)) * SS; z = r.uniform(.017, .027) * w / (1 if w < 2200 else 1.15); m = r.uniform(.04, .09) * w; hand = r.random() < .6; num = lambda k: G.num(r, k); dg = lambda t: t.translate(UP) if dev['on'] else t; en = r.choice([0, 1, 2], p=[.35, .45, .2])
    fnt = pick(PRINTS); f = lambda k=1., n=None: ImageFont.truetype(FONTS + (n or fnt) + '.ttf', max(12, int(z * k))); P = np.zeros((int(w * 2.1), w), np.float32); INK = np.zeros_like(P); RUL = np.zeros_like(P); out = []; y = m; pen = Pen(r, z * r.uniform(.72, .98)); H = P.shape[0]
    def text(t, x, y, ft, L=P):
        b = ft.getbbox(t, anchor='ls'); im = Image.new('L', (max(1, b[2] - b[0] + 4), max(1, b[3] - b[1] + 4)), 0); ImageDraw.Draw(im).text((2 - b[0], 2 - b[1]), t, font=ft, fill=255, anchor='ls'); G.paste(L, np.asarray(im, np.float32) / 255, x + b[0] - 2, y + b[1] - 2); return x + ft.getlength(t)
    def val(k):
        return {'firm': lambda: pick(FIRMS), 'work': lambda: f"{pick(PLACES)} येथे {pick(W['b'])} {pick(W['a'])}" if l == 'mr' else f"{pick(PLACES)} में {pick(W['b'])} {pick(W['a'])}", 'veh': lambda: f"{pick(['MH', 'MP', 'GJ', 'DG', 'RJ'])} {r.integers(1, 50):02d} {pick(list('ABKHT'))} {r.integers(1000, 9999)}", 'place': lambda: pick(PLACES), 'goods': lambda: pick(GOODS), 'name': lambda: pick(NAMES), 'ref': lambda: f"{r.integers(1, 400)}/{r.integers(2024, 2027)}-{r.integers(25, 28)}", 'ward': lambda: str(r.integers(1, 60))}.get(k, lambda: num(k))()
    def width(t, by):
        if not by: return f().getlength(dg(t))
        tmp = np.zeros((int(pen.h * 3), int(pen.h * (len(t) * 1.7 + 4))), np.float32); s = r.bit_generator.state; e = write(t, pen.h, pen.h * 2, True, tmp); r.bit_generator.state = s; return e - pen.h
    def write(t, x, y, by, L=None):
        if not by: return text(dg(t), x, y, f(), P if L is None else L)
        for tok in t.split(' '):
            if re.search('[A-Za-z]', tok) and not re.search(r'\d', tok) or not re.search(r'\d', tok) or re.search(r'[A-Za-z\u0900-\u0963]', tok): a, up = pen.text_font(tok); G.paste(INK if L is None else L, a, x, y + up - 8); x += a.shape[1] - 16
            else: x, _ = pen.draw(INK if L is None else L, tok, x, y)
            x += pen.h * r.uniform(.3, .5)
        return x
    if r.random() < .85:      # heading
        t = pick(BODY[l].split('|')).format(p=pick(PLACES), f=pick(FIRMS)); q = f(r.uniform(1.3, 1.9)); k = q.getlength(t); y += 1.8 * z; text(t, (w - k) / 2 if r.random() < .8 else m, y, q); out.append([t]); y += .6 * z
        if r.random() < .5: t = pick(TITLE[l].split('|')) + (' / ' + pick(['RECEIPT', 'BILL', 'NOTICE', 'ORDER', 'STATEMENT']) if en and r.random() < .5 else ''); q = f(1.2); y += 1.6 * z; text(t, (w - q.getlength(t)) / 2, y, q); out.append([t]); y += .5 * z
        if r.random() < .5: cv2.line(RUL, (int(m), int(y)), (int(w - m), int(y)), .9, 3); y += .3 * z
    parts = [p for p in ('fields', 'text', 'table', 'text2') if r.random() < {'fields': .75, 'text': .6, 'table': .6, 'text2': .3}[p]] or ['fields', 'text']
    for p in parts:
        y += 1.2 * z
        if p == 'fields':
            Q = [FIELD[l][i] for i in r.permutation(len(FIELD[l]))[:int(r.integers(3, 9))]]; two = r.random() < .45; L = []; i = 0; step = r.uniform(1.7, 2.4) * z
            while i < len(Q):
                y += step; x = m; line = ''
                for c in range(2 if two and i + 1 < len(Q) else 1):
                    a, b, k = Q[i]; lab = {0: a, 1: f'{a} / {b}', 2: b if r.random() < .5 else a}[int(en)] + pick([' :', ':', ' :-', '']); v = val(k); lim = (w / 2 if two else w - m) - 10 if c == 0 else w - m; e = text(lab, x, y, f()) + .5 * z
                    if e + width(v, hand) > lim: v = ''
                    if v: write(v, e, y, hand)
                    if r.random() < .6: cv2.line(RUL, (int(e), int(y + .28 * z)), (int(max(e, lim - .5 * z)), int(y + .28 * z)), .6, 2)
                    line += ('  ' if line else '') + (lab + ' ' + dg(v)).strip(); i += 1; x = w / 2
                    if not two: break
                L.append(line)
            out.append(L)
        elif p in ('text', 'text2'):
            for _ in range(int(r.integers(1, 4))):
                T = ' '.join(pick(sentences(l if r.random() < .8 else 'en')) for _ in range(int(r.integers(1, 5)))); by = hand and r.random() < .3; L = []; cur = ''
                for t in T.split():
                    if width((cur + ' ' + t).strip(), by) > w - 2 * m: L.append(cur); cur = t
                    else: cur = (cur + ' ' + t).strip()
                L.append(cur); G_ = []
                for t in L:
                    y += (1.65 if not by else 1.9) * z
                    if y > H - 6 * z: break
                    write(t, m, y, by); G_.append(dg(t))
                out.append(G_) if G_ else None; y += .7 * z
                if y > H - 6 * z: break
        else:
            C = [('ser', W['ser'], .5), ('goods', W['what'], 2.4)] + [[('int', W['nos'], .8), ('dec', W['L'], 1.), ('dec', W['Q'], 1.1), ('unit', W['unit'], .8), ('date', W['date'], 1.2), ('int', W['rate'], .9), ('money', W['amt'], 1.4), ('id', W['bill'], 1.1)][i] for i in sorted(r.permutation(8)[:int(r.integers(2, 5))])]; tot = sum(c[2] for c in C); X = m + np.cumsum([0] + [c[2] / tot for c in C]) * (w - 2 * m); n = int(r.integers(2, 9)); rh = r.uniform(1.7, 2.5) * z; y0 = y; T = [[pick(c[1]) + (f" / {pick({'ser': ['Sr.'], 'goods': ['Particulars'], 'int': ['Nos'], 'dec': ['Qty'], 'unit': ['Unit'], 'date': ['Date'], 'money': ['Amount'], 'id': ['No.']}[c[0]])}" if en == 1 and r.random() < .5 else '') for c in C]]
            for i in range(n):
                T.append([str(i + 1) if c[0] == 'ser' else (pick(GOODS) if r.random() < .5 else pick(G.WORDS)) if c[0] == 'goods' else pick(UNIT) if c[0] == 'unit' else '' if r.random() < .06 else num(c[0]) for c in C])
            if r.random() < .5: T.append([''] + [W['total'][0]] + [''] * (len(C) - 3) + [num('money')])
            T = T[:max(2, int((H - 6 * z - y) / rh))]
            for i, q in enumerate(T):
                y += rh
                for j, t in enumerate(q):
                    if not t: continue
                    by = hand and i > 0 and C[j][0] != 'ser'; room = X[j + 1] - X[j] - .3 * z; ww = width(t, by)
                    if ww > room:
                        if by: h0 = pen.h; pen.h *= room / ww * .95; ok = pen.h > .45 * z; write(t, X[j] + .15 * z, y - .5 * z, True) if ok else None; pen.h = h0
                        else: ft = f(room / ww * .97); ok = ft.size > .5 * z; text(dg(t), X[j] + .15 * z, y - .5 * z, ft) if ok else None
                        if not ok: q[j] = ''
                    else: write(t, X[j] + .15 * z + (r.uniform(0, .8) * (room - ww) if C[j][0] not in ('goods',) else 0), y - .5 * z, by)
                cv2.line(RUL, (int(X[0]), int(y)), (int(X[-1]), int(y)), .85, 2)
            cv2.line(RUL, (int(X[0]), int(y0)), (int(X[-1]), int(y0)), .85, 2); [cv2.line(RUL, (int(x), int(y0)), (int(x), int(y)), .85, 2) for x in X]; out.append('<table>' + ''.join('<tr>' + ''.join(f'<td>{dg(c)}</td>' for c in q) + '</tr>' for q in T) + '</table>')
    if r.random() < .6 and y < H - 7 * z:
        y += 3.5 * z; a = pick(['ठेकेदाराची सही', 'शाखा अभियंता', 'चालकाची सही', 'सरपंच'] if l == 'mr' else ['ठेकेदार के हस्ताक्षर', 'उप अभियंता', 'चालक के हस्ताक्षर', 'सरपंच']); b = pick(['कनिष्ठ अभियंता', 'स्वीकारणाऱ्याची सही', 'उपविभागीय अधिकारी'] if l == 'mr' else ['कनिष्ठ अभियंता', 'प्राप्तकर्ता के हस्ताक्षर', 'अनुविभागीय अधिकारी']); text(a, m, y, f()); text(b, w - m - f().getlength(b), y, f()); out.append([a + '  ' + b])
    h = int(min(H, y + m)); P, INK, RUL = P[:h], INK[:h], RUL[:h]; tint = np.array([r.uniform(215, 254), r.uniform(225, 254), r.uniform(222, 254)], np.float32); I = np.ones((h, w, 3), np.float32) * tint + (G.noise(r, h, w, int(r.uniform(40, 300)), r.uniform(0, 5)) + G.noise(r, h, w, 3, r.uniform(0, 4)))[..., None]; lc = r.choice([30, 60, 100]); I = I * (1 - .85 * RUL[..., None]) + lc * .85 * RUL[..., None]; pc = np.float32([r.uniform(10, 120), r.uniform(10, 50), r.uniform(10, 60)]); a = np.clip(P, 0, 1)[..., None] * r.uniform(.75, 1); I = I * (1 - a) + pc * a; a = np.clip(INK * np.clip(.9 + G.noise(r, h, w, int(pen.h), .12), .5, 1), 0, 1)[..., None] * r.uniform(.7, 1); I = I * (1 - a) + pen.col * a
    if r.random() < .3:      # a rubber stamp beside or over the writing
        S = np.zeros((h, w), np.float32); c = (int(r.uniform(.3, .85) * w), int(r.uniform(.3, .9) * h)); q = int(3.2 * z); cv2.circle(S, c, q, .8, 5); cv2.circle(S, c, int(q * .72), .7, 3); I = I * (1 - .55 * S[..., None]) + np.float32([170, 40, 90]) * .55 * S[..., None]
    if r.random() < .5: x = np.arange(w, dtype=np.float32) / w; x = 1 - x if r.random() < .5 else x; I = I * (1 - r.uniform(.05, .35) * np.exp(-x / r.uniform(.08, .4)))[None, :, None]
    I = cv2.resize(np.clip(I, 0, 255), (w // SS, h // SS), interpolation=cv2.INTER_AREA); q = r.uniform(.5, 1) if r.random() < .35 else 1; h_, w_ = I.shape[:2]
    if q < 1: I = cv2.resize(cv2.resize(I, None, fx=q, fy=q, interpolation=cv2.INTER_AREA), (w_, h_), interpolation=cv2.INTER_CUBIC)
    if r.random() < .5: I = cv2.GaussianBlur(I, (0, 0), r.uniform(.4, 1.1))
    if r.random() < .3: I = np.repeat(I.mean(2, keepdims=True), 3, 2)
    A = cv2.getRotationMatrix2D((w_ / 2, h_ / 2), r.normal(0, .8), 1); I = cv2.warpAffine(I, A, (w_, h_), borderValue=tuple(float(v) for v in tint)); I = np.clip((I - 128) * r.uniform(.75, 1.1) + 128 + r.uniform(-10, 10) + r.normal(0, r.uniform(0, 5), I.shape[:2])[..., None], 0, 255).astype(np.uint8); I = cv2.imdecode(cv2.imencode('.jpg', I, [1, int(r.uniform(45, 95))])[1], 1)
    return I, '\n\n'.join(p if isinstance(p, str) else '\n'.join(p) for p in out if p)


def job(a):
    out, kind, seeds, split = a; cv2.setNumThreads(1); R = []; err = 0; last = ''; dev['split'] = split
    if G.bank is None:
        G.FD = NIST_FD; G.bank = G.Bank(split); dev['bank'] = Digits(split); F.content = content
        for i, n in enumerate(('Cedarville-Cursive', 'LaBelleAurore', 'ReenieBeanie', 'NothingYouCouldDo', 'Zeyada', 'IndieFlower-Regular', 'ShadowsIntoLight')):      # gen_free asks for these by name; Pen picks the real font
            p = f'{FONTS}{n}.ttf'
            if not os.path.lexists(p):
                try: os.symlink(FONTS + HANDS[i % len(HANDS)] + '.ttf', p)
                except FileExistsError: pass
    dg = lambda t: t.translate(UP) if dev['on'] and t not in ('EMPTY',) else t
    for s in seeds:
        try:
            r = np.random.default_rng(s + 10 ** 9)
            if kind == 'page':
                im, t = whole(s); f = f'{out}/p{s}.jpg'; cv2.imwrite(f, im, [1, 95]); R.append({'img': f, 'q': G.PAGE, 'a': t, 'k': 'keep'}) if len(t) > 30 else None; continue
            local(r)
            if kind == 'free': pic, html = F.free(s); cells = []
            else: pic, html, cells = G.strip(s)
            tag = 'dev' if dev['on'] else 'lat'
            if html: f = f'{out}/{kind[0]}{s}.jpg'; cv2.imwrite(f, pic, [1, 95]); R.append({'img': f, 'q': G.PAGE, 'a': re.sub(r'>([^<]*)<', lambda m: '>' + dg(m[1]) + '<', html), 'k': 'strip', 'd': tag})
            for i, (im, t) in enumerate(cells): f = f'{out}/c{s}_{i}.jpg'; cv2.imwrite(f, im, [1, 95]); R.append({'img': f, 'q': G.CELL, 'a': dg(t), 'k': 'cell', 'd': tag})
        except Exception as e:
            err += 1; last = repr(e)[:200]
    return R, err, last


if __name__ == '__main__':
    from concurrent.futures import ProcessPoolExecutor
    out = sys.argv[1]; N = dict(zip(('ruled', 'free', 'page'), map(int, sys.argv[2:5]))); seed, split = int(sys.argv[5]), sys.argv[6]; wk = int(sys.argv[7]) if len(sys.argv) > 7 else 7; os.makedirs(out, exist_ok=True); t = time.time(); Digits(split); E = k = 0; J = [(out, kind, list(range(seed + i, seed + min(n, i + 20))), split) for kind, n in N.items() for i in range(0, n, 20)]
    with ProcessPoolExecutor(wk) as ex, open(f'{out}/index.jsonl', 'w') as f:
        for R, e, l in ex.map(job, J):
            E += e; k += len(R); [f.write(json.dumps(x, ensure_ascii=False) + '\n') for x in R]; f.flush()
            if l and E < 60: print('failed:', l)
    print(split, N, '->', k, 'examples, failures', E, round(time.time() - t, 1), 's')
