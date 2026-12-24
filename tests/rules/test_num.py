from decimal import Decimal as D
from fractions import Fraction as Fr
import pytest
from hypothesis import given, strategies as st
from milaan.rules.num import cut_off, dec, half_up, parse, parse_date, rounds_to, rupees


@pytest.mark.parametrize("x,p,up,cut", [("2.675", 2, "2.68", "2.67"), ("1.005", 2, "1.01", "1.00"), ("0.5984", 2, "0.60", "0.59"), ("-2.675", 2, "-2.68", "-2.67"), ("0.005", 2, "0.01", "0.00"),
                                        ("1234.5", 0, "1235", "1234"), ("0.1249999", 3, "0.125", "0.124"), ("7", 2, "7.00", "7.00")])
def test_rounding_is_exact(x, p, up, cut):
    assert half_up(D(x), p) == D(up) and cut_off(D(x), p) == D(cut)


@given(st.integers(-10**9, 10**9), st.integers(0, 6), st.integers(0, 3))
def test_rounding_properties(n, scale, p):
    x = D(n).scaleb(-scale)
    step = D(1).scaleb(-p)
    assert abs(half_up(x, p) - x) * 2 <= step
    assert abs(cut_off(x, p)) <= abs(x) and abs(x) - abs(cut_off(x, p)) < step


def test_a_third_is_not_lost():
    assert half_up(Fr(1, 3) * 3) == 1 and half_up(Fr(2, 3)) == D("0.67") and cut_off(Fr(2, 3)) == D("0.66")


def test_both_ways_of_rounding_are_fine_but_not_a_third_way():
    assert rounds_to(D("0.5984"), D("0.60")) and rounds_to(D("0.5984"), D("0.59")) and not rounds_to(D("0.5984"), D("0.61"))
    assert not rounds_to(D("6.48"), D("6.5"), 2)     # one decimal is not enough care for money


@pytest.mark.parametrize("text,value", [("1,20,500.00", "120500"), ("1x4", 4), ("1 x 4", 4), ("(0.55+0.65)/2", "0.6"), ("Rs. 4,900/-", 4900), ("12.50 cum", "12.5"), ("0.070", "0.07"), ("Nil", 0), ("43 nos", 43), ("2×3", 6), ("-5.5", "-5.5"), ("7.5%", "7.5")])
def test_reads_what_clerks_write(text, value):
    assert parse(text) == Fr(D(value))


@pytest.mark.parametrize("text", ["", None, "-", "12 45", "approve", "1.2.3", "5x", "(3+4", "4/0", "__import__('os')", "B-77", "12.11.2026"])
def test_does_not_guess(text):
    assert parse(text) is None


def test_rupees_and_dates():
    assert rupees(D("3902124")) == "Rs 39,02,124" and rupees(D("463319.62")) == "Rs 4,63,319.62" and rupees(D(420)) == "Rs 420" and rupees(D("-1500.5")) == "-Rs 1,500.50"
    assert parse_date("12.11.2026") == parse_date("12/11/26") == parse_date("12 Nov 2026") == parse_date("2026-11-12") == parse_date("12th November, 2026")
    assert parse_date("31.02.2026") is None and parse_date("soon") is None
    assert dec(Fr(1, 8)) == D("0.125")
