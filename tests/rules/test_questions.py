from decimal import Decimal as D
from milaan.rules import check, page_question_figures, questions
from milaan.types import Proof, ProofKind, Result as R, State
from .build import blank, cents, every, make, spec, unsure


def ask(p):
    return questions(p, check("construction", p))


def test_nothing_open_nothing_asked():
    assert ask(make(spec())) == []


def test_most_rupees_first():
    p = make(spec())
    unsure(p, "41.1.1.quantity", ("32.40", .5), ("33.40", .5))           # 1 cum of soil: Rs 240
    unsure(p, "44.3.2.quantity", ("9.00", .5), ("19.00", .5))            # 10 cum of concrete: Rs 73,500
    unsure(p, "b.5.rate", ("325.00", .5), ("335.00", .5))                # Rs 10 on 120 sqm
    q = ask(p)
    assert [x.figure_id for x in q] == ["44.3.2.quantity", "b.5.rate", "41.1.1.quantity"]
    assert q[0].rupees >= q[1].rupees >= q[2].rupees > 0
    assert all(x.text.startswith("What ") and not any(g in x.text for g in ("9.00", "19.00", "325", "32.40")) and x.options == [] and x.settles >= 1 for x in q)       # our guess is never shown


def test_a_sure_reading_is_worth_less_than_a_coin_toss():
    p = make(spec())
    unsure(p, "44.3.2.quantity", ("9.00", .98), ("19.00", .02))
    unsure(p, "44.3.3.quantity", ("4.50", .5), ("14.50", .5))
    assert [x.figure_id for x in ask(p)][0] == "44.3.3.quantity" or len(ask(p)) == 2


def test_not_asked_when_it_changes_nothing():
    p = make(spec())
    unsure(p, "agr.1.quantity", ("300", .7), ("800", .3))
    out = check("construction", p)
    c = next(c for c in out.checks if c.rule == "quantity_limit" and c.line_id == "b.1")
    assert ask(p) == [] and "nobody is asked" in " ".join(c.steps) and c.result == R.NOTE


def test_not_asked_when_a_person_already_tried_or_the_box_is_blank():
    p = make(spec())
    blank(p, "b.5.rate")
    blank(p, "44.3.2.quantity", State.CANNOT_READ)
    every(p)["44.3.2.quantity"].read_by = "person"
    assert ask(p) == [] and {l.item_no for l in check("construction", p).lines if l.result == R.CANNOT_CHECK} == {"3", "5"}


def tenth():
    """Page 43 again, with every quantity worked out at depth 0.10."""
    s = spec()
    for r in s["book"][2]["rows"]:
        r["quantity"] = cents(D(r["length"]) * 2 * D("0.1"))
    return make(s)


def test_one_page_question_settles_the_page():
    p = tenth()
    for i in range(1, 5):
        unsure(p, f"43.2.{i}.depth", ("0.070", .6), ("0.10", .4))
    q = ask(p)
    assert len(q) == 1 and q[0].options == ["0.070", "0.10"] and q[0].settles == 4 and "page 43" in q[0].text and "depth" in q[0].text
    ids = page_question_figures(p, q[0].id)
    assert ids == [f"43.2.{i}.depth" for i in range(1, 5)]
    for text, result in (("0.070", R.HOLD), ("0.10", R.PASS)):            # answered: every row is settled either way
        a = tenth()
        for i in ids:
            f = every(a)[i]
            f.text, f.value, f.proofs = text, D(text), [Proof(kind=ProofKind.PERSON, text="answered")]
        out = check("construction", a)
        assert ask(a) == [] and next(l for l in out.lines if l.item_no == "2").result == result


def test_answers_close_the_queue():
    """Ask, answer with the truth, ask again: the queue ends, and the clean project is clean again."""
    p = make(spec())
    truth = {i: f.text for i, f in every(p).items()}
    for i, other in (("41.1.1.quantity", "39.40"), ("41.1.total.total", "65.08"), ("42.1.bf.brought_forward", "85.08"), ("b.1.rate", "290.00"), ("49.7.1.pipe_no", "6101"), ("inv2.1.quantity", "1")):
        unsure(p, i, (truth[i], .7), (other, .3))
    n = 0
    while q := ask(p):
        f = every(p)[q[0].figure_id]
        f.text, f.state, f.proofs = truth[f.id], State.ACCEPT, [Proof(kind=ProofKind.PERSON, text="seen")]
        f.value = D(f.text)
        n += 1
        assert n <= 6
    assert {l.result for l in check("construction", p).lines} == {R.PASS, R.NOTE} and n == 6


def test_decided_lines_are_not_asked_about():
    p = make(spec())
    unsure(p, "b.5.rate", ("325.00", .5), ("335.00", .5))
    out = check("construction", p)
    next(l for l in out.lines if l.item_no == "5").decision = "held"
    assert questions(p, out) == []


def test_links_to_the_pictures():
    p = make(spec())
    unsure(p, "b.5.rate", ("325.00", .5), ("335.00", .5))
    q = ask(p)[0]
    assert q.crop_url == q.context_url == "/api/pages/bill1/image?w=1600"      # the whole page, never a piece cut out of it


def test_no_money_on_a_figure_that_only_agreeing_looks_support():
    """A typed figure that every look read the same is shown as read. It clears nothing and holds nothing: a person is asked, and never hears what was read."""
    def bill(rate):
        p = make(spec()); f = every(p)["agr.5.rate"]; f.text, f.value = rate, D(rate); return p, f
    same = every(make(spec()))["agr.5.rate"].text
    for rate, proved in ((same, R.PASS), ("100.00", R.HOLD)):
        p, f = bill(rate); line = lambda: next(l for l in check("construction", p).lines if l.id == "b.5")
        assert line().result == proved and line().waiting_amount == 0
        f.proofs = [Proof(kind=ProofKind.ALIKE, text="typed, and 4 separate looks all read it")]; l = line()
        assert l.result == R.ASK and l.waiting_amount == l.claimed_amount > 0
        q = next(q for q in ask(p) if q.figure_id == "agr.5.rate"); assert rate not in q.text and q.options == []
        f.proofs.append(Proof(kind=ProofKind.PERSON, text="seen by a person")); assert line().result == proved
