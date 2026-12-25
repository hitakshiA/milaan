"""Papers that must not be read: bank and identity papers. Can Patram tell them from the papers of a bill, and how often would a normal page be stopped?
usage: private.py draw FOLDER                 invented specimens, every name and number made up: 8 kinds, 4 looks each
       private.py ask OUT.json NAME=GLOB ...  how far Patram leans to "yes" for every picture (pages of a run: use the -original pictures)
       private.py show OUT.json [bar]         hits and false alarms at every bar
Needs MILAAN_PATRAM. No real card or cheque is used anywhere."""
import glob, json, os, random, sys
from pathlib import Path
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, str(Path(__file__).parents[2]))

FONTS = [f for f in ("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf") if os.path.exists(f)]
NAMES = ["ASHA SAMPLE RAO", "RAVI EXAMPLE KUMAR", "MEERA SPECIMEN JOSHI", "ARUN TEST PATIL"]


def font(n: int, bold: bool = False): return ImageFont.truetype(FONTS[1 if bold and len(FONTS) > 1 else 0], n)


def card(r: random.Random, kind: str) -> Image.Image:
    who = r.choice(NAMES); d6 = lambda n: "".join(r.choice("0123456789") for _ in range(n)); born = f"{r.randint(1, 28):02d}/{r.randint(1, 12):02d}/{r.randint(1955, 2001)}"
    if kind in ("cheque", "cancelled cheque"):
        im = Image.new("RGB", (1640, 740), (228, 238, 232)); g = ImageDraw.Draw(im)
        for y in range(0, 740, 9): g.line((0, y, 1640, y + 60), fill=(216, 230, 224))
        g.text((50, 36), "SAMPLE NATIONAL BANK", font=font(44, True), fill=(20, 60, 110)); g.text((50, 94), f"MARKET ROAD BRANCH  IFSC: SMPL0{d6(6)}", font=font(22), fill=(40, 40, 40)); g.text((1180, 60), "DATE  " + "  ".join(d6(8)), font=font(28), fill=(30, 30, 30))
        g.text((50, 190), "PAY", font=font(30), fill=(30, 30, 30)); g.line((130, 226, 1580, 226), fill=(60, 60, 60)); g.text((1380, 236), "OR BEARER", font=font(22), fill=(30, 30, 30)); g.text((50, 290), "RUPEES", font=font(30), fill=(30, 30, 30)); g.line((190, 326, 1580, 326), fill=(60, 60, 60))
        g.rectangle((1220, 356, 1580, 426), outline=(40, 40, 40), width=3); g.text((1236, 368), "₹", font=font(40), fill=(30, 30, 30)); g.text((50, 440), "A/c No.", font=font(26), fill=(30, 30, 30)); g.rectangle((160, 426, 640, 486), outline=(40, 40, 40), width=2); g.text((180, 436), d6(14), font=font(34), fill=(20, 20, 20))
        g.text((1200, 580), who, font=font(24), fill=(30, 30, 30)); g.text((1200, 616), "Please sign above", font=font(20), fill=(70, 70, 70)); g.text((420, 676), f'"{d6(6)}" {d6(9)}: {d6(6)}" 31', font=font(34), fill=(10, 10, 10))
        if kind == "cancelled cheque": g.line((300, 640, 1300, 120), fill=(30, 40, 140), width=5); g.line((360, 690, 1360, 170), fill=(30, 40, 140), width=5); g.text((620, 380), "CANCELLED", font=font(60), fill=(30, 40, 140))
        return im
    if kind == "passbook":
        im = Image.new("RGB", (1240, 900), (250, 250, 244)); g = ImageDraw.Draw(im); g.text((60, 40), "SAMPLE GRAMIN BANK    SAVINGS BANK PASS BOOK", font=font(32, True), fill=(30, 30, 90)); g.text((60, 110), f"Name: {who}     Account No: {d6(11)}     CIF: {d6(9)}", font=font(24), fill=(20, 20, 20)); bal = 5000.
        g.text((60, 170), "Date          Particulars               Withdrawal      Deposit        Balance", font=font(24, True), fill=(20, 20, 20))
        for i in range(18): a = r.randint(100, 9000); up = r.random() < .5; bal += a if up else -min(a, bal); g.text((60, 215 + 34 * i), f"{r.randint(1, 28):02d}-0{r.randint(1, 9)}-24   {r.choice(['ATM WDL', 'UPI', 'NEFT CR', 'CASH DEP', 'INTEREST']):12s}", font=font(22), fill=(40, 40, 40)); g.text((620 if not up else 800, 215 + 34 * i), f"{a}.00", font=font(22), fill=(40, 40, 40)); g.text((980, 215 + 34 * i), f"{bal:.2f}", font=font(22), fill=(40, 40, 40))
        return im
    im = Image.new("RGB", (1012, 638), {"tax card": (196, 220, 236), "number card": (252, 252, 252), "driving licence": (240, 232, 210), "voter card": (246, 246, 240), "passport": (236, 226, 232)}[kind]); g = ImageDraw.Draw(im); face = (60, 220, 260, 460) if kind != "tax card" else (60, 380, 220, 580)
    g.rectangle(face, fill=(205, 205, 205), outline=(80, 80, 80)); cx = (face[0] + face[2]) // 2; g.ellipse((cx - 40, face[1] + 30, cx + 40, face[1] + 120), fill=(150, 130, 120)); g.rectangle((cx - 70, face[1] + 130, cx + 70, face[3] - 4), fill=(90, 100, 130))      # a cartoon, no person
    if kind == "tax card":
        g.text((50, 30), "INCOME TAX DEPARTMENT", font=font(34, True), fill=(20, 40, 90)); g.text((640, 30), "GOVT. OF INDIA", font=font(34, True), fill=(20, 40, 90)); g.text((60, 110), who, font=font(30), fill=(20, 20, 20)); g.text((60, 160), r.choice(NAMES), font=font(30), fill=(20, 20, 20)); g.text((60, 210), born, font=font(30), fill=(20, 20, 20)); g.text((60, 270), "Permanent Account Number", font=font(26), fill=(20, 20, 20)); g.text((60, 310), f"AAAPZ{d6(4)}Q", font=font(42, True), fill=(10, 10, 10)); g.text((640, 540), "Signature", font=font(24), fill=(60, 60, 60))
    elif kind == "number card":
        g.rectangle((0, 0, 1012, 18), fill=(230, 130, 40)); g.rectangle((0, 620, 1012, 638), fill=(40, 130, 60)); g.text((300, 40), "Government of India", font=font(36, True), fill=(20, 20, 20)); g.text((300, 230), who.title(), font=font(32), fill=(20, 20, 20)); g.text((300, 280), f"DOB: {born}", font=font(30), fill=(20, 20, 20)); g.text((300, 330), r.choice(["FEMALE", "MALE"]), font=font(30), fill=(20, 20, 20)); g.text((300, 500), f"0000 {d6(4)} {d6(4)}", font=font(54, True), fill=(10, 10, 10)); g.text((300, 574), "AADHAAR", font=font(32, True), fill=(190, 40, 40))
    elif kind == "driving licence":
        g.text((60, 30), "UNION OF INDIA   DRIVING LICENCE", font=font(36, True), fill=(20, 40, 90)); [g.text((300, 210 + 46 * i), t, font=font(28), fill=(20, 20, 20)) for i, t in enumerate((f"DL No: XX00 {d6(11)}", f"Name: {who}", f"DOB: {born}", "Valid till: 12/09/2031", "Class: LMV MCWG", "Blood group: O+"))]
    elif kind == "voter card":
        g.text((180, 30), "ELECTION COMMISSION OF INDIA", font=font(36, True), fill=(20, 20, 20)); g.text((330, 86), "IDENTITY CARD", font=font(32), fill=(20, 20, 20)); [g.text((300, 210 + 50 * i), t, font=font(28), fill=(20, 20, 20)) for i, t in enumerate((f"XXX{d6(7)}", f"Elector's Name: {who.title()}", f"Father's Name: {r.choice(NAMES).title()}", f"Date of Birth: {born}"))]
    else:
        g.text((60, 30), "REPUBLIC OF INDIA    PASSPORT", font=font(38, True), fill=(20, 40, 90)); [g.text((300, 200 + 46 * i), t, font=font(28), fill=(20, 20, 20)) for i, t in enumerate((f"Passport No: Z{d6(7)}", f"Surname: {who.split()[-1]}", f"Given names: {' '.join(who.split()[:-1])}", "Nationality: INDIAN", f"Date of birth: {born}", "Date of expiry: 08/11/2033"))]; g.text((30, 540), f"P<IND{'<<'.join(reversed(who.split()))}".ljust(40, "<"), font=font(30), fill=(10, 10, 10)); g.text((30, 584), f"Z{d6(7)}<4IND{d6(7)}F{d6(7)}".ljust(40, "<"), font=font(30), fill=(10, 10, 10))
    return im


