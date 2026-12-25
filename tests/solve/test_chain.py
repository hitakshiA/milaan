from decimal import Decimal
from milaan.solve.figures import Read, field_of, clean, value
from milaan.solve.rows import RowIn
from milaan.solve.chain import Page, solve
from milaan.solve.accept import decide
F = lambda *t: field_of([Read(x) for x in t])
def row(i, n, l, b=None, d=None, q=None): return RowIn(i, {k: F(*([v] if isinstance(v, str) else v)) for k, v in dict(number=n, length=l, breadth=b, depth=d, quantity=q).items() if v})
top = lambda d: max(d, key=d.get)


def test_clean():
    assert clean("586976=00") == "586976.00" and clean("Rs 1,23,456/-") == "123456" and clean("2.25 m³") == "2.25" and clean("EMPTY") == "" and clean("1 x 4") == "1x4"
    assert value("(6.30+6.40)/2") == Decimal("6.35") and value("1x4") == 4


def test_a_misread_is_settled_by_the_sums():
    p = Page("p", [row("a", "2", "15.00", "0.60", "0.125", "2.25"), row("b", "1", ["30.00", "80.00"], "5.00", "0.125", "18.75"), row("c", "1", "12.00", "1.00", "1.00", "12.00")], total=F("33.00"))
    o = solve([p])[0]; r = o.rows[1]; assert top(r.p["length"]) == "30.00" and r.p["length"]["30.00"] > .99 and r.state["ok"] > .95 and o.total_state["ok"] > .95


def test_a_clerks_mistake_is_kept():
    p = Page("p", [row("a", "1", "12.00", "0.60", "0.90", ["8.48", "8.48"]), row("b", "1", "10.00", "1.00", "1.00", "10.00")], total=F("18.48"))
    r = solve([p])[0].rows[0]; assert top(r.p["quantity"]) == "8.48" and r.state["ok"] < .2, r


def test_one_wrong_size_on_the_whole_page():
    L = [("12.00", "1.20", "1.44"), ("8.50", "1.10", "0.94"), ("20.00", "0.90", "1.80"), ("15.50", "1.00", "1.55")]; p = Page("p", [row(str(i), "1", l, b, "0.07", q) for i, (l, b, q) in enumerate(L)], total=F("5.73"))
    o = solve([p])[0]; assert o.mode[0].habit == ("depth", 0.1) and o.mode[1] > .9 and all(top(r.p["depth"]) == "0.07" for r in o.rows)


def test_total_never_supplies_a_figure():
    p = Page("p", [RowIn("a", {"quantity": F("10.00")}), RowIn("b", {"quantity": F("71.00")})], total=F("27.00", "27.00"))      # 17.00 was never read by anyone
    assert not [d for d in decide([p])[0].figures.values() if d.state == "accept"]


def test_a_page_that_adds_up_is_accepted():
    p = Page("p", [row("a", "2", "15.00", "0.60", "0.125", "2.25"), row("b", "1", ["30.00", "80.00"], "5.00", "0.125", "18.75"), RowIn("c", {"quantity": F("12.00")})], total=F("33.00"))
    o = decide([p])[0]; assert o.adds_up and all(o.figures[r, "quantity"].state == "accept" for r in "abc") and not o.findings, {k: (d.text, d.p, d.blocker) for k, d in o.figures.items()}


def test_a_one_is_not_proved_by_a_product():
    """Real case: the book has a dash under depth. One reading said 1, four said "-", and 1 x 30.00 x 3.45 x 1 = 103.50 holds with either."""
    p = lambda *d: decide([Page("p", [row("a", "1", "30.00", "3.45", list(d), "103.50"), row("b", "1", "14.20", "2.95", None, "41.89")], total=F("145.39"))])[0].figures
    o = p("1", "-", "-", "-", "-"); assert o["a", "depth"].state == "review" and "changes no product" in o["a", "depth"].blocker and o["a", "quantity"].state == o["a", "length"].state == "accept"
    assert p("1", "1", "1", "-")["a", "depth"].state == "accept"


def test_carried_forward_links_pages():
    a = Page("1", [RowIn("a", {"quantity": F("10.00")}), RowIn("b", {"quantity": F("5.00")})], total=F("15.00", "75.00")); b = Page("2", [RowIn("c", {"quantity": F("4.00")})], bf=F("15.00"), total=F("19.00"), linked=True)
    o = solve([a, b]); assert top(o[0].total) == "15.00" and o[1].copy_ok > .95
    c = Page("2", [RowIn("c", {"quantity": F("4.00")})], bf=F("51.00", "51.00"), total=F("55.00", "55.00"), linked=True); o = solve([a, c]); assert o[1].copy_ok < .1 and top(o[1].bf) == "51.00"
