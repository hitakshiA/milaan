"""Cutting to the paper must never throw the writing away."""
import cv2, numpy as np
from milaan.reader.flat import contrast, flatten, region
from milaan.reader.prepare import tidy


def book_on_a_sheet(sheet: int = 254) -> np.ndarray:
    """A grey-green page of a book, scanned on the upper half of a white sheet."""
    im = np.full((1169, 826, 3), sheet, np.uint8); im[95:600] = (190, 200, 195)
    for y in range(260, 590, 24): cv2.line(im, (60, y), (815, y), (60, 60, 60), 1)
    for x in (60, 97, 318, 392, 455, 517, 578, 656, 815): cv2.line(im, (x, 260), (x, 590), (60, 60, 60), 1)
    for i, y in enumerate(range(278, 590, 24)): cv2.putText(im, f"{17 * i + 3}.50  stone  {241 * i + 88}", (110, y), cv2.FONT_HERSHEY_SIMPLEX, .6, (120, 40, 20), 2)
    return im


def ink(im: np.ndarray) -> int: return int((contrast(im) > .3).sum())


def test_an_empty_sheet_under_the_page_is_not_the_paper():
    im = book_on_a_sheet(); f = flatten(im); out = tidy(f.im, f.H, f.V); assert ink(out) > .8 * ink(im)


def test_a_table_top_around_the_page_is_still_cut_off():
    page = np.full((1000, 700, 3), 245, np.uint8)
    for y in range(60, 960, 30): cv2.putText(page, "Earth work 12.50 x 3.10", (40, y), cv2.FONT_HERSHEY_SIMPLEX, .8, (30, 30, 30), 2)
    wood = np.random.default_rng(3).normal(70, 14, (1400, 1100, 3)).clip(0, 255).astype(np.uint8); wood[200:1200, 200:900] = page
    assert region(wood) is not None; f = flatten(wood); out = tidy(f.im, f.H, f.V); assert out.shape[0] < 1150 and out.shape[1] < 850 and ink(out) > .8 * ink(page)
