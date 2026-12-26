"""A cheque or an identity card in the pile is set aside before anything on it is read."""
import cv2, numpy as np
from milaan.reader.prepare import ASIDE, prepare
from milaan.reader.prompts import PRIVATE, UPSIDE_DOWN


class Asked:
    def __init__(self, v): self.v, self.said = v, []
    def lean(self, pictures, question, a, b): self.said.append(question); return [self.v] if question == PRIVATE else [2. if i == 0 else -2. for i in range(len(pictures))]
    def __getattr__(self, n): raise AssertionError(f"{n}: nothing else may be asked about this page")


def page() -> bytes:
    im = np.full((1400, 1000, 3), 250, np.uint8)
    for y in range(80, 1340, 40): cv2.putText(im, "Pay to the bearer 12,500.00", (60, y), cv2.FONT_HERSHEY_SIMPLEX, 1., (30, 30, 30), 2)
    return cv2.imencode(".png", im)[1].tobytes()


def test_it_is_set_aside_and_nothing_more_is_asked(tmp_path):
    a = Asked(ASIDE + .5); p, = prepare("p", "a.png", page(), str(tmp_path), a); assert p.quality == "private" and "not read" in p.quality_reason and set(a.said) == {UPSIDE_DOWN, PRIVATE} and not [m for m in p.marks if m["kind"] == "pdf_text"]


def test_a_normal_page_goes_on(tmp_path):
    for v in (ASIDE - .5, None):                              # None: Patram would not take the picture at all
        a = Asked(v); a.many = a.ask = lambda *x: []; p, = prepare("p", "a.png", page(), str(tmp_path), a); assert p.quality == "ok"
