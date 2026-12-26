"""A page of lines like "1st cross road | 1x1 | 1", without a grid of ours: three different things that all hold a 1. Each ring has to lie on its own."""
from decimal import Decimal
from milaan.build.trace import trace
from milaan.types import Box, Figure, Paper, PaperKind, Row, State

N = 6; Y = [.30 + .1 * k for k in range(N)]                   # where the lines really stand


def page(missing=()):
    band = lambda k: Box(page_id="p", x0=.05, y0=round(.1 + .85 * k / N, 4), x1=.95, y1=round(.1 + .85 * (k + 1) / N, 4))      # the rows, shared out evenly over the sheet
    fig = lambda k, n, t: Figure(id=f"r{k}.{n}", field=n, text=t, value=Decimal(1), state=State.REVIEW, box=band(k), candidates=[])
    rows = [Row(id=f"r{k}", paper_id="b", page_id="p", order=k, kind="measurement", description="1st cross road", figures={"number": fig(k, "number", "1x1"), "quantity": fig(k, "quantity", "1")}) for k in range(N)]
    look = lambda t, x0, x1, y: {"kind": "line", "view": None, "text": t, "candidates": [], "finish": "stop", "box": {"page_id": "p", "x0": x0, "y0": y - .015, "x1": x1, "y1": y + .015}}
    reads = [r for k, y in enumerate(Y) for r in (look("1st", .20, .24, y), look("1x1", .50, .54, y), *([] if k in missing else [look("1", .80, .83, y - .01)]))]
    b = Paper(id="b", project_id="j", kind=PaperKind.MEASUREMENT_BOOK, title="Measurement book", page_ids=["p"], rows=rows); trace([b], {"p": reads}); return [(r.figures["number"].box, r.figures["quantity"].box) for r in b.rows]


def test_each_one_gets_its_own_ring():
    for y, (n, q) in zip(Y, page()):
        assert (n.x0, n.x1) == (.5, .54) and abs((n.y0 + n.y1) / 2 - y) < .001 and (q.x0, q.x1) == (.8, .83) and abs((q.y0 + q.y1) / 2 - y) < .02


def test_a_quantity_nobody_found_marks_its_line_and_not_the_next_one():
    B = page(missing=(2,)); n, q = B[2]; assert q.x0 >= n.x1 and q.x1 > .9 and q.y0 < Y[2] < q.y1 and q.y1 - q.y0 < .06
    assert all((q.x0, q.x1) == (.8, .83) for k, (_, q) in enumerate(B) if k != 2)
