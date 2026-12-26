"""Patram sometimes writes the cells of a heading one row too tall. A browser cuts them off where the head of the table ends, and so do we."""
from milaan.reader.led import spread

HEAD = '<tr><th rowspan="{n}">Sl. No.</th><th rowspan="{n}">Description</th><th colspan="2">Rates</th></tr><tr><th>In figures</th><th>In words</th></tr>'
BODY = "<tr><td>1</td><td>Earth work</td><td>332.50</td><td>Three hundred</td></tr><tr><td>2</td><td>Concrete</td><td>610.25</td><td>Six hundred</td></tr>"


def test_a_heading_that_is_too_tall_does_not_push_the_first_row_aside():
    want = [["1", "Earth work", "332.50", "Three hundred"], ["2", "Concrete", "610.25", "Six hundred"]]
    for n in (2, 3, 4):
        R = spread(HEAD.format(n=n) + BODY); assert [r for h, r in R if not h] == want and R[1][1] == ["Sl. No.", "Description", "In figures", "In words"]


def test_a_second_line_of_headings_written_as_plain_cells_still_gets_its_place():
    R = spread('<tr><th rowspan="2">Date</th><th rowspan="2">Work</th><th colspan="2">Size</th></tr><tr><td>Length</td><td>Breadth</td></tr><tr><td></td><td>Road</td><td>2.00</td><td>3.00</td></tr>')
    assert R[1][1] == ["Date", "Work", "Length", "Breadth"] and R[2][1] == ["", "Road", "2.00", "3.00"]


def test_a_cell_of_the_body_still_reaches_down():
    assert spread('<tr><th>Item</th><th>Road</th></tr><tr><td rowspan="2">1</td><td>A</td></tr><tr><td>B</td></tr>')[2][1] == ["", "B"]
