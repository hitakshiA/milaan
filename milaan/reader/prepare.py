"""One uploaded file -> pages: upright, flat, cut to the paper, with the original kept as it came."""
from __future__ import annotations
import hashlib, io, os, re
from concurrent.futures import ThreadPoolExecutor
import cv2
import numpy as np
from PIL import Image, ImageOps
from ..types import Page
from .flat import contrast, flatten, lean, levelled, region
from .ink import paper
from .leaves import WHOLE, leaves
from .look import Patram
from .prompts import PRIVATE, UPSIDE_DOWN

DPI = 200
ASIDE = -1.5                                                  # bank and identity papers lean to yes: 32 of 32 invented ones lie above -0.8, 1,088 bills, books, receipts and forms below -2.1
LONG = 3000                                                   # longest side kept; more adds time, not detail


def _scan(p, w: float, h: float, words: list[list]) -> tuple[list[float], float] | None:
    """A photo or scan inside a PDF: where it lies on the page (points) and how many of its dots go into one point. None for a page made by a computer.
    One line of text does not make a page digital: phone scanners print their name under every photo. Text nobody can see is the guess of another program that read the scan before us, and is worth nothing as proof."""
    import pypdfium2.raw as raw
    P, unseen, seen = [], 0, 0
    for o in p.get_objects(max_depth=4):
        if o.type == raw.FPDF_PAGEOBJ_TEXT:
            hidden = raw.FPDFTextObj_GetTextRenderMode(o) == raw.FPDF_TEXTRENDERMODE_INVISIBLE; unseen += hidden; seen += not hidden
        elif o.type == raw.FPDF_PAGEOBJ_IMAGE:
            l, b, r, t = o.get_bounds(); l, b, r, t = max(0, l), max(0, b), min(w, r), min(h, t); n = max(o.get_px_size())
            if r > l and t > b: P.append((l, b, r, t, n / max(r - l, t - b)))
    big = [q for q in P if (q[2] - q[0]) * (q[3] - q[1]) > .02 * w * h]; cover = sum((q[2] - q[0]) * (q[3] - q[1]) for q in big) / (w * h)
    if not big or cover < .2 or seen >= unseen and sum(len(x[4].split()) for x in words) >= 12:
        return None
    return [min(q[0] for q in big), min(q[1] for q in big), max(q[2] for q in big), max(q[3] for q in big)], max(q[4] for q in big)


def _pdf(data: bytes) -> list[tuple[np.ndarray, list[list]]]:
    """Pages as pictures, and any computer text they carry: [x0, y0, x1, y1, word] in fractions. A scan comes out at its own size, cut to the photo, without that text."""
    import pypdfium2 as pdfium
    from ..locks import PDF
    out = []
    with PDF:
        d = pdfium.PdfDocument(data)
        for p in d:
            w, h = p.get_size(); T = p.get_textpage(); words = []
            for i in range(T.count_rects()):
                l, b, r, t = T.get_rect(i); s = T.get_text_bounded(l, b, r, t).strip()
                if s:
                    words.append([l / w, 1 - t / h, r / w, 1 - b / h, s])
            scan = _scan(p, w, h, words) if p.get_rotation() == 0 else None
            if scan:
                (l, b, r, t), k = scan; words = []; im = p.render(scale=min(max(k, DPI / 72), LONG / max(r - l, t - b)), crop=(l, b, w - r, h - t))
            else:
                im = p.render(scale=min(DPI / 72, LONG / max(w, h)))
            out.append((cv2.cvtColor(np.asarray(im.to_pil().convert("RGB")), cv2.COLOR_RGB2BGR), words))
        d.close()
    return out


def _picture(data: bytes) -> np.ndarray:
    im = ImageOps.exif_transpose(Image.open(io.BytesIO(data))).convert("RGB"); k = LONG / max(im.size)
    if k < 1:
        im = im.resize((round(im.width * k), round(im.height * k)), Image.LANCZOS)
    return cv2.cvtColor(np.asarray(im), cv2.COLOR_RGB2BGR)


