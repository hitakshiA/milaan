"""Two different copies of Patram read every page: what one has proved is kept, what they disagree about goes to a person."""
from decimal import Decimal

import pytest
from milaan.build import assemble
from milaan.build.two import APART, join, told
from milaan.engine import PageReads, PersonAnswer
from milaan.patram_engine import PatramEngine
from milaan.types import Box, ClerkSlip, Figure, Page, Paper, Proof, ProofKind, Row, State


def fig(row, field, text, x, y, proved=False, **k):
    return Figure(id=f"{row}.{field}", field=field, text=text, value=Decimal(text) if text else None, box=Box(page_id="p", x0=x, y0=y, x1=x + .08, y1=y + .02), state=State.ACCEPT if proved else State.REVIEW, proofs=[Proof(kind=ProofKind.ROW_PRODUCT, text="proved")] if proved else [], **k)


def row(i, y, proved=False, kind="measurement", **F):
    id = f"p.t0r{i}"; return Row(id=id, paper_id="p.p", page_id="p", order=i, kind=kind, figures={n: fig(id, n, t, .1 + .1 * k, y, proved) for k, (n, t) in enumerate(F.items())})


def paper(*rows): return Paper(id="p.p", project_id="j", kind="measurement_book", title="Book", page_ids=["p"], page_numbers=["1"], fields={}, rows=list(rows))


def test_the_same_figure_is_accepted_as_soon_as_one_reader_proved_it():
    A, B = paper(row(1, .1, length="2.00", breadth="3.00")), paper(row(1, .1, True, length="2.00", breadth="3.00"))
    for one, two in ((A, B), (B, A)):
        F = join([one], [two])[0].rows[0].figures; assert all(f.state == State.ACCEPT and f.proofs and f.blocker is None for f in F.values())


def test_neither_proved_it_so_agreeing_is_not_enough():
    F = join([paper(row(1, .1, length="2.00"))], [paper(row(1, .1, length="2.00"))])[0].rows[0].figures; assert F["length"].state == State.REVIEW and not F["length"].proofs


@pytest.mark.parametrize("first,second", [(True, False), (False, True), (True, True), (False, False)])
def test_two_different_figures_open_the_place_whatever_was_proved(first, second):
    f = join([paper(row(1, .1, first, length="2.00", breadth="3.00"))], [paper(row(1, .1, second, length="2.60", breadth="3.00"))])[0].rows[0].figures["length"]
    assert f.state == State.REVIEW and f.blocker == APART and not f.proofs and {"2.00", "2.60"} <= {c.text for c in f.candidates}


def test_a_figure_only_one_reader_saw_stays_as_it_was():
    A, B = paper(row(1, .1, True, length="2.00")), paper(row(1, .1, True, length="2.00", breadth="3.00"))
    for one, two in ((A, B), (B, A)):
        r = join([one], [two])[0].rows[0]; assert r.figures["breadth"].value == 3 and r.figures["breadth"].state == State.ACCEPT and r.figures["breadth"].id in ("p.t0r1.breadth", "p.s0r1.breadth")


def test_what_a_person_typed_is_never_changed():
    A = paper(row(1, .1, length="2.00")); A.rows[0].figures["length"].read_by = "person"; A.rows[0].figures["length"].state = State.ACCEPT
    f = join([A], [paper(row(1, .1, True, length="2.60"))])[0].rows[0].figures["length"]; assert f.value == 2 and f.state == State.ACCEPT and f.read_by == "person"


def test_a_row_only_the_second_reader_saw_comes_in_at_its_place():
    A, B = paper(row(1, .1, length="1.00"), row(2, .3, length="3.00")), paper(row(1, .1, length="1.00"), row(2, .2, length="2.00"), row(3, .3, length="3.00"))
    R = join([A], [B])[0].rows; assert [r.figures["length"].value for r in R] == [1, 2, 3] and [r.order for r in R] == [1, 2, 3] and len({r.id for r in R}) == 3 and all(f.id.startswith(r.id) for r in R for f in r.figures.values())


def test_a_second_reading_of_the_same_place_is_no_new_row():
    A, B = paper(row(1, .1, length="1.00", breadth="1.00"), row(2, .3, length="3.00", breadth="1.00")), paper(row(1, .1, length="1.00"), row(2, .102, length="7.00"), row(3, .3, length="3.00")); assert len(join([A], [B])[0].rows) == 2


def test_a_clerks_mistake_needs_certain_figures():
    A = paper(row(1, .1, True, length="2.00", quantity="5.00")); A.rows[0].slip = ClerkSlip.PRODUCT_WRONG
    assert join([A], [paper(row(1, .1, True, length="2.60", quantity="5.00"))])[0].rows[0].slip == ClerkSlip.NONE
    assert join([A], [paper(row(1, .1, True, length="2.00", quantity="5.00"))])[0].rows[0].slip == A.rows[0].slip


