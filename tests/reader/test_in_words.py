"""Rates written in words, the ways offices really write them."""
from decimal import Decimal as D
import pytest
from milaan.build.spoken import in_words


@pytest.mark.parametrize("t, v", [
    ("Rupees One Hundred Eighty Two and Thirty Two Paisas Only", "182.32"), ("Rupees Nine Hundred Fifty Two and Ninety Four Paise only", "952.94"), ("Six Paise Sixty Eight", "6.68"), ("FourtyFive Paise SixtyThree", "45.63"),
    ("Five Thousand Seven Hundred Eighty Paise Ninety Two", "5780.92"), ("Rupees One Thousand Six Hundred only", "1600"), ("Fourty nine Rupees eighty seven paise", "49.87"), ("Seven Thousand Seventy", "7070"),
])
def test_said(t, v): assert in_words(t) == D(v)


@pytest.mark.parametrize("t", ["Two bidders are there", "one", "Rupees 45 only", "", "Rate in words", "Providing two coats of paint"])
def test_no_figure(t): assert in_words(t) is None
