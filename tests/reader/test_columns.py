"""Columns found by the ink: writing above writing, told apart by their order, by the width of the figures and by what was read there."""
from dataclasses import replace
from decimal import Decimal
from milaan.reader.columns import columns
from milaan.reader.ink import Piece

W, H, Z, SIGN = 1000, 800, 16., 8.


def row(y, *at):
    return [Piece(x - n * SIGN / 2, y - Z / 2, x + n * SIGN / 2, y + Z / 2, 50) for x, n in at]


ROWS = [{2: "250.49", 3: "993.22", 4: "248792.00", 5: "250.49", 6: "248792.00"}, {2: "24.00", 3: "602.08", 4: "14450.00", 5: "24.00", 6: "14450.00"}, {2: "16.92", 3: "5508.82", 4: "93209.00", 5: "16.92", 6: "93209.00"}, {2: "0.37", 3: "109026.00", 4: "40340.00", 5: "0.37", 6: "40340.00"}]
X = {2: 600, 3: 690, 4: 780, 5: 860, 6: 940}


SEEN = [(Decimal(ROWS[i][3]), .69, (100 * i + 100) / H) for i in range(4)]      # only the rates were read by themselves


def at_left(Y):
    return {i: [(0., y)] for i, y in Y.items()}


def page(rows, skip=()):
    P = []
    for i, r in enumerate(rows):
        P += [Piece(60, 100 * i + 92, 520, 100 * i + 108, 900)] + row(100 * i + 100, *((X[c], len(t)) for c, t in r.items() if c not in skip))
    return P, {i: (100 * i + 100) / H for i in range(len(rows))}


def test_every_column_next_to_one_that_is_known():
    P, Y = page(ROWS); got = columns(ROWS, 7, SEEN, at_left(Y), P, Z, SIGN, (W, H))[0]
    assert set(got) == {2, 3, 4, 5, 6} and all(abs(got[c] - X[c] / W) < .005 for c in got)


def test_a_column_that_is_not_there_is_not_made_up():
    P, Y = page(ROWS, skip=(5, 6)); got = columns(ROWS, 7, SEEN, at_left(Y), P, Z, SIGN, (W, H))[0]
    assert abs(got[2] - .60) < .005 and abs(got[4] - .78) < .005 and 6 not in got


def test_one_figure_three_times_in_a_row():
    """584.82 | 584.82 | 1015.06 ... and only the first of the two was read by itself: that must not pull the second column to it."""
    R = [{1: q, 2: q, 3: r, 4: a} for q, r, a in (("584.82", "1015.06", "593625.05"), ("112.80", "1015.06", "114498.32"), ("210.96", "5471.51", "1154023.53"))]; X4 = {1: 400, 2: 560, 3: 670, 4: 800}
    P = [p for i, r in enumerate(R) for p in row(100 * i + 100, *((X4[c], len(t)) for c, t in r.items()))]; Y = {i: (100 * i + 100) / H for i in range(3)}
    got = columns(R, 5, [(Decimal(r[1]), .40, Y[i]) for i, r in enumerate(R)], at_left(Y), P, Z, SIGN, (W, H))[0]; assert all(abs(got[c] - X4[c] / W) < .005 for c in X4)


def test_the_slope_of_a_sheet_laid_down_crooked():
    """Three quarters of a line over the width of the page: with straight lines the columns on the right would be lost."""
    P, Y = page(ROWS); P = [replace(p, y0=p.y0 - int(.015 * p.x0 / W * H), y1=p.y1 - int(.015 * p.x0 / W * H)) for p in P]
    got, slope = columns(ROWS, 7, [(v, x, y - .015 * x) for v, x, y in SEEN], at_left(Y), P, Z, SIGN, (W, H)); assert abs(slope + .015) < .004 and set(got) == {2, 3, 4, 5, 6}



def test_a_unit_is_no_item_number():
    """The item numbers are lost in the fold of the book: the short words beside the figures are units, not numbers."""
    R = [{0: str(15 + i), 1: u, 2: q, 3: a} for i, (u, q, a) in enumerate((("Sqm", "250.49", "248792.00"), ("Cum", "263.50", "49717.00"), ("Mtr", "24.00", "14450.00"), ("Sqm", "462.63", "108376.00")))]; X3 = {1: 400, 2: 560, 3: 700}
    P = [p for i, r in enumerate(R) for p in [Piece(X3[1] - 16, 100 * i + 92, X3[1] + 16, 100 * i + 108, 60), *row(100 * i + 100, *((X3[c], len(r[c])) for c in (2, 3)))]]
    got = columns(R, 4, [], at_left({i: (100 * i + 100) / H for i in range(4)}), P, Z, SIGN, (W, H))[0]; assert 0 not in got and all(abs(got[c] - X3[c] / W) < .005 for c in X3)


def test_nothing_is_said_without_three_rows():
    P, Y = page(ROWS[:2]); assert columns(ROWS[:2], 7, SEEN, at_left(Y), P, Z, SIGN, (W, H))[0] == {}
