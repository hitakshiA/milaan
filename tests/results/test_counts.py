"""The scorers must not lose a wrong figure. An earlier version paired rows by their figures and passed over a row that had nothing in common with the key: a paper that says 100, read and accepted as 900, was then counted nowhere."""
import csv, json, sys
from pathlib import Path
ROOT = Path(__file__).parents[2]; sys.path[:0] = [str(ROOT), str(ROOT / "results/city"), str(ROOT / "tests")]
import outside, table


def figure(field: str, text: str, y: float, state: str = "accept", x: float = .5) -> dict:
    return {"field": field, "text": text, "state": state, "proofs": [{"kind": "page_sum"}], "box": {"page_id": "p-1", "x0": x, "x1": x + .1, "y0": y, "y1": y + .02}}


def bill(folder: Path, rows: list[dict]) -> None:
    (folder / "job1").mkdir(parents=True)
    (folder / "job1/build.json").write_text(json.dumps({"job": "job1", "files": {"p-1": "bill.pdf"}, "papers": [{"title": "", "page_ids": ["p-1"], "fields": {}, "rows": [{"figures": r} for r in rows]}], "money": {}, "questions": [], "out": {"lines": [], "checks": []}}))


def counted(tmp_path: Path, key: str, rows: list[dict], beside: list[dict] = ()) -> dict:
    keys = tmp_path / "keys"; keys.mkdir(); (keys / "job1.bill.txt").write_text(f"bill.pdf | 1\n{key}\n"); (keys / "beside.jsonl").write_text("".join(json.dumps({"job": "job1", "file": "bill.pdf", "page": 1} | b) + "\n" for b in beside)); bill(tmp_path / "run", rows)
    table.make(tmp_path / "counts", "first", keys, {"now": tmp_path / "run"}); return table.count("first", "now", tmp_path / "counts")


def test_a_wrong_figure_without_a_partner_is_counted(tmp_path):
    f = figure("amount", "900", .3); n = counted(tmp_path, "a=100", [{"amount": f}], [{"field": "amount", "box": f["box"], "eye": "100", "here": True}])
    assert (n["figures"], n["right"], n["accepted"]) == (1, 0, 0) and n["wrong"] == 1 and n["all_accepted"] == 1 and n["ways"] == {"sum": [1, 1]}


def test_an_accepted_figure_nobody_looked_up_does_not_pass_as_right(tmp_path):
    n = counted(tmp_path, "a=100", [{"amount": figure("amount", "900", .3)}]); assert n["unsettled"] == 1 and n["all_accepted"] == 1


def test_the_right_figure_under_another_heading_is_wrong(tmp_path):
    f = figure("total", "255", .6); n = counted(tmp_path, "q=10 r=5 a=50", [{"quantity": figure("quantity", "10", .3, x=.2), "rate": figure("rate", "5", .3, x=.4), "amount": figure("amount", "50", .3, x=.6)}, {"total": f}], [{"field": "total", "box": f["box"], "eye": "255", "here": False}])
    assert (n["right"], n["accepted"], n["wrong_in_key"], n["other_heading"], n["wrong"]) == (3, 3, 0, 1, 1)


def test_a_bill_that_was_not_built_stops_the_count(tmp_path):
    keys = tmp_path / "keys"; keys.mkdir(); (keys / "job1.bill.txt").write_text("bill.pdf | 1\na=100\n")
    try: table.make(tmp_path / "counts", "first", keys, {"now": tmp_path / "nothing"})
    except SystemExit as e: assert "were not built" in str(e)
    else: raise AssertionError("a missing bill was passed over")
    assert not (tmp_path / "counts").exists()


def test_a_figure_typed_wrong_breaks_its_product():
    from products import EXACT, NOT, ROUNDED, comes_out, count, products
    row = {"q": "169.11", "r": "5045.90", "a": "853292.00"}; assert products(row) == [("q", "r", "a")] and comes_out(row, ("q", "r", "a")) == ROUNDED and comes_out(row | {"r": "5046.90"}, ("q", "r", "a")) == NOT
    row = {"n": "2", "l": "3.50", "b": "0.23", "q": "1.61"}; assert products(row) == [("n", "l", "b", "q")] and comes_out(row, ("n", "l", "b", "q")) == EXACT and comes_out(row | {"b": "0.28"}, ("n", "l", "b", "q")) == NOT
    n = count(); assert n["right"] / n["products"] > .98 and n["noticed"] > .9


def test_the_published_counts_leave_nothing_open():
    """Every accepted figure on a page with a key was looked at, for every run that is published."""
    for f in sorted((ROOT / "results/city/counts").glob("*.beside.csv")):
        left = [r for r in csv.DictReader(open(f)) if r["verdict"] == "not looked at"]; assert not left, f"{f.name}: {left[:3]}"
