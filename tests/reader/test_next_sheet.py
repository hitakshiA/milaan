"""The second sheet of a bill: no headings, a tall row written out in two, "Total" under the rates, and a tax with an item number of its own."""
from milaan.build.papers import assemble
from milaan.build.rows import TAX
from milaan.engine import PageReads
from milaan.types import Page, PaperKind as K

HEADS = ["SL No", "Description of Work", "Unit", "Previous Measurements Qty", "Previous Measurements Cost", "Present Measurements Qty", "Rate", "Amount", "Total up to date Qty", "Total up to date Cost"]
ONE = [["1", "Earthwork excavation for foundation in ordinary soil", "Cum", "", "", "10.50", "300.00", "3,150.00", "10.50", "3150.00"], ["2", "Plain cement concrete in foundation and plinth", "Cum", "", "", "4.00", "6000.50", "24,002.00", "4.00", "24002.00"]]
WORDS = "Supply and fixing of a retro reflective sign board of size 900mm x 300mm on two posts, with foundation and all materials"
TWO = [["", WORDS, "", "", "", "", "", "", ""], ["3", "Nos", "", "", "12.00", "1450.25", "17,403.00", "12.00", "17403.00"], ["", "", "", "", "", "Total", "44555.00", "", "44555.00"], ["4", "Add 12% GST", "", "", "", "", "5346.60", "", "5346.60"], ["", "", "", "", "", "Gross Total", "49901.60", "", "49901.60"]]


def html(rows, heads=()): return "<table>" + ("<tr>" + "".join(f"<th>{h}</th>" for h in heads) + "</tr>" if heads else "") + "".join("<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>" for r in rows) + "</table>"


def bill(*sheets):
    box = lambda i: {"page_id": f"j-b-{i}", "x0": 0., "y0": 0., "x1": 1., "y1": 1.}
    P = [Page(id=f"j-b-{i}", paper_id=None, file_name="bill.pdf", number=i, image_url="", original_url="", width=1000, height=1500) for i in range(1, len(sheets) + 1)]
    R = [PageReads(page_id=p.id, release="", reads=[{"by": "lines", "kind": "layout", "size": [1000, 1500], "grids": [], "marks": []}, {"by": "patram", "kind": "page", "box": box(i), "text": t, "candidates": [], "sure": .9, "finish": "stop"}]) for i, (p, t) in enumerate(zip(P, sheets), 1)]
    return next(p for p in assemble("j", "construction", P, R, []) if p.kind == K.RUNNING_BILL)


def test_the_row_on_the_second_sheet_keeps_its_number_words_and_figures():
    b = bill(html(ONE, HEADS), html(TWO)); L = [r for r in b.rows if r.kind == "bill_line"]; assert [r.item_no for r in L] == ["1", "2", "3"] and L[2].description == WORDS
    assert {k: L[2].figures[k].text.replace(",", "") for k in ("qty_this_bill", "rate", "amount")} == {"qty_this_bill": "12.00", "rate": "1450.25", "amount": "17403.00"} and L[2].figures["qty_this_bill"].unit == "Nos"


def test_the_totals_and_the_tax_are_no_work():
    b = bill(html(ONE, HEADS), html(TWO)); assert [(r.kind, r.description) for r in b.rows if r.kind != "bill_line"] == [("total", ""), ("added", "Add 12% GST"), ("total", "")] and b.fields["total"].text == "44555.00" and b.fields["grand_total"].text == "49901.60"


def test_words_without_a_number_stay_where_they_are_when_the_next_row_has_its_own():
    b = bill(html(ONE, HEADS), html([["", "extra depth as ordered by the engineer in charge at site", "", "", "", "", "", "", ""], ["3", "Refilling the trench with the excavated soil", "", "", "12.00", "1450.25", "17,403.00", "12.00", "17403.00"], *TWO[2:]])); assert next(r for r in b.rows if r.item_no == "3").description == "Refilling the trench with the excavated soil"


def test_what_counts_as_a_tax():
    assert all(TAX.search(t) for t in ("Add 12% GST", "GST @ 18 %", "CGST 9%", "Add: VAT 5.5 %", "Labour cess 1%")) and not any(TAX.search(t) for t in ("Supplying GST paid cement bags", "Concrete with 12% fly ash", "GST", "Providing and laying concrete including GST at 18% and all lead and lift complete as ordered"))
