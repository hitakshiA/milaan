"""What kind of page is in a PDF: a photo with a scanner's name under it is not a computer page, and text nobody can see is no proof."""
import ctypes, io
import numpy as np
import pypdfium2 as pdfium
import pypdfium2.raw as raw
from PIL import Image
from milaan.reader.prepare import _pdf

A4 = (595, 842)


def page(photo=None, at=(0, 0, 595, 842), lines=(), unseen=False) -> bytes:
    d = pdfium.PdfDocument.new(); p = d.new_page(*A4)
    if photo:
        im = pdfium.PdfImage.new(d); b = io.BytesIO(); Image.fromarray(np.random.default_rng(1).integers(0, 255, (photo[1], photo[0], 3), np.uint8)).save(b, "JPEG"); b.seek(0); im.load_jpeg(b); l, bt, r, t = at; im.set_matrix(pdfium.PdfMatrix().scale(r - l, t - bt).translate(l, bt)); p.insert_obj(im)
    for i, s in enumerate(lines):
        o = raw.FPDFPageObj_NewTextObj(d, b"Helvetica", ctypes.c_float(11)); u = ctypes.create_string_buffer(s.encode("utf-16-le") + b"\0\0"); raw.FPDFText_SetText(o, ctypes.cast(u, raw.FPDF_WIDESTRING))
        if unseen: raw.FPDFTextObj_SetTextRenderMode(o, raw.FPDF_TEXTRENDERMODE_INVISIBLE)
        raw.FPDFPageObj_Transform(o, 1, 0, 0, 1, 60, 780 - 16 * i); raw.FPDFPage_InsertObject(p, o)
    p.gen_content(); b = io.BytesIO(); d.save(b); return b.getvalue()


def test_a_phone_scan_keeps_its_size_and_loses_the_scanners_name():
    [(im, words)] = _pdf(page((2000, 1200), (40, 300, 555, 609), ["Scanned by CamScanner"])); assert not words and abs(im.shape[1] - 2000) <= 3 and abs(im.shape[0] - 1200) <= 3


def test_text_nobody_can_see_is_not_computer_text():
    [(im, words)] = _pdf(page((1700, 2400), lines=[f"Pipe NP3 900 mm number {n} length 2.50 m" for n in range(20)], unseen=True)); assert not words and im.shape[0] >= 2390


def test_a_page_made_by_a_computer_keeps_its_text():
    [(im, words)] = _pdf(page(lines=[f"Item {n} quantity 12.50 rate 100.00" for n in range(20)])); assert len(words) >= 20 and words[0][4].startswith("Item 0")
    [(im, words)] = _pdf(page((300, 120), (60, 700, 210, 760), [f"Item {n} quantity 12.50 rate 100.00" for n in range(20)])); assert len(words) >= 20          # a logo does not make it a scan
