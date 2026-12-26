"""Totals, counts and comparisons: what is proven, what is open, and what must not be added up."""
from decimal import Decimal as D
from milaan.find import worked
from milaan.types import Box, Figure, Paper, PaperKind as K, Row, State


def fig(i, name, v, ok=True, unit=None):
    return Figure(id=i, field=name, text=None if v is None else str(v), value=None if v is None else D(str(v)), unit=unit, state=State.ACCEPT if ok else State.REVIEW, box=Box(page_id="p1", x0=0, y0=0, x1=1, y1=1))


def line(pid, kind, no, words, **f):
    return Row(id=f"{pid}.{no}.{kind}", paper_id=pid, page_id="p1", order=1, kind=kind, item_no=no, description=words, figures={k: fig(f"{pid}.{no}.{k}", k, *(v if isinstance(v, tuple) else (v,))) for k, v in f.items()})


def papers(open_=False):
    bill = Paper(id="b", project_id="x", kind=K.RUNNING_BILL, title="RA Bill 1", page_ids=["p1"], fields={"total": fig("b.t", "total", "1500.00")}, rows=[
        line("b", "bill_line", "1", "Supplying DI pipe 200 mm", quantity=(100, True, "Rmt"), rate=5, amount=(500, not open_)), line("b", "bill_line", "2", "Laying DI pipe 200 mm", quantity=(100, True, "Rmt"), rate=3, amount=300),
        line("b", "bill_line", "3", "Excavation in hard rock", quantity=(20, True, "Cum"), rate=35, amount=700), line("b", "bill_line", "4", "Plaster", quantity=(0, True, "Sqm"), rate=9, amount=0)])
    book = Paper(id="m", project_id="x", kind=K.MEASUREMENT_BOOK, title="Measurement book", page_ids=["p1"], rows=[line("m", "total", "1", "", total=100), line("m", "total", "3", "", total=(18, not open_))])
    deal = Paper(id="a", project_id="x", kind=K.AGREEMENT, title="Agreement", page_ids=["p1"], rows=[line("a", "rate_line", "1", "Supplying DI pipe", quantity=90, rate=5), line("a", "rate_line", "3", "Excavation in hard rock", quantity=20, rate=30)])
    return [bill, book, deal]


def ask(q, P=None):
    P = P or papers(); p = worked.plan(q, P); return worked.carry_out(p, P, q) if p else None


def test_a_total_with_every_figure_proven():
    a = ask("What is the total amount of the bill?"); assert a.worked.status == "proven" and a.worked.value == D(1500) and len(a.worked.rows) == 4 and "same total" in a.text


def test_open_figures_are_told_apart():
    a = ask("What is the total amount of the bill?", papers(True)); assert a.worked.status == "partly" and a.worked.open == 1 and "Rs 1,000.00 proven in 3 of 4 lines" in a.text and "Rs 1,500.00" in a.text


def test_supplied_and_laid_pipe_is_not_added_up():
    a = ask("How many metres of pipe are billed in all?"); assert a.worked.value == D(100) and "not added up" in a.text


def test_billed_above_measured_and_agreed():
    a = ask("Which items are billed more than measured?"); assert "item 3 by 2.00" in a.text and a.worked.value == 1
    a = ask("Is any rate in the bill higher than the agreement?"); assert "item 3 by 5.00" in a.text
    a = ask("Which items are billed more than measured?", papers(True)); assert a.worked.status == "partly" and "No item is proven" in a.text and "item 3" in a.text


def test_items_with_nothing_billed_are_no_small_amounts():
    assert ask("Which item has the lowest amount?").worked.value == D(300)


def test_a_question_for_a_place_or_a_single_figure_goes_to_the_search():
    for q in ("What is the rate of item 3?", "On which page is the total of item 3?", "Who is the contractor?", "How many metres of curtain cloth are billed in all?"):
        assert ask(q) is None, q


def test_an_item_that_stands_elsewhere():
    a = ask("What is the total quantity of item 2 in the measurement book?"); assert a.not_found and "It stands in: RA Bill 1" in a.text


def test_missing_kind_of_paper():
    a = ask("How many invoices are there?"); assert a.worked.value == 0 and "no invoice" in a.text


def test_papers_in_dollars_are_not_answered_in_rupees():
    a = ask("What is the total amount of the bill?"); b = worked.other_money(a, "Price (USD) Total US$ 1,500.00")
    assert "US$ 1,500.00" in b.text and "Rs" not in b.text and b.worked.unit == "US$" and b.worked.shown == "US$ 1,500.00" and b.worked.value == a.worked.value
    assert worked.other_money(a, "US$ 18.05 at Rs 83.10").text == a.text and worked.other_money(a, "Total 1,500.00").text == a.text      # rupees are named too, or no money at all


def test_a_file_on_which_nothing_can_be_read_is_answered_and_does_not_fail():
    from milaan.find.ask import Search
    a = Search(None).ask([], [], "What does it say?"); assert a.not_found and "Nothing could be read" in a.text


def test_a_thing_the_file_does_not_know_is_not_added_up_from_half_its_name():
    P = papers(); P[0].rows += [line("b", "bill_line", "5", "Machine cut granite", quantity=(5, True, "Sqm"), rate=100, amount=500)]
    assert ask("What is the total cost of the machine cut granite?", P).worked.value == D(500)
    for q in ("What is the total cost of the coffee machine?", "How much was spent on the washing machine in all?", "कॉफी मशीन की कुल राशि कितनी है?", "What is the total cost of the telescope?", "How many pipes of copper are in the bill?"): assert ask(q, P) is None, q


def test_a_slip_in_a_word_and_words_without_a_thing_change_nothing():
    for q in ("What is the total amount payable for excavetion in hard rock?", "What is the total cost of excavation in hard rock till now?"): assert ask(q).worked.value == D(700), q


def test_the_search_says_so_when_no_paper_has_the_thing():
    from milaan.find import Search
    P = papers(); P[0].rows += [line("b", "bill_line", "5", "Machine cut granite", quantity=(5, True, "Sqm"), rate=100, amount=500)]; S = Search("")
    for q, w in (("What does the coffee machine cost?", "coffee"), ("What is the total cost of the telescope?", "telescope"), ("How much was spent on the swimming pool?", "swimming"), ("कॉफी मशीन की कीमत क्या है?", "कॉफी")):
        a = S.ask(P, [], q); assert a.not_found and w in a.text and a.worked is None, (q, a.text)
    a = S.ask(P, [], "What does the machine cut granite cost?"); assert not a.not_found and "500" in a.text


def test_the_total_of_a_bill_is_its_money():
    """Nobody means the sum of the quantities, and with a row missing the answer is only a part."""
    for q in ("What is the total of the bill?", "What is the bill total?", "Total of the running bill?", "How much is the bill?", "How much does the contractor ask for?", "What does the bill come to?", "बिल का कुल कितना है?", "बिलाची एकूण बेरीज किती?"):
        a = ask(q); assert a.worked and a.worked.value == D(1500) and a.worked.unit in ("Rs", "rs", "₹") or "1,500.00" in a.text, (q, a.text)
    assert ask("What is the total quantity of item 3 in the measurement book?").worked.value == D(18)
