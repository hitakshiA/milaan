"""Holds that were wrong on real bills of the 40-bill test, each as a small case. Money is held only when no other reading of the papers is left."""
from decimal import Decimal
from milaan.links import match_items
from milaan.reader.printed import _tables
from milaan.rules import check
from milaan.rules.run import money
from milaan.types import Candidate, Figure, Paper, PaperKind, Result as R, State
from .build import make, row, spec
from .test_each_rule import paper

LEADS = ["0 to 50 m", "50 to 100 m", "100 to 150 m", "150 to 200 m", "200 to 250 m"]; RATES = ["315.18", "412.00", "458.35", "484.10", "560.32"]


def line(id, no, desc, rate, unit="cum", kind="bill_line"):
    return row(id, "x", "x1", 0, kind, no, desc, unit, quantity="1", rate=rate)


def test_a_bill_that_skips_one_item_and_counts_on():
    """Bill item 3 is agreement item 4, and so on to the end. By number alone every price looks too high."""
    agreed = [line("a1", "1", "Excavation in ordinary soil for drains", "120.00")] + [line(f"a{i + 2}", str(i + 2), d, r) for i, (d, r) in enumerate(zip(LEADS, RATES))] + [line("a7", "7", "Granite stone masonry in cement mortar", "4871.76"), line("a8", "8", "Vitrified floor tiles on a bed of mortar", "980.00")]
    bill = [line("b1", "1", "Excavation in ordinary soil for drains", "120.00")] + [line(f"b{i + 1}", str(i + 1), d, r) for i, (d, r) in enumerate(zip(LEADS, RATES)) if i] + [line("b6", "6", "Granite stone masonry in cement mortar", "4871.76"), line("b7", "7", "Vitrified floor tiles on a bed of mortar", "980.00")]
    m = match_items(bill, agreed)
    assert {k: v.right for k, v in m.items()} == {"b1": "a1", "b2": "a3", "b3": "a4", "b4": "a5", "b5": "a6", "b6": "a7", "b7": "a8"}


def test_a_higher_price_on_the_right_item_stays_certain():
    """The rate check must still catch it: same number, same words, another price, though another line has exactly that price."""
    agreed = [line(f"a{i}", str(i + 1), d, r) for i, (d, r) in enumerate(zip(["Excavation in soil", "Plain concrete below drain", "Brick masonry in walls", "Cement plaster 12 thick", "Painting two coats"], RATES))]
    bill = [r.model_copy(update={"id": f"b{i}"}) for i, r in enumerate(agreed)]; bill[1] = line("b1", "2", "Plain concrete below drain", RATES[3])
    m = match_items(bill, agreed); assert m["b1"].right == "a1" and m["b1"].certain


def test_figures_that_slid_down_by_a_row_are_asked():
    """The reader missed one line of the table: from there on every row has the words of one item and the figures of the one before."""
    D = ["Excavation in soil", "Plain concrete below drain", "Brick masonry in walls", "Cement plaster 12 thick", "Painting two coats"]; agreed = [line(f"a{i}", str(i + 1), d, r) for i, (d, r) in enumerate(zip(D, RATES))]
    bill = [r.model_copy(update={"id": f"b{i}"}) for i, r in enumerate(agreed)]; bill[2], bill[3] = line("b2", "3", D[2], RATES[1]), line("b3", "4", D[3], RATES[2])
    m = match_items(bill, agreed); assert not m["b2"].certain and not m["b3"].certain and "price is exactly that of item" in m["b2"].why and m["b0"].certain and m["b4"].certain


def test_a_book_total_beside_the_price_of_another_item_holds_nothing():
    s = spec(); s["claimed"] = {"1": "900.00", "5": "900.00"}; p = make(s); b = paper(p, "bill"); L = [r for r in b.rows if r.kind == "bill_line"]; assert [c for c in check("construction", p).checks if c.result == R.HOLD and c.rule == "measured_vs_billed"]
    ag = {r.item_no: r.figures["rate"].text for q in p if q.kind == PaperKind.AGREEMENT for r in q.rows if r.kind == "rate_line" and "rate" in r.figures}
    for r in L:
        other = next((v for k, v in ag.items() if k != r.item_no and v != ag.get(r.item_no) and list(ag.values()).count(v) == 1 and len(v.replace(".", "").strip("0")) >= 3), None)
        for q in p:
            if q.kind == PaperKind.MEASUREMENT_BOOK and other: q.rows.append(row(f"strange.{r.id}", q.id, q.rows[-1].page_id, 9999, "book_rate", r.item_no, "Rate", None, rate=other))
    assert not [c for c in check("construction", p).checks if c.result == R.HOLD and c.rule == "measured_vs_billed"]


