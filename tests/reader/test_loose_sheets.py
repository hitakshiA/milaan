"""A bill that arrives as four photos is one bill, in whatever order the photos come."""
from itertools import permutations
from types import SimpleNamespace as N
from milaan.build.sort import Group, items_of, loose_sheets
from milaan.types import PaperKind as K

ROLES = ["item_no", "description", "unit", "quantity", "rate", "amount"]


def _table(a, z): return "<table>" + "".join(f"<tr><td>{i}</td><td>Brick work</td><td>Cum</td><td>2.00</td><td>10.00</td><td>20.00</td></tr>" for i in range(a, z + 1)) + "</table>"
def _view(name, whole, roles=()): return N(whole=whole, page=N(id=f"p-{name}-1"), sheets=[N(roles=list(roles))] if roles else [], name=name)


def _groups(order):
    V = {"cover": _view("cover", "1st & Final Bill\n<table><tr><td>Date</td><td>4</td></tr></table>"), "a": _view("a", _table(1, 14), ROLES), "b": _view("b", _table(15, 24), ROLES), "c": _view("c", _table(25, 33), ROLES), "rates": _view("rates", "Schedule B\n" + _table(1, 33), ROLES)}
    kind = {"cover": K.RUNNING_BILL, "a": K.RUNNING_BILL, "rates": K.AGREEMENT}; views = [V[n] for n in order]; return [Group(kind.get(v.name, K.OTHER), [v]) for v in views], views


def test_items_of_a_page():
    assert items_of(_view("a", _table(15, 24))) == (15, 24)
    assert items_of(_view("a", "no list here")) is None


def test_four_photos_of_one_bill_become_one_bill():
    for order in permutations(("a", "b", "c")):
        G, views = _groups(("rates", "cover", *order)); out = loose_sheets(G, views); bills = [[v.name for v in g.views] for g in out if g.kind == K.RUNNING_BILL]
        assert bills == [["cover", "a", "b", "c"]], order
        assert [v.name for g in out for v in g.views if g.kind == K.AGREEMENT] == ["rates"]


def test_pages_of_a_pdf_are_left_alone():
    G, views = _groups(("cover", "a", "b"))
    for i, v in enumerate(views): v.page.id = f"p-one-{i + 1}"
    assert len(loose_sheets(G, views)) == 3


def test_what_a_person_says_about_a_page_counts_more_than_its_words():
    from milaan.build.sort import kind_of
    v = N(page=N(id="p-one-1", said_kind=K.LAST_BILL), whole="AGREEMENT No 12 between the city and the contractor", lines=[]); assert kind_of(v)[0] == K.LAST_BILL
