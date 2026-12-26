"""The labelled details of a paper: what is compared, and when one may be accepted."""
import json
from milaan.build.facts import fact, facts
from milaan.reader.facts import details, follows, has, lines_of, words
from milaan.types import Paper, PaperKind, State

FORM = '{"document": "TEST REPORT", "details": [{"label": "Date of Testing", "value": "26/12/2017"}, {"label": "Amount", "value": "Rs. 19,01,288.00"}, {"label": "Remarks", "value": ""}, {"label": "Officer", "value": "unclear"}, {"label": "Half", "val'


LABEL = {"by": "patram", "kind": "line", "box": {"page_id": "p", "x0": .05, "y0": .1, "x1": .3, "y1": .12}, "text": "Date of Testing", "candidates": [], "sure": .9, "finish": "stop"}


def box(y, h=.02, x0=.4, x1=.7): return {"page_id": "p", "x0": x0, "y0": y, "x1": x1, "y1": y + h}
def look(kind, text, y=.1, p=.99, **more): return {"by": "patram", "kind": kind, "box": box(y), "text": text, "candidates": [{"text": text, "p": p}], "sure": p, "finish": "stop", **more}
def lean(y, v): return {"by": "patram", "kind": "written", "box": box(y), "text": "", "candidates": [], "sure": 0., "finish": "stop", "lean": v}


def test_an_answer_cut_off_in_the_middle_keeps_what_was_there():
    assert details(FORM) == ("TEST REPORT", [("Date of Testing", "26/12/2017"), ("Amount", "Rs. 19,01,288.00"), ("Officer", "unclear")])


def test_an_answer_with_a_wrong_escape_is_still_read():
    """Real case: the title of a bill came with an escape that JSON does not know, and the whole bill could not be built."""
    assert details('{"document": "CITY\\sWORKS ZONE\\nDIVISION", "details": [{"label": "Bill\\qNo", "value": "12"}]}') == ("CITYsWORKS ZONE DIVISION", [("BillqNo", "12")])


def test_signs_do_not_count_but_digits_do():
    assert words("Rs.98,712.00") == ["rs", "98712.00"] == words("RS 98712.00") and has("26/12/2017", "Date: 26/12/2017.") == 1 and has("26/12/2017", "26/12/2018") == 0 and has("20,00,000.00", "Rs: 20.00 Lakhs") == 0


def test_a_long_value_runs_over_two_lines():
    L = [look("line", "Additional construction of Govt School,", .1), look("line", "Rajendra Nagar 8th Block Koramangala", .12), look("line", "Sanctioned estimate", .2)]
    assert [r["box"]["y0"] for r in lines_of("Additional construction of Govt School, Rajendra Nagar 8th Block Koramangala", L)] == [.1, .12]


def test_three_ways_of_asking_and_typed():
    R = [look("page", "TEST REPORT Date of Testing 26/12/2017"), LABEL, look("line", "26/12/2017"), lean(.1, -6.)]; f = fact("p", "Date of Testing", "26/12/2017", R)
    assert f.state == State.ACCEPT and f.field == "date_of_testing" and f.box.y0 == .1


def test_everything_else_waits_or_is_not_readable():
    page = look("page", "Date of Testing 26/12/2017 Estimate Rs: 20.00 Lakhs"); say = lambda *a: fact("p", "Date of Testing", a[0], [page, LABEL, *a[1:]])
    assert say("26/12/2017", look("line", "26/12/2017"), lean(.1, 4.)).blocker == "written by hand, and no sum covers it"
    assert say("26/12/2017", look("line", "26/12/2017"),).state == State.REVIEW                                   # nobody asked whether it is typed
    assert say("26/12/2017", look("line", "26/12/2017", p=.5), lean(.1, -6.)).blocker == "the look at the line is not certain enough"
    assert say("20,00,000.00", look("line", "Rs: 20.00 Lakhs"), lean(.1, -6.)).state == State.REVIEW      # tidied up by the form
    f = say("unclear"); assert f.state == State.CANNOT_READ and f.text is None


def test_a_value_belongs_to_its_label():
    """Seen on a real lab report: "No. of cubes tested: 3" was found at the note "3. Any correction invalidates this report"."""
    page = look("page", "<td>No. of cubes tested</td><td>:</td><td>3</td> 3. Any correction invalidates this report."); label = {**LABEL, "text": "No. of cubes tested"}; note = look("line", "3. Any correction invalidates this report.", .9)
    assert follows("No. of cubes tested", "3", page["text"]) and not follows("Grade", "3", page["text"])
    assert fact("p", "No. of cubes tested", "3", [page, label, note, lean(.9, -6.)]).blocker == "it is not clear that this belongs to the label"
    f = fact("p", "No. of cubes tested", "3", [page, label, note, look("line", "3"), lean(.1, -6.), lean(.9, -6.)]); assert f.state == State.ACCEPT and f.box.y0 == .1


def test_an_empty_page_is_called_what_it_is():
    """What the 4-bit reader wrote about a blank sheet and about a photo of no paper."""
    def title(*reads):
        p = Paper(id="x", project_id="y", kind=PaperKind.OTHER, title="Paper", page_ids=["p"]); facts([p], {"p": list(reads)}); return p.title, p.fields
    form = '{"document": "unclear", "details": [{"label": "unclear", "value": "unclear"}]}'; blank = '<img alt="A blank white page."/>A completely blank white page with no visible content, text, or markings.'
    assert title(look("page", blank), look("facts", '{"document": "", "details": []}')) == ("No writing on this page", {})
    assert title(look("page", blank), look("line", "<img/>"), look("facts", form)) == ("No writing on this page", {})
    assert title(look("page", "Circular No. 4 of 2026"), look("facts", form))[0] == "Paper"
    assert title(look("page", '<img alt="A stamp."/>A round stamp.'), look("line", "Received 4/2/26"))[0] == "Paper"      # a stamp has writing on it


def test_the_numbered_lines_of_a_form_are_no_details():
    """Seen on a real bill form: "7. Net amount due to or from Contractor" became a detail with the name "7"."""
    p = Paper(id="b", project_id="x", kind=PaperKind.RUNNING_BILL, title="Bill", page_ids=["p"]); said = '{"document": "BILL", "details": [{"label": "7", "value": "Net amount due to or from Contractor"}, {"label": "a", "value": "Previous payment"}, {"label": "\u0926\u093f\u0928\u093e\u0902\u0915", "value": "26/12/2017"}]}'
    facts([p], {"p": [{**look("facts", said), "said": None}]}); assert list(p.fields) == ["\u0926\u093f\u0928\u093e\u0902\u0915"]


def test_equal_looks_say_nothing_about_a_column_of_an_unknown_paper():
    from decimal import Decimal as D
    from milaan.build.alike import UNKNOWN, alike
    from milaan.types import Box, Figure, Row
    R = [look("page", "<td>30.00</td>"), {**look("typed", ""), "lean": -6.}, look("line", "30.00", p=.999), look("print", "30.00", p=.999), look("cell", "30.00", p=.999)]
    def read(kind):
        f = Figure(id="r.quantity", field="quantity", text="30.00", value=D("30.00"), state=State.REVIEW, read_by="patram", box=Box(**box(.1))); alike([Paper(id="o", project_id="x", kind=kind, title="", page_ids=["p"], rows=[Row(id="r", paper_id="o", page_id="p", order=0, kind="rate_line", figures={"quantity": f})])], {"p": R}); return f
    assert read(PaperKind.AGREEMENT).state == State.ACCEPT and (f := read(PaperKind.OTHER)).state == State.REVIEW and f.blocker == UNKNOWN