def test_when_a_person_missed_a_row_in_the_book_nothing_is_held_for_it():
    s = spec(); s["claimed"] = {"1": "900.00"}; p = make(s); held = lambda q: [c for c in check("construction", q).checks if c.result == R.HOLD and c.rule == "measured_vs_billed"]; assert held(p)
    q = [x.model_copy(update={"short_pages": x.page_ids[:1]}) if x.kind == PaperKind.MEASUREMENT_BOOK else x for x in p]; out = check("construction", q)
    assert not held(q) and [c for c in out.checks if c.rule == "every_row_read"] and any("row is missing" in " ".join(c.steps) for c in out.checks if c.rule == "measured_vs_billed")


def test_rows_at_the_edge_of_a_picture_that_nobody_can_read_are_not_held_against_the_book():
    s = spec(); s["claimed"] = {"1": "900.00"}; p = make(s); held = lambda q: [c for c in check("construction", q).checks if c.result == R.HOLD and c.rule == "measured_vs_billed"]; assert held(p)
    q = [x.model_copy(update={"cut_pages": x.page_ids[:1]}) if x.kind == PaperKind.MEASUREMENT_BOOK else x for x in p]; assert not held(q) and any("also shows a part of another page" in " ".join(c.steps) for c in check("construction", q).checks if c.rule == "measured_vs_billed")


def test_when_a_person_missed_a_row_of_the_bill_its_total_is_not_held_against_it():
    p = make(spec()); b = paper(p, "bill"); b.rows.remove(next(r for r in b.rows if r.kind == "bill_line")); sums = lambda q: [c for c in check("construction", q).checks if c.rule == "bill_adds_up" and c.result == R.HOLD]; assert sums(p)
    q = [x.model_copy(update={"short_pages": x.page_ids[:1]}) if x.kind == PaperKind.RUNNING_BILL else x for x in p]; assert not sums(q)


def test_same_number_other_words_other_price_is_asked():
    m = match_items([line("b1", "44", "Earth work excavation by manual means for drains", "189.74")], [line("a1", "44", "Dismantling of existing structures like culverts by manual means", "372.06")])
    assert not m or not m["b1"].certain


def test_no_words_and_a_price_far_away_is_asked():
    m = match_items([line("b1", "5", "", "0.60")], [line("a1", "5", "Granite slabs of selected quality", "800.00")])
    assert not m or not m["b1"].certain


def test_two_leads_under_one_number_are_not_one_item():
    p = make(spec()); b = paper(p, "bill"); last = b.rows[-1]
    x = last.model_copy(deep=True, update={"id": "twin", "description": "Lead 50 to 100 m"}); last.description = "Lead 0 to 50 m"
    for k, f in x.figures.items(): f.id = f"twin.{k}"
    b.rows.append(x)
    assert not [c for c in check("construction", p).checks if c.rule == "item_billed_twice" and c.line_id == "twin"]


def test_a_unit_that_may_be_cut_off_holds_nothing():
    from milaan.rules.construction.agreement import _cut
    assert _cut("Sq.m", "m") and _cut("mt", "t") is False and _cut("Cum", "m") and not _cut("Sqm", "Cum") and not _cut("Sqm", "sq.m")


def test_nothing_is_held_from_an_amount_nobody_knows():
    s = spec(); p = make(s); b = paper(p, "bill"); r = next(r for r in b.rows if r.kind == "bill_line"); f = r.figures["rate"]; f.text = "99999.00"; f.value = Decimal("99999.00")
    a = r.figures["amount"]; a.state = State.REVIEW; a.text = None; a.value = None; a.candidates = []; a.proofs = []
    o = check("construction", p); m = money(o); assert m["payable"] >= 0 and not [c for c in o.checks if c.line_id == r.id and c.result == R.HOLD]


def test_schedule_b_beside_the_bills_own_columns():
    t = "<table><tr><th>Sl No</th><th>Description of item</th><th>Unit</th><th>As per modified Schedule-B Qty</th><th>Rate</th><th>Previous bill Qty</th><th>This bill Qty</th><th>Upto date Qty</th><th>Upto date Amount</th></tr>" \
        "<tr><td>1</td><td>Excavation</td><td>cum</td><td>500.00</td><td>120.00</td><td>100.00</td><td>50.00</td><td>150.00</td><td>18000.00</td></tr><tr><td>2</td><td>Concrete</td><td>cum</td><td>80.00</td><td>4800.00</td><td>10.00</td><td>20.00</td><td>30.00</td><td>144000.00</td></tr></table>"
    R = _tables(t)[0].roles; assert R[3] == "qty_agreement" and R[5:8] == ["qty_last_bill", "qty_this_bill", "qty_upto_date"]


