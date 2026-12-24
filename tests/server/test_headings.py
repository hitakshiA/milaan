from types import SimpleNamespace as N
from milaan.build.rows import _named

KNOWN = {"2": ["Plain cement concrete 1:4:8 in bed of drain"], "7": ["Ductile iron pipe class K9, 150 mm dia, supply"], "8": ["Laying and jointing ductile iron pipe 150 mm dia"], "3": ["Reinforced cement concrete M20 in drain walls"]}
line = lambda **W: N(boxes=[[N(looks=[{"view": k, "text": t} for k, t in W.items()])]], roles=["description"])


def test_the_words_decide_between_readings_of_the_number():
    s, n, why = _named(line(words="Item 2 : DI pipe K9 150 mm, Market Lane", words2="Item 7 : DI pipe 150 mm, Market Lane", strip="item 3 : DI pipe 150 mm", page="item 2 : DI pipe class 150 mm"), 0, KNOWN)
    assert n == "7" and "agreement" in why and [l["text"] for l in s.looks] == ["2", "7", "3", "2"]


def test_a_number_nobody_read_is_never_put_in():
    _, n, why = _named(line(words="Item 2 : DI pipe K9 150 mm", page="Item 2 : DI pipe 150 mm"), 0, KNOWN)
    assert n == "2" and why == ""                             # the words say 7, but no look read a 7: a question for a person


def test_words_that_fit_two_of_the_numbers_read_decide_nothing():
    _, n, why = _named(line(words="Item 7 : DI pipe 150 mm", page="Item 8 : DI pipe 150 mm", strip="Item 8 : DI pipe 150 mm"), 0, KNOWN)
    assert n == "8" and why == ""


def test_no_words_no_proof():
    assert _named(line(words="Item 7", page="Item 7"), 0, KNOWN)[1:] == ("7", "")
    assert _named(line(words="Market Lane"), 0, KNOWN) is None