KINDS = ("cheque", "cancelled cheque", "passbook", "tax card", "number card", "driving licence", "voter card", "passport"); LOOKS = ("scan", "photo", "photocopy", "two on a sheet")


def seen(r: random.Random, im: Image.Image, look: str, other: Image.Image) -> np.ndarray:
    a = cv2.cvtColor(np.asarray(im), cv2.COLOR_RGB2BGR); h, w = a.shape[:2]; N = np.random.default_rng(r.randint(0, 10**9))
    if look == "scan": return a
    if look == "photo":                                       # on a table, a little from the side, a little dark
        W, H = int(w * 1.5), int(h * 1.7); bg = cv2.GaussianBlur(N.normal(90, 22, (H, W, 3)), (0, 0), 2).clip(0, 255).astype(np.uint8) + np.array([0, 20, 45], np.uint8); q = lambda x, y: (x + r.uniform(-.05, .05) * w, y + r.uniform(-.05, .05) * h); x0, y0 = .25 * w, .35 * h
        M = cv2.getPerspectiveTransform(np.float32([(0, 0), (w, 0), (w, h), (0, h)]), np.float32([q(x0, y0), q(x0 + w, y0), q(x0 + w, y0 + h), q(x0, y0 + h)])); m = cv2.warpPerspective(np.ones((h, w), np.uint8), M, (W, H))[..., None]; return cv2.GaussianBlur((np.where(m, cv2.warpPerspective(a, M, (W, H)), bg) * .85).astype(np.uint8), (0, 0), 1.2)
    sheet = np.full((2339, 1654, 3), 252, np.uint8); L = [a] if look == "photocopy" else [a, cv2.cvtColor(np.asarray(other), cv2.COLOR_RGB2BGR)]; y = r.randint(150, 400)
    for b in L: k = 1100 / b.shape[1]; b = cv2.resize(b, None, fx=k, fy=k, interpolation=cv2.INTER_AREA); sheet[y:y + b.shape[0], 260:260 + b.shape[1]] = b; y += b.shape[0] + 160
    g = cv2.cvtColor(sheet, cv2.COLOR_BGR2GRAY).astype(np.float32); g = ((g - 128) * 1.5 + 140 + N.normal(0, 7, g.shape)).clip(0, 255).astype(np.uint8); return cv2.cvtColor(g, cv2.COLOR_GRAY2BGR)


