"""A row is struck out by a pen line through its writing. A printed line of the table, or a row of close print, is not."""
import cv2
import numpy as np

from milaan.reader.ink import crossed


def page(words=True, line=None):
    d = np.zeros((60, 1200), np.uint8)
    if words:
        for x in range(40, 1160, 110):
            cv2.putText(d, "24.60", (x, 38), cv2.FONT_HERSHEY_SIMPLEX, .8, 255, 2)
    if line is not None:
        cv2.line(d, (20, line), (1180, line), 255, 2)
    return d.astype(np.float32) / 255


def through(d, y):
    x = np.arange(20, 1180); return crossed(d, np.full(len(x), y), x)


def test_a_pen_line_through_the_figures_strikes_the_row_out():
    assert through(page(line=30), 30)


def test_a_printed_line_under_the_figures_does_not():
    assert not through(page(line=50), 50)


def test_figures_alone_are_no_line():
    assert not through(page(), 30)
