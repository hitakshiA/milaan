from milaan.build.sort import number_pages

one = lambda *N: [[] if n is None else [n] for n in N]


def test_page_numbers_that_were_cut_off_or_missing():
    assert number_pages(one(41, 42, 43, 44, 45, 46, 47, 48, 49, None, 51, 5)) == [41, 42, 43, 44, 45, 46, 47, 48, 49, 50, 51, 52]
    assert number_pages(one(41, None, 43)) == [41, 42, 43]
    assert number_pages(one(1, 2, 3, None, 5)) == [1, 2, 3, 4, 5]


def test_another_reading_completes_the_row():
    assert number_pages([[7], [8], [1, 9]]) == [7, 8, 9]
    assert number_pages([[1, 9], [8], [7]]) == [9, 8, 7]


def test_no_guess_when_it_does_not_fit():
    for read in ((7, 8, None), (41, 42, 43, 900), (41, 42, 42, None), (None, None), (41, 42, 43, 44, 7, 49), (3, 9)):
        assert number_pages(one(*read)) == list(read)
