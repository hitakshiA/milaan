"""The ring around an open figure stands on its own cell, never on the whole row."""
from milaan.build.rings import rings
from milaan.places import crowded
from milaan.types import Box, Figure, Paper, PaperKind, Row, State

at = lambda x0, x1, n: Box(page_id="p", x0=x0, y0=.1 * n, x1=x1, y1=.1 * n + .04)


def book(*rows):
    """Each row: field -> (x0, x1[, state])."""
    R = [Row(id=f"r{n}", paper_id="p.p", page_id="p", order=n, kind="measurement", description="", figures={k: Figure(id=f"r{n}.{k}", field=k, box=at(v[0], v[1], n), state=v[2] if len(v) > 2 else State.REVIEW) for k, v in r.items()}) for n, r in enumerate(rows, 1)]
    return Paper(id="p.p", project_id="x", kind=PaperKind.MEASUREMENT_BOOK, title="", page_ids=["p"], page_numbers=["1"], fields={}, rows=R)


GOOD = {"length": (.30, .36), "breadth": (.40, .46), "quantity": (.70, .80)}


def test_a_ring_around_the_whole_row_moves_to_the_column_of_its_field():
    p = book(GOOD, GOOD, {"length": (.30, .36), "breadth": (.40, .46), "quantity": (.28, .47)}); q = p.rows[2].figures["quantity"]; assert crowded(q, list(p.rows[2].figures.values()))
    assert rings([p]) == 1; assert .65 < q.box.x0 < .70 and .80 < q.box.x1 < .85 and abs(q.box.y0 - .3) < 1e-9 and not crowded(q, list(p.rows[2].figures.values()))


def test_two_figures_that_share_one_box_each_get_their_own_cell():
    p = book(GOOD, GOOD, {"length": (.28, .50), "breadth": (.28, .50), "depth": (.38, .40), "quantity": (.70, .80)}); assert rings([p]) == 2
    a, b = p.rows[2].figures["length"].box, p.rows[2].figures["breadth"].box; assert a.x1 <= b.x0 + 1e-9


def test_accepted_figures_and_figures_with_a_place_of_their_own_stay():
    p = book(GOOD, GOOD, {"length": (.30, .36), "breadth": (.40, .46), "quantity": (.28, .47, State.ACCEPT)}, {"length": (.31, .35)}); before = [f.box for r in p.rows for f in r.figures.values()]
    assert rings([p]) == 0 and before == [f.box for r in p.rows for f in r.figures.values()]


def test_without_two_rows_to_learn_from_nothing_is_made_up():
    p = book(GOOD, {"length": (.30, .36), "breadth": (.40, .46), "quantity": (.28, .47)}); assert rings([p]) == 0


def test_the_ring_follows_the_slope_of_the_writing():
    p = book(GOOD, GOOD, GOOD, {**GOOD, "quantity": (.28, .47)})
    for r in p.rows[:3]: q = r.figures["quantity"]; q.box = q.box.model_copy(update={"y0": q.box.y0 - .03, "y1": q.box.y1 - .03})      # this column stands a little higher than the sizes
    assert rings([p]) == 1; q = p.rows[3].figures["quantity"].box; assert abs(q.y0 - .37) < 1e-9 and abs(q.y1 - .41) < 1e-9


def test_a_row_nothing_of_which_was_found_keeps_its_wide_ring():
    p = book(GOOD, GOOD, {"length": (.28, .82), "breadth": (.28, .82), "quantity": (.28, .82)}); assert rings([p]) == 0
