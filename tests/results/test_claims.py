"""The texts have to say what was counted (results/claims.py)."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parents[2] / "results"))
import claims

N = {"a.right": 585, "a.all": 1000, "a.range": [.462, .7], "a.rupees": 1901288, "a.less": -.023}


def test_numbers_are_written_as_the_texts_write_them():
    say = lambda x, how: claims.said(claims.value(x, N), how)
    assert [say("a.right / a.all", "p1"), say("a.range#1", "p0"), say("a.rupees", "inr"), say("a.less", "s1"), say("a.all - a.right", "n"), say("a.rupees", "lakh1"), say("low(a.right / a.all)", "p1")] == ["58.5", "70", "19,01,288", "-2.3", "415", "19.0", "55.4"]
    assert claims.said(999, "inr") == "999" and claims.said(.125, "p0") == "13" and claims.said(1659, "n") == "1,659" and claims.said(143901975, "inr") == "14,39,01,975"


def test_a_sentence_with_an_old_number_is_found_and_repaired(tmp_path):
    f = tmp_path / "text.md"; f.write_text("We read **60.1 %** right,\nof 1,000 figures. Nothing else changed: 60.1.\n"); P = [(f, "read **{a.right / a.all:p1} %** right, of {a.all:n} figures")]
    assert len(claims.check(N=N, P=P)) == 1 and "60.1 -> 58.5" in claims.check(N=N, P=P)[0]
    claims.check(True, N, P); assert f.read_text() == "We read **58.5 %** right,\nof 1,000 figures. Nothing else changed: 60.1.\n" and not claims.check(N=N, P=P)


def test_a_sentence_that_is_gone_is_said(tmp_path):
    f = tmp_path / "text.md"; f.write_text("Nothing here.\n"); assert "not in the text" in claims.check(N=N, P=[(f, "read {a.all:n} right")])[0]


def test_every_text_says_what_was_counted():
    assert not (bad := claims.check()), "\n".join(bad)
