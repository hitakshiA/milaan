"""A page whose reading went round in circles is asked for once more, a little smaller. The second reading counts only when it comes to its end."""
import numpy as np
import pytest
from milaan.reader.look import Look
from milaan.reader.page import Reading


class Told:
    """A reader that gives the answers it was told to give and remembers how large the pictures were."""
    def __init__(self, *answers: tuple[str, str]): self.answers = list(answers); self.sizes: list[int] = []

    def many(self, jobs):
        self.sizes += [max(j.im.shape[:2]) for j in jobs]; return [Look(t, finish=f) for t, f in (self.answers.pop(0) for _ in jobs)]


@pytest.mark.parametrize("answers, text, sizes", [
    ([("whole", "stop")], "whole", [1900]),                                      # read to the end: nothing more is asked
    ([("half", "loop"), ("whole", "stop")], "whole", [1900, 1600]),
    ([("half", "loop"), ("other half", "loop")], "half", [1900, 1600]),          # an empty form loops at every size: the first one stays
    ([("half", "loop"), ("", "error")], "half", [1900, 1600]),
    ([("long", "length")], "long", [1900]),
])
def test_second_try(answers, text, sizes):
    p = Told(*answers); l = Reading("p", np.full((2200, 3000, 3), 255, np.uint8), p).whole()
    assert l.text == text and p.sizes == sizes
