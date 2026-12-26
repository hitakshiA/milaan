"""A line that the reader could not name says something about the reading, and nothing about the contractor. And what a person says about a row counts."""
from milaan.by_person import NotANumber, put_right, typed_row
from milaan.rules import check
from milaan.types import Page, PaperKind as K, Result as R
from .build import make, spec
from .test_each_rule import paper
import pytest


def bare(p):
    """The bill with one line that lost its number and its words."""
    b = paper(p, "bill"); r = next(r for r in b.rows if r.kind == "bill_line"); no = r.item_no; r.item_no = None; r.description = ""; r.figures.pop("item_no", None); return b, r, no


def page(id, **k): return Page(id=id, paper_id=None, number=1, image_url="", original_url="", width=10, height=10, **k)


def test_a_line_without_a_name_is_no_claim_against_the_contractor():
    p = make(spec()); b, r, no = bare(p); out = check("construction", p); x = next(x for x in out.lines if x.id == r.id)
    c = next(c for c in out.checks if c.line_id == r.id and c.rule == "item_in_agreement"); assert c.result == R.CANNOT_CHECK and "could not be linked" in c.title and "extra item" not in " ".join(c.steps) and x.link and x.where and x.waits_for == "person"
    assert (x.link_hint == no) == any("same rate: item" in s for s in c.steps)


def test_the_item_a_person_names_is_the_item():
    p = make(spec()); before = {x.id: x for x in check("construction", p).lines}; b, r, no = bare(p); q = put_right(p, [page(r.page_id, said_items={r.id: [no, "clerk"]})]); x = next(x for x in check("construction", q).lines if x.id == r.id)
    assert x.item_no == no and not x.link and x.agreed_rate == before[r.id].agreed_rate and x.measured_qty == before[r.id].measured_qty and x.payable_amount == before[r.id].payable_amount


def test_rows_of_a_book_below_the_named_one_go_with_it():
    p = make(spec()); book = next(x for x in p if x.kind == K.MEASUREMENT_BOOK); g = book.page_ids[0]; M = [r for r in book.rows if r.page_id == g and r.kind == "measurement"]; first = M[0].item_no; same = []
    for r in M:
        if r.item_no != first: break
        r.item_no = None; r.figures.pop("item_no", None); same.append(r.id)
    q = put_right(p, [page(g, said_items={same[0]: [first, "clerk"]})]); got = {r.id: r.item_no for x in q for r in x.rows}; assert {got[i] for i in same} == {first}


def test_a_typed_row_takes_its_place_on_the_page():
    p = make(spec()); b = paper(p, "bill"); g = b.page_ids[0]; n = len(b.rows); k = {"item_no": "", "description": "", "unit": "", "box": None}
    t = typed_row(g, K.RUNNING_BILL, 1, "clerk", **{**k, "item_no": "77", "figures": {"quantity": "2", "rate": "1,000.00", "amount": "2,000.00"}}); q = put_right(p, [page(g, typed_rows=[t], rows_missing=True)]); c = paper(q, "bill")
    assert len(c.rows) == n + 1 and [r.order for r in c.rows if r.page_id == g] == list(range(len([r for r in c.rows if r.page_id == g]))) and c.short_pages == [g] and next(x for x in check("construction", q).lines if x.item_no == "77").claimed_amount == 2000
    for bad in ({}, {"quantity": "two"}, {"weight": "3"}):
        with pytest.raises(NotANumber): typed_row(g, K.RUNNING_BILL, 1, "clerk", **{**k, "figures": bad})
