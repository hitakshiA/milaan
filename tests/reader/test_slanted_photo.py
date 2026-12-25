"""A page of a book photographed at a slant of 31 to 42 degrees was left slanted, and nothing on it was read (jobs 001-20-000002 and 002-17-000018 of the third city test)."""
import cv2, numpy as np, pytest
from milaan.reader.flat import flatten, lean, levelled


def form(diagonal: bool = False) -> np.ndarray:
    im = np.full((1000, 740, 3), (225, 235, 232), np.uint8)
    for y in range(120, 940, 40): cv2.line(im, (40, y), (700, y), (90, 90, 90), 1)
    for x in (40, 100, 380, 460, 540, 620, 700): cv2.line(im, (x, 120), (x, 920), (90, 90, 90), 1)
    for i, y in enumerate(range(148, 920, 40)): cv2.putText(im, f"{i + 1}   Earth work     {3.1 * i + 2:.2f}  {241 * i + 88}", (52, y), cv2.FONT_HERSHEY_SIMPLEX, .7, (120, 40, 20), 2)
    if diagonal: cv2.line(im, (60, 900), (690, 160), (110, 40, 20), 5)
    return im


def on_a_table(page: np.ndarray, a: float) -> np.ndarray:
    """The page, turned by `a` degrees, on a table top with a grain."""
    h, w = page.shape[:2]; n = 1500; wood = np.random.default_rng(3).normal(70, 12, (n, n, 3)).clip(0, 255).astype(np.uint8); M = cv2.getRotationMatrix2D((w / 2, h / 2), a, 1); M[:, 2] += ((n - w) / 2, (n - h) / 2)
    m = cv2.warpAffine(np.ones((h, w), np.uint8), M, (n, n))[..., None]; return np.where(m > 0, cv2.warpAffine(page, M, (n, n)), wood)


@pytest.mark.parametrize("a", [-41.8, -31.6, -20., 12., 27., 40.])
def test_a_slanted_page_is_turned_level(a):
    im = on_a_table(form(), a); t, clear = lean(im); assert abs(t + a) < 1.2 and clear > 1.35
    f = flatten(levelled(im, t)); assert f.how == "lines" and len(f.H) > 12 and len(f.V) > 4 and f.left < 1.5


@pytest.mark.parametrize("a", [0., 3., -5.])
def test_a_page_that_is_nearly_level_is_left_to_the_flattening(a): assert lean(on_a_table(form(), a))[0] == 0


def test_a_stroke_across_the_page_is_not_a_slant(): assert lean(form(diagonal=True))[0] == 0


def test_nothing_is_cut_off_when_the_picture_is_turned():
    im = form(); out = levelled(im, 40.); assert out.shape[0] > 1000 and out.shape[1] > 1000 and abs(float((out < 120).any(2).sum()) / float((im < 120).any(2).sum()) - 1) < .2