def turned(im: np.ndarray, d: int) -> np.ndarray:
    return im if d == 0 else cv2.rotate(im, {90: cv2.ROTATE_90_CLOCKWISE, 180: cv2.ROTATE_180, 270: cv2.ROTATE_90_COUNTERCLOCKWISE}[d])


def small(im: np.ndarray) -> np.ndarray:
    k = min(1., 756 / max(im.shape[:2])); return cv2.resize(im, None, fx=k, fy=k, interpolation=cv2.INTER_AREA)


def upright(im: np.ndarray, patram: Patram) -> tuple[int, float]:
    """Degrees to turn clockwise, and how clear that is. Patram sees the page small, turned all four ways, and says each time whether it is upside down. The turn it doubts least is right.
    443 of 443 pages turned at random (323 real ones, 120 damaged). Reading lines of it both ways up, as we did before, was right on 277 of 301 and took ten times the work. A picture without writing stays as it is."""
    s = small(im); D = (0, 90, 180, 270); V = patram.lean([turned(s, d) for d in D], UPSIDE_DOWN, "no", "yes")
    if None in V:
        return 0, 0.
    o = sorted(range(4), key=lambda i: -V[i]); clear = V[o[0]] - V[o[1]]; return (D[o[0]] if clear > .3 else 0), clear


def private(im: np.ndarray, patram: Patram) -> bool:
    """A cheque, a passbook or an identity card that got into the pile. It is set aside before anything on it is read."""
    v = patram.lean([small(im)], PRIVATE, "yes", "no")[0]; return v is not None and v > ASIDE


def tidy(im: np.ndarray, H: list[float], V: list[float]) -> np.ndarray:
    """Cut to the paper and paint what is left around it in the paper's own colour, so nothing beside the paper is ever taken for ink or lines."""
    R = region(im)
    if R is None:
        return im
    q, k = R; on = lambda L, a: [v for v in L if 0 <= int(v * k) < len(a) and a[int(v * k)].mean() > .5]; H, V = on(H, q), on(V, q.T)      # wood grain is full of straight lines too
    keep = [(V[0], H[0], V[-1], H[-1])] if len(H) > 1 and len(V) > 1 else []; m = q.astype(np.uint8)
    for x0, y0, x1, y1 in keep:
        g = .012 * max(im.shape[:2]); cv2.rectangle(m, (int((x0 - g) * k), int((y0 - g) * k)), (int((x1 + g) * k), int((y1 + g) * k)), 1, -1)
    x0, y0, x1, y1 = paper(im, keep); s = cv2.resize(im, (m.shape[1], m.shape[0]), interpolation=cv2.INTER_AREA).astype(np.float32); w = cv2.erode(m, np.ones((5, 5), np.uint8)).astype(np.float32); z = (0, 0); near = cv2.GaussianBlur(s * w[..., None], z, 12) / (cv2.GaussianBlur(w, z, 12)[..., None] + 1e-4); far = (s * w[..., None]).sum((0, 1)) / max(1., w.sum()); c = np.clip(cv2.GaussianBlur(w, z, 12)[..., None] * 8, 0, 1); fill = near * c + far * (1 - c)
    big = lambda a: cv2.resize(a, (im.shape[1], im.shape[0]), interpolation=cv2.INTER_LINEAR); a = np.clip(big(cv2.erode(m, np.ones((3, 3), np.uint8)).astype(np.float32)) * 2 - .5, 0, 1)[..., None]
    return np.clip(im * a + big(fill) * (1 - a), 0, 255).astype(np.uint8)[y0:y1, x0:x1]


