"""Photos that are the sheets of one paper.

A scanner makes one file with many pages; a phone or a camera makes one file per page: IMG_0021, IMG_0022, "Picture 020", "Picture 021", "bill (1)", "bill (2)". Names that differ only in a number that runs on are the sheets of one pile, in that order. This says nothing about what the sheets are: two papers photographed one after the other lie in one pile, as they would in one scan."""
from __future__ import annotations
import re
from collections import Counter, defaultdict
from .view import View

NAME = re.compile(r"^(.*?)(\d{1,6})\)?$")


def file_of(v: View) -> str:
    return v.page.id.rsplit("-", 1)[0]


def _said(name: str) -> tuple[str, int] | None:
    m = NAME.match(re.sub(r"\.[A-Za-z]{2,5}$", "", name.strip())); return (re.sub(r"[\W_]+", " ", m[1]).strip().lower(), int(m[2])) if m else None


def piles(views: list[View]) -> list[View]:
    """Gives every page its pile (`sheaf`) and its place in it (`nth`), and puts the photos of one pile behind each other."""
    n = Counter(file_of(v) for v in views); by: dict[str, dict[int, list[View]]] = defaultdict(lambda: defaultdict(list)); move: dict[int, list[View]] = {}; done: set[int] = set()
    for v in views:
        v.sheaf, v.nth = file_of(v), v.page.number
        if n[v.sheaf] == 1 and (s := _said(v.page.file_name)):
            by[s[0]][s[1]].append(v)
    for L in by.values():
        run: list[View] = []; last = None
        for k in [*sorted(k for k in L if len(L[k]) == 1), None]:      # the same name twice says nothing about the order
            if run and (k is None or k != last + 1):
                if len(run) > 1:
                    first = min(run, key=views.index); move[id(first)] = run; done |= {id(v) for v in run}
                    for i, v in enumerate(run):
                        v.sheaf, v.nth = file_of(run[0]), i + 1
                run = []
            if k is not None:
                run.append(L[k][0]); last = k
    out: list[View] = []
    for v in views:
        out += move[id(v)] if id(v) in move else [] if id(v) in done else [v]
    return out