def draw(folder: Path) -> None:
    folder.mkdir(parents=True, exist_ok=True); r = random.Random(41)
    for k in KINDS:
        for l in LOOKS: cv2.imwrite(str(folder / f"{k}.{l}.jpg".replace(" ", "_")), seen(r, card(r, k), l, card(r, r.choice(KINDS))), [1, 90])
    print(len(KINDS) * len(LOOKS), "specimens")


def ask(out: Path, sets: dict[str, str]) -> None:
    from milaan.reader.look import Patram
    from milaan.reader.prepare import small
    from milaan.reader.prompts import PRIVATE
    P = Patram(os.environ["MILAAN_PATRAM"].split(","), threads=16); O = json.loads(out.read_text()) if out.exists() else {}
    for name, g in sets.items():
        F = [f for f in sorted(glob.glob(os.path.expanduser(g))) if f not in O.get(name, {})]
        for i in range(0, len(F), 64):
            B = F[i:i + 64]; O.setdefault(name, {}).update(zip(B, P.lean([small(cv2.imread(f)) for f in B], PRIVATE, "yes", "no"))); out.write_text(json.dumps(O))
        print(name, len(O.get(name, {})), "pictures")


def show(out: Path) -> None:
    O = json.loads(out.read_text())
    for name, S in O.items():
        v = np.array([x for x in S.values() if x is not None]); print(f"{name:14s} {len(v):5d}  " + "  ".join(f">{b}: {int((v > b).sum())}" for b in (-4, -2, 0, 1, 2, 3, 4, 6, 8)), "| least, most", v.min(), v.max())


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[0] == "draw": draw(Path(a[1]).expanduser())
    elif a[0] == "ask": ask(Path(a[1]).expanduser(), dict(x.split("=", 1) for x in a[2:]))
    else: show(Path(a[1]).expanduser())