def quality(im: np.ndarray) -> tuple[str, str | None]:
    """Is this picture worth reading? Looks at how sharp the edges of the ink are and how dark the ink is against the paper."""
    k = min(1., 1800 / max(im.shape[:2])); g = cv2.resize(im, None, fx=k, fy=k, interpolation=cv2.INTER_AREA); d = contrast(g); ink = d > .18
    if ink.mean() < .0015:
        return "retake", "Almost nothing is written on this page, or it is too faint to see"
    e = np.hypot(cv2.Sobel(d, cv2.CV_32F, 1, 0) / 8, cv2.Sobel(d, cv2.CV_32F, 0, 1) / 8); edge = float(np.percentile(e[cv2.dilate(ink.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0], 90)); dark = float(np.percentile(d[ink], 85))
    if edge / max(dark, .05) < .16:
        return "retake", "The picture is blurred"
    if max(im.shape[:2]) < 900:
        return "retake", "The picture is too small"
    return "ok", None


def prepare(project_id: str, file_name: str, data: bytes, out_dir: str, patram: Patram | None = None, known: list[dict] | None = None) -> list[Page]:
    """`known`: what was found out about the pages of this file before ({number, turn, of, part}), for a machine that can't ask Patram."""
    os.makedirs(out_dir, exist_ok=True); name = hashlib.sha256(file_name.encode() + b"|" + data).hexdigest()[:10]; pid = re.sub(r"[^A-Za-z0-9_-]", "-", project_id); pdf = data[:5] == b"%PDF-"; P = _pdf(data) if pdf else [(_picture(data), [])]; stem = os.path.join(out_dir, f"{pid}-{name}"); slant: dict[int, float] = {}

    def one(a: tuple[int, tuple[np.ndarray, list]]) -> list[tuple]:
        """A photo -> its pages, flat and cut to the paper: (photo, turn, part of its width, picture, is it to be set aside)."""
        n, (im, words) = a; K = [k for k in known or [] if k.get("of", k["number"]) == n + 1]; tilt = slant[n + 1] = 0. if words else lean(im)[0]; im = levelled(im, tilt) if tilt else im; d = K[0]["turn"] if K else upright(im, patram)[0] if patram is not None and not words else 0; t = turned(im, d)
        if patram is not None and private(t, patram):
            return [(n + 1, d, WHOLE, t, True)]
        f = flatten(t)
        if words:
            return [(n + 1, d, WHOLE, f.im, False)]
        L = [tuple(k.get("part", WHOLE)) for k in K] or (leaves(f.im, patram) if patram is not None else [WHOLE]); out = []
        for l in L:
            g = f
            if l != WHOLE:                                    # each page has its own bend
                g = flatten(f.im[:, int(l[0] * f.im.shape[1]):int(l[1] * f.im.shape[1])])
            out.append((n + 1, d, l, tidy(g.im, g.H, g.V), False))
        return out

    def put(a: tuple[int, tuple]) -> Page:
        n, (of, d, l, out, aside) = a; im, words = P[of - 1]; q, why = ("private", "It looks like a bank or identity paper, so it was not read.") if aside else quality(out); new, old = f"{stem}-{n}.jpg", f"{stem}-{n}-original.jpg"; cv2.imwrite(new, out, [cv2.IMWRITE_JPEG_QUALITY, 94])
        if pdf or data[:3] != b"\xff\xd8\xff":
            cv2.imwrite(old, im, [cv2.IMWRITE_JPEG_QUALITY, 94])
        else:
            open(old, "wb").write(data)
        return Page(id=f"{pid}-{name}-{n}", paper_id=None, file_name=file_name, number=n, image_url=new, original_url=old, width=out.shape[1], height=out.shape[0], quality=q, quality_reason=why,
                    marks=([{"kind": "levelled", "by": round(slant[of], 1)}] if slant[of] else []) + ([{"kind": "turned", "by": d}] if d else []) + ([{"kind": "part", "of": of, "x": [round(v, 4) for v in l]}] if l != WHOLE or of != n else []) + ([{"kind": "pdf_text", "words": words}] if words and not aside else []))
    with ThreadPoolExecutor(min(6, len(P))) as ex:
        return list(ex.map(put, enumerate((x for L in ex.map(one, enumerate(P)) for x in L), 1)))
