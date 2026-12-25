"""Tables of measurements that are not on the printed form: the arithmetic says what the columns are."""
import pytest
from milaan.build.view import View
from milaan.reader.measured import measured, size
from milaan.reader.printed import serial, _tables
from milaan.reader.roles import role_of
from milaan.types import Page


def table(rows, heads=()):
    row = lambda r, k: "<tr>" + "".join(f"<{k}>{c}</{k}>" for c in r) + "</tr>"
    return "<table>" + "".join(row(h, "th") for h in heads) + "".join(row(r, "td") for r in rows) + "</table>"


ROAD = [["", "2nd Main", "1", "15.00", "10.20", "8.40", "9.30", "0.04", "5.58", ""], ["", "", "1", "18.00", "8.40", "8.00", "8.20", "0.04", "5.90", ""], ["", "", "1", "15.00", "9.00", "9.40", "9.20", "0.04", "5.52", ""], ["", "", "1", "9.50", "9.00", "9.40", "9.20", "0.04", "3.50", ""]]


def one(rows, heads=()):
    return _tables(table(rows, heads))[0]


def test_a_sheet_without_headings_is_named_by_its_products():
    l = one(ROAD); assert measured(l); assert l.roles == [None, "description", "number", "length", "breadth_1", "breadth_2", "breadth", "depth", "quantity", None]


def test_headings_of_an_office_table():
    l = one(ROAD, [["Sl No", "Chainage", "No", "L (m)", "B1 (m)", "B2 (m)", "Avg B (m)", "D (m)", "Qty", "Remarks"]]); assert measured(l); assert l.roles[:9] == ["item_no", "description", "number", "length", "breadth_1", "breadth_2", "breadth", "depth", "quantity"]


def test_an_empty_width_column_does_not_take_the_name():
    l = one([["", "Drain", "4.00", "30.00", "", "", "", "0.20", "24.00"], ["", "", "4.00", "16.00", "", "", "", "0.20", "12.80"], ["", "", "2.00", "10.00", "", "", "", "0.20", "4.00"]], [["Sl. No", "Description of Work", "No.", "L (m)", "B1 (m)", "B2 (m)", "Avg. B (m)", "D (m)", "Quantity"]])
    assert measured(l); assert (l.roles[2], l.roles[3], l.roles[7], l.roles[8]) == ("number", "length", "depth", "quantity")


@pytest.mark.parametrize("heads,rows", [
    ([["Sl", "Item", "Qty", "Rate", "Amount"]], [["1", "Earth work", "10.00", "207.60", "2076.00"], ["2", "Concrete", "2.00", "5747.32", "11494.64"], ["3", "Kerb", "4.00", "432.48", "1729.92"]]),
    ([], [["1", "Earth work", "10.00", "207.60", "2076.00"], ["2", "Concrete", "2.00", "5747.32", "11494.64"], ["3", "Kerb", "4.00", "432.48", "1729.92"]]),
    ([["Date", "Description", "Number", "Length", "Breadth", "Depth", "Contents", "Reference"]], [["", "", "", "", "", "", "", ""], ["", "Name of work", "", "", "", "", "", ""]]),
])
def test_priced_lists_and_empty_forms_are_left_alone(heads, rows):
    l = one(rows, heads); was = list(l.roles); assert not measured(l); assert l.roles == was


@pytest.mark.parametrize("t,v", [("= 1.02 Cum", 1.02), ("= 1", 1.), ("111.00 M", 111.), ("45.36", 45.36), ("Total 706.00 M", None), ("(4.5+4.80)/2", None), ("", None)])
def test_figures_with_a_sign_and_a_unit(t, v):
    assert size(t) == v


def test_a_page_whose_lines_were_not_found_still_shows_its_table():
    v = View(Page(id="p", paper_id=None, number=1, image_url="", original_url="", width=100, height=100), [{"kind": "page", "text": table(ROAD), "finish": "stop"}])
    assert [t.roles[8] for t in v.sheets] == ["quantity"] and len(v.sheets[0].boxes) == 4


def test_row_numbers_under_a_quantity_heading():
    rows = [["In figures", "x"], ["1", "a"], ["2", "b"], ["3", "c"], ["4", "d"]]; assert serial(rows, ["qty_agreement", "description"]) == ["item_no", "description"]


SLAB = [["4", "Supplying and placing steel bars", "", "", "", "", "", "", ""], ["", "", "", "", "Tonne", "", "", "", ""], ["", "Detail Qty recorded, page 4", "", "", "", "12.29", "106446.21", "1308223.92", ""], ["5", "Precast slab, 100 mm thick", "", "", "", "", "", "", ""],
        ["", "For drains", "1", "15.70", "0.90", "", "14.13", "", ""], ["", "", "1", "30.00", "0.90", "", "27.00", "", ""], ["", "", "1", "18.30", "0.90", "", "16.47", "", ""], ["", "Cross road 1", "1", "7.40", "0.90", "", "6.66", "", ""]]


def test_an_empty_depth_and_the_numbers_of_the_items_do_not_move_the_sizes():
    """Third blind test, 007-23-000010: 1 | 15.70 | 0.90 was filed as length, breadth and depth, because the item number in front was taken for the count."""
    l = one(SLAB); assert measured(l); assert l.roles[2:7] == ["number", "length", "breadth", None, "quantity"] and l.roles[0] != "number"


def test_an_empty_breadth_leaves_the_last_size_a_depth():
    l = one([["", "Long wall", "2", "15.60", "", "1.20", "37.44"], ["", "Short wall", "2", "5.14", "", "1.20", "12.34"], ["", "Long wall, top", "2", "15.60", "", "0.15", "4.68"]], [["External wall", "", "T.F", "", "", "", ""]])
    assert measured(l); assert l.roles[2:] == ["number", "length", None, "depth", "quantity"]


def test_a_column_of_equal_signs_is_no_empty_size():
    l = one([["", "Wall", "2", "15.60", "0.23", "=", "7.18"], ["", "Wall", "2", "5.14", "0.23", "=", "2.36"], ["", "Wall", "3", "4.60", "0.23", "=", "3.17"]]); assert measured(l); assert l.roles[2:5] == ["number", "length", "depth"]


@pytest.mark.parametrize("h,role", [("T.F", None), ("L.S", None), ("D.I pipe", None), ("L", "length"), ("L (m)", "length"), ("B mtr", "breadth"), ("B1 (m)", None), ("D", "depth"), ("H in m", "depth"), ("Length", "length")])
def test_single_letters_over_a_column(h, role):
    assert role_of(h) == role
