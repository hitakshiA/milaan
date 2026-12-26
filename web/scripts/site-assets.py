# /// script
# dependencies = ["fonttools", "brotli", "pillow>=11.3"]
# ///
"""Makes the light files of the website: `uv run scripts/site-assets.py`, in web/, after a picture or a question in src/assets/story has changed.

pictures  every picture in src/assets/story once more as AVIF in up to three widths (small/), and 48 pixels of each in tiny.json, which stand in its place until it is there.
letters   the letters the questions on the first page are set in, and no others (src/assets/letters). The whole files are 3.2 MB."""
import base64, io, json, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from fontTools import subset
from PIL import Image

STORY, LETTERS, FONTS = Path("src/assets/story"), Path("src/assets/letters"), Path("node_modules/@fontsource-variable")
WIDTHS, MOST, SCREEN = (800, 1400), 2400, ("app-", "fr-", "page_")


def picture(path: Path):
    pic, name, made = Image.open(path), path.stem, []; clear = "A" in pic.getbands(); pic = pic.convert("RGBA" if clear else "RGB")      # a cut-out keeps its clear ground
    for w in sorted({min(w, pic.width) for w in (*WIDTHS, MOST)}):
        words = name.startswith(SCREEN)      # letters need their colour in full and a little more care than a photograph
        small = pic if w == pic.width else pic.resize((w, round(pic.height * w / pic.width)), Image.LANCZOS)
        small.save(STORY / "small" / f"{name}-{w}.avif", quality=58 if words else 50, subsampling="4:4:4" if words else "4:2:0", speed=5); made.append(w)
    tiny = io.BytesIO(); pic.resize((48, round(pic.height * 48 / pic.width)), Image.LANCZOS).save(tiny, "WEBP", quality=40, method=6)
    return name, {"w": pic.width, "h": pic.height, "at": made, "tiny": "" if clear else "data:image/webp;base64," + base64.b64encode(tiny.getvalue()).decode()}


SCRIPTS = {"devanagari": ("hi mr ne", 0x900), "bangla": ("bn as", 0x980), "gurmukhi": ("pa", 0xA00), "gujarati": ("gu", 0xA80), "odia": ("or", 0xB00), "tamil": ("ta", 0xB80), "telugu": ("te", 0xC00), "kannada": ("kn", 0xC80), "malayalam": ("ml", 0xD00), "arabic": ("ur", 0x600)}


def letters():
    words, css = "".join(p.read_text() for p in sorted(Path("src/views/welcome").glob("*.ts*"))) + json.dumps(json.loads((STORY / "story.json").read_text()), ensure_ascii=False), []
    for font, (langs, start) in SCRIPTS.items():
        text = {ord(c) for c in words if start <= ord(c) < start + (0x100 if font == "arabic" else 0x80)} | {0x20, 0xA0, 0x200C, 0x200D, 0x964}
        file = max((FONTS / ("noto-sans-arabic" if font == "arabic" else f"anek-{font}") / "files").glob("*-wght-normal.woff2"), key=lambda p: ("latin" not in p.name, p.stat().st_size)); out = LETTERS / f"{font}.woff2"
        o = subset.Options(flavor="woff2", layout_features=["*"], notdef_outline=True); f = subset.load_font(str(file), o); take = text & set(f.getBestCmap())
        s = subset.Subsetter(o); s.populate(unicodes=take); s.subset(f); subset.save_font(f, str(out), o)
        css.append(f'@font-face {{ font-family: "Site {font.title()}"; font-weight: 100 {900 if font == "arabic" else 800}; font-display: swap; src: url(./{out.name}) format("woff2"); unicode-range: {",".join(f"U+{c:X}" for c in sorted(take))}; }}')
        css.append(f'.lp.stands :is({", ".join(f"[lang={k}]" for k in langs.split())}) {{ font-family: "Site {font.title()}", "Anek Devanagari Variable", sans-serif; }}')
        print(f"{out.name:18} {out.stat().st_size / 1024:6.1f} KB of {file.stat().st_size / 1024:6.1f}   {len(take)} letters")
    (LETTERS / "letters.css").write_text("/* Made by scripts/site-assets.py. The letters of the first page. Fonts under the SIL Open Font License, see licences.txt. */\n" + "\n".join(css) + "\n")


what = sys.argv[1:] or ["letters", "pictures"]
for name, folder in (("letters", LETTERS), ("pictures", STORY / "small")):
    folder.mkdir(exist_ok=True)
    if name in what: [old.unlink() for old in folder.iterdir()]
if "letters" in what: letters()
if "pictures" not in what: sys.exit()
with ThreadPoolExecutor(8) as pool: made = dict(pool.map(picture, sorted(STORY.glob("*.webp"))))
(STORY / "tiny.json").write_text(json.dumps(made, separators=(",", ":")) + "\n")
for name, m in made.items(): print(f"{name:14} {(STORY / (name + '.webp')).stat().st_size / 1024:5.0f} KB webp {m['w']} -> " + ", ".join(f"{w}: {(STORY / 'small' / f'{name}-{w}.avif').stat().st_size / 1024:.0f}" for w in m["at"]) + f"   tiny {len(m['tiny'])} B")