def test_the_second_look_is_marked_and_kept_away_from_the_rest(monkeypatch):
    import milaan.reader.page as P
    monkeypatch.setenv("MILAAN_PATRAM", "http://one"); monkeypatch.setenv("MILAAN_PATRAM_2", "http://two"); monkeypatch.delenv("MILAAN_HELPERS", raising=False); monkeypatch.setattr("cv2.imread", lambda f: object()); monkeypatch.setattr("milaan.reader.look.wait_for", lambda urls: None); seen = []
    class Reading:
        def __init__(self, page_id, im, patram, finder): self.urls = patram.urls; seen.append(patram.key)
        def run(self): return [{"by": "patram", "kind": "page", "text": self.urls[0]}]
    monkeypatch.setattr(P, "Reading", Reading); E = PatramEngine(); R = E.read(Page(id="p", paper_id=None, number=1, original_url="a", image_url="a", width=10, height=10)).reads
    assert [r.get("copy") for r in R] == [None, 2] and len(set(seen)) == 2      # the saved answers of one copy are never given out as the other's
    two = E.release()["step_ids"]["read"]; monkeypatch.delenv("MILAAN_PATRAM_2"); assert PatramEngine().release()["step_ids"]["read"] != two


def test_only_the_marked_looks_make_a_second_reader(monkeypatch):
    import milaan.build.papers as M
    got = []; monkeypatch.setattr(M, "_papers", lambda project, pages, R, answers: got.append({k: [x["n"] for x in v] for k, v in R.items()}) or [])
    page = Page(id="p", paper_id=None, number=1, original_url="a", image_url="a", width=10, height=10)
    assemble("j", "construction", [page], [PageReads(page_id="p", release="", reads=[{"n": 1}, {"n": 2}])], []); assert got == [{"p": [1, 2]}]; got.clear()
    assemble("j", "construction", [page], [PageReads(page_id="p", release="", reads=[{"n": 1}, {"n": 2, "copy": 2}])], []); assert got == [{"p": [1]}, {"p": [2]}]


def test_the_reader_that_saw_more_of_a_page_gives_its_lines():
    A, B = paper(row(1, .1, length="1.00")), paper(row(1, .1, length="1.00"), row(2, .2, length="2.00"), row(3, .3, length="3.00"))
    assert [r.id for r in join([A], [B])[0].rows] == ["p.s0r1", "p.s0r2", "p.s0r3"] and [r.id for r in join([B], [A])[0].rows] == ["p.t0r1", "p.t0r2", "p.t0r3"]


def test_an_answer_goes_to_the_reader_whose_row_it_names():
    a = lambda i: PersonAnswer(figure_id=i, text="1", who="x", at="2026-12-25T00:00:00Z"); L = [a("p.t0r3.length"), a("p.s0r3.length"), a("p.f.date"), a("p.kind")]
    assert [x.figure_id for x in told(L, False)] == ["p.t0r3.length", "p.f.date", "p.kind"] and [x.figure_id for x in told(L, True)] == ["p.t0r3.length", "p.f.date", "p.kind"]
    assert told([a("p.t0r3.length")], True) == [] and told([a("p.s0r3.length")], False) == []


def test_a_persons_answer_wins_from_either_side():
    for side in (0, 1):
        L = [paper(row(1, .1, length="2.00")), paper(row(1, .1, True, length="2.60"))]; f = L[side].rows[0].figures["length"]; f.read_by = "person"; f.state = State.ACCEPT; f.value = Decimal("2.40"); f.text = "2.40"
        g = join(*[[x] for x in L])[0].rows[0].figures["length"]; assert g.text == "2.40" and g.read_by == "person" and g.state == State.ACCEPT


def test_a_proof_points_at_figures_that_are_still_there():
    A, B = paper(row(1, .1, length="2.00", breadth="3.00")), paper(row(1, .1, True, length="2.00", breadth="3.00")); B.rows[0].figures["length"].proofs[0].figures = ["p.t0r1.breadth"]
    P = join([A], [B])[0]; there = {f.id for r in P.rows for f in r.figures.values()}; assert P.rows[0].figures["length"].proofs[0].figures == ["p.t0r1.breadth"] and "p.t0r1.breadth" in there


def test_an_installation_with_two_readers_starts_and_watches_both():
    from milaan.settings import Settings
    s = Settings.from_env({"MILAAN_PATRAM": "http://one", "MILAAN_PATRAM_2": "http://two", "MILAAN_ENGINE": "milaan.patram_engine:PatramEngine"}); assert s.model_urls == ["http://one", "http://two"]
    assert Settings.from_env({"MILAAN_PATRAM": "http://one", "MILAAN_PATRAM_2": ""}).model_urls == ["http://one"]      # what compose passes on when there is only one


def test_the_reader_that_proved_a_total_says_which_total_it_is():
    """School bill, item 15: 281.93 stands before the deductions. The reader that could not prove it had called it the net quantity."""
    T = lambda basis, words, proved: row(1, .1, proved, "part_total", total="281.93").model_copy(update={"basis": basis, "description": words}); good, bad = T("gross", "Total", True), T("net", "Net quantity", False)
    for one, two in ((good, bad), (bad, good)):
        r = join([paper(one)], [paper(two)])[0].rows[0]; assert (r.basis, r.description) == ("gross", "Total") and r.figures["total"].state == State.ACCEPT
    r = join([paper(bad)], [paper(T(None, "Quantity", True))])[0].rows[0]; assert r.basis == "net"