def _shifted(book_like_bill: bool):
    """Every item of the bill is numbered 20 higher than in the agreement. The book writes one of the two numbers."""
    from milaan.rules.base import Papers
    from milaan.rules.settings import DEFAULT
    p = make(spec()); agr = next(x for x in p if x.kind == PaperKind.AGREEMENT); b = next(x for x in p if x.kind == PaperKind.RUNNING_BILL); L = [r for r in b.rows if r.kind == "bill_line"]
    for r in L: r.item_no = str(int(r.item_no) + 20)                                      # the bill counts on its own
    if book_like_bill:
        for m in (x for x in p if x.kind == PaperKind.MEASUREMENT_BOOK):
            for r in m.rows:
                if r.item_no: r.item_no = str(int(r.item_no) + 20)
    return {l.row.item_no: (l.item, len(l.segs)) for l in Papers(p, DEFAULT).lines}


def test_the_book_may_count_like_the_bill_or_like_the_agreement():
    like, unlike = _shifted(True), _shifted(False)
    assert all(int(i) > 20 for i, _ in like.values()) and all(int(i) < 20 for i, _ in unlike.values())
    assert [n for _, n in like.values()] == [n for _, n in unlike.values()] and sum(n for _, n in like.values()) > 0


def test_a_line_without_a_number_finds_its_item_by_price_and_quantity():
    from milaan.links import by_price
    p = make(spec()); b = next(x for x in p if x.kind == PaperKind.RUNNING_BILL); m = next(x for x in p if x.kind == PaperKind.MEASUREMENT_BOOK)
    for no, rate, q in (("90", "52.17", "971.04"), ("91", "342.53", "429.45")):
        m.rows += [row(f"m{no}r", m.id, m.page_ids[0], 900, "book_rate", no, "Rate", rate=rate), row(f"m{no}t", m.id, m.page_ids[0], 901, "total", no, "Total", total=q)]
    L = [row("n1", b.id, b.page_ids[0], 80, "bill_line", None, "Above 125%", "cum", quantity="971.04", rate="52.17"), row("n2", b.id, b.page_ids[0], 81, "bill_line", None, "Above 125%", "cum", quantity="1526.90", rate="342.53"), row("n3", b.id, b.page_ids[0], 82, "bill_line", None, "Up to 125%", "cum", quantity="5.00", rate="999.99")]
    assert by_price(L, p) == {"n1": ("90", True), "n2": ("91", False)}


def test_serial_numbers_under_the_heading_of_the_quantity():
    """The whole-page reading ran two columns into one, and 1, 2, 3 came to stand under "Approved Qty."."""
    t = "<table><tr><th>Approved Qty.</th><th>Description</th><th>Unit</th><th>Approved Rate</th></tr>" + "".join(f"<tr><td>{i}</td><td>Providing and laying work number {w} as directed by the engineer</td><td>Cum</td><td>{r}</td></tr>" for i, w, r in ((1, "one", "250.0"), (2, "two", "5800.0"), (3, "three", "6800.0"), (4, "four", "350.0"))) + "</table>"
    assert _tables(t)[0].roles[0] == "item_no"
    assert _tables(t.replace("<td>3</td>", "<td>7</td>"))[0].roles[0] == "quantity"


def _line_of(p, no="2"):
    b = paper(p, "bill"); return next(r for r in b.rows if r.kind == "bill_line" and r.item_no == no)


def _two_totals(first, second, basis=("other_book", "other_book")):
    """The book keeps two totals under item 2; the one it ends with is `first`."""
    p = make(spec()); r = _line_of(p); m = next(x for x in p if x.kind == PaperKind.MEASUREMENT_BOOK and any(q.item_no == "2" and q.kind == "total" for q in x.rows)); T = [q for q in m.rows if q.item_no == "2" and q.kind == "total"][-1]
    n = next(k for k in ("total", "quantity") if k in T.figures); T.figures[n].text = first; T.figures[n].value = Decimal(first); T.basis = None; m.rows = [q for q in m.rows if not (q.item_no == "2" and q.kind == "measurement")]      # both quantities come from another book
    x = row("second", m.id, T.page_id, T.order + 1, "part_total", "2", "Above 125%", "cum", total=second); x.basis = basis[1]; m.rows.append(x)
    return p, r, x


