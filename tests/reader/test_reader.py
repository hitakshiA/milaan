"""The reader without a model: what it does with answers it already has. Pictures are drawn here, nothing is loaded."""
import sys
from pathlib import Path

import cv2
import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).parents[2]))
from milaan.reader.led import RATE_LINE
from milaan.reader.look import LATIN, other_script
from milaan.reader.mend import SURE, agree, lift, told, versions
from milaan.reader.page import Reading
from milaan.reader.sheet import headings
from milaan.solve.figures import clean, value

FORM = ["Date", "Full description of work", "Number", "Length", "Breadth", "Depth", "Contents", "Reference to last measurement"]
WANT = ["date", "description", "number", "length", "breadth", "depth", "quantity", "reference"]


def page(rows=14, cols=8, heads=FORM):
    """What Patram writes for a page of a measurement book."""
    tr = lambda c, k="td": "<tr>" + "".join(f"<{k}>{x}</{k}>" for x in c) + "</tr>"; return "MEASUREMENT BOOK\n<table>" + tr(heads) + "".join(tr(["", f"Bed {i}", "1", "30.00", "0.76", "0.15", "3.42", ""][:cols]) for i in range(rows)) + "</table>"


def reads(heads, text=None):
    return [{"kind": "head", "table": 0, "row": 0, "col": c, "text": t} for c, t in enumerate(heads) if t] + ([{"kind": "page", "text": text}] if text else [])


def test_missing_headings_come_from_the_whole_page():
    assert headings(reads(["Date", "", "", "", "Breadth", "Depth", "", ""], page()), 0, 8)[1] == WANT


def test_headings_that_say_something_else_are_left_alone():
    H = ["Item", "", "", "Rate", "Amount", "", "", ""]; assert headings(reads(H, page()), 0, 8)[1] == headings(reads(H), 0, 8)[1]


def test_an_empty_margin_moves_the_headings_by_one():
    assert headings(reads(["", "Date", "", "", "", "Breadth", "Depth", "", ""], page()), 0, 9)[1] == [None, *WANT]


def test_without_a_look_at_the_page_nothing_is_guessed():
    assert headings(reads(["Date", "", "", "", "Breadth", "Depth", "", ""]), 0, 8)[1].count(None) == 5


@pytest.mark.parametrize("text, want", [("060", None), ("0417", None), ("0.60", "0.60"), ("05", "5"), ("0", "0"), ("100", "100"), (".60", "0.60")])
def test_a_figure_that_lost_its_point_is_no_figure(text, want):
    v = value(clean(text)); assert (v is None) if want is None else v == value(want)


@pytest.mark.parametrize("text, rate", [("@ Rs 583.00/sqm", "583.00"), ("Rs. 59413.00 / Tonne", "59413.00"), ("4976.70/cum", "4976.70"), ("5.00 0.60 6.00", None), ("suspended floors", None), ("1 x 3.60", None)])
def test_a_rate_written_across_the_columns(text, rate):
    m = RATE_LINE.search(text); assert (clean(m[0]) if m else None) == rate


def test_a_box_that_answers_in_the_other_script():
    import re
    assert other_script("७.३०") and not other_script("7.30") and re.fullmatch(LATIN, "7.30") and not re.fullmatch(LATIN, "७.३०")


# ---------------------------------------------------------------- repairing pictures

def form(ink=(60, 40, 30), line=(90, 90, 90), size=(1500, 2200)):
    """A ruled page with a figure in every box."""
    w, h = size; im = np.full((h, w, 3), 246, np.uint8); X = [int(w * f) for f in (.05, .14, .42, .51, .61, .71, .80, .90, .96)]; Y = [int(h * (.12 + .05 * i)) for i in range(17)]; t = max(2, w // 600)
    for x in X: cv2.line(im, (x, Y[0]), (x, Y[-1]), line, t)
    for y in Y: cv2.line(im, (X[0], y), (X[-1], y), line, t)
    for y in Y[:-1]:
        for a, s in zip(X[1:], ["Bed", "1", "30.00", "0.76", "0.15", "3.42"]): cv2.putText(im, s, (a + w // 90, y + int(h * .034)), cv2.FONT_HERSHEY_SIMPLEX, w / 1500 * (.9 if s != "30.00" else .8), ink, max(1, w // 500), cv2.LINE_AA)
    return im


def pale(im, share):
    return np.clip(246 - (246 - im.astype(np.float32)) * share, 0, 255).astype(np.uint8)


def test_a_good_page_is_not_touched():
    r = Reading("p", form(), None); r.layout(lambda: page(15)); assert "mended" not in r.reads[0] and r.reads[0]["fit"] > .9


def test_a_pale_page_is_darkened_until_the_boxes_are_found():
    im = pale(form(), .16); r = Reading("p", im, None); r.layout(); before = agree(r.grids, told(page(15))); r = Reading("p", im, None); r.layout(lambda: page(15))
    assert before < .6 and r.reads[0]["fit"] >= SURE and r.reads[0]["mended"]


def test_when_nothing_fits_the_original_stays():
    im = np.full((900, 700, 3), 240, np.uint8); r = Reading("p", im, None); r.layout(lambda: page(15)); assert "mended" not in r.reads[0] and r.im is im


def test_lifting_keeps_the_paper_and_darkens_the_ink():
    a = pale(form(), .2); b = lift(a); assert abs(int(np.median(a)) - int(np.median(b))) < 4 and b.min() < a.min() - 40


def test_every_version_can_be_read_from():
    for name, on, read in versions(form(size=(700, 1000))):
        assert on.dtype == read.dtype == np.uint8 and abs(on.shape[0] / on.shape[1] - read.shape[0] / read.shape[1]) < .01, name


def test_specks_do_not_set_the_height_of_the_writing():
    from milaan.reader.page import usual
    assert usual([4] * 200 + [30] * 25, [5] * 200 + [90] * 25) == 30      # 200 specks, 25 words
    assert usual([28, 30, 31], [80, 90, 100]) == 30 and usual([], []) == 0