def test_one_number_with_two_totals():
    q = str(_line_of(make(spec())).figures["quantity"].value)
    p, r, _ = _two_totals("0.50", q); C = [c for c in check("construction", p).checks if c.rule == "measured_vs_billed" and c.line_id == r.id]
    assert [c.result for c in C] == [R.PASS]                                                    # the second total is this line's
    p, r, _ = _two_totals("0.50", "0.70"); C = [c for c in check("construction", p).checks if c.rule == "measured_vs_billed" and c.line_id == r.id]
    assert [c.result for c in C] == [R.HOLD]                                                    # neither is: the bill claims more than was measured


def test_the_bills_own_quantity_beside_the_total_we_took():
    """The same quantity stands as the total of the item above. It may be this line's, so a person looks, and nothing is held."""
    q = str(_line_of(make(spec())).figures["quantity"].value); p, r, x = _two_totals("0.50", q); x.item_no = "1"
    C = [c for c in check("construction", p).checks if c.rule == "measured_vs_billed" and c.line_id == r.id]; assert C and C[0].result in (R.ASK, R.CANNOT_CHECK) and not C[0].rupees


def test_a_bill_that_takes_the_total_before_deductions_is_still_held():
    from milaan.links import own_total, also_there, Segment
    q = str(_line_of(make(spec())).figures["quantity"].value); p, r, x = _two_totals("0.50", q, ("net", "gross")); m = next(a for a in p if a.id == x.paper_id)
    s = [Segment(m, x.page_id, "2")]; assert own_total(s, Decimal(q)) is None and also_there(s, Decimal(q)) is None


def _ctx(*papers):
    from milaan.rules.base import Papers
    from milaan.rules.settings import DEFAULT
    return Papers(list(papers), DEFAULT)


def test_an_item_the_agreement_lacks_does_not_borrow_another_ones_price():
    """Items 1 to 3 stand on a page nobody sent in. Item 3 of the bill sounds like item 10 of the agreement, but item 10 is in the bill as well, under its own number."""
    p = make(spec()); bill, agreement = paper(p, "bill"), paper(p, "agr"); D = "Earth work excavation by mechanical means for "
    agreement.rows = [line("a10", "10", D + "surface levelling of ground", "75.08", kind="rate_line"), line("a11", "11", "Granular sub base of required grading", "2710.78", kind="rate_line")]
    bill.rows = [line("b3", "3", D + "foundation of all works", "84.32"), line("b10", "10", D + "surface levelling of ground", "75.08"), line("b11", "11", "Granular sub base of required grading", "2710.78")]
    L = {l.row.id: l for l in _ctx(bill, agreement).lines}; assert L["b3"].agreed is None and L["b10"].agreed.id == "a10"


def test_the_first_bill_has_no_last_bill():
    p = make(spec()); b = paper(p, "bill"); b.title = b.number = "First & Final Bill"; b.fields.pop("bill_no", None); assert _ctx(b).is_first
    b.title, b.number = "Running bill", None; b.rows = [row(f"r{i}", "x", "x1", i, "bill_line", str(i), "work", "cum", qty_this_bill=q, qty_upto_date=u, rate="10.00") for i, (q, u) in enumerate([("4.00", "4.00"), ("7.50", "7.50")])]; assert _ctx(b).is_first
    b.rows[1].figures["qty_upto_date"].value = Decimal("9.50"); assert not _ctx(b).is_first


def test_what_a_person_could_not_read_stays_open():
    """Another paper once settled such a figure, and the export said that this person had read it."""
    from milaan.build.prove import agree
    fig = lambda i, **k: Figure(id=i, field="quantity", text="25.00", value=Decimal("25.00"), candidates=[Candidate(text="25.00", p=.95)], **k)
    A, B = (Paper(id=i, project_id="p", kind=PaperKind.OTHER, title=i, page_ids=[i]) for i in "ab")
    a, b = fig("a1", state=State.CANNOT_READ, read_by="person"), fig("b1", state=State.REVIEW); agree(a, b, A, B)
    assert a.state == State.CANNOT_READ and b.state == State.REVIEW and not a.proofs and not b.proofs
    a, b = fig("a1", state=State.REVIEW), fig("b1", state=State.REVIEW); agree(a, b, A, B); assert a.state == b.state == State.ACCEPT
