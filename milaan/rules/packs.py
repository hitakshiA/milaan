"""The kinds of bill. Each has one folder beside this file and registers one Pack. Everything else asks the Pack."""
from __future__ import annotations
from collections.abc import Callable, Iterable
from dataclasses import dataclass, replace
from decimal import Decimal
from ..types import Paper, PaperKind
from .base import RULES, Papers, Rule
from .judge import num, read

SUMS = ("amount_vs_quantity_rate", "bill_adds_up")      # the same in every trade: quantity times rate is the amount, and the amounts add up to the total
Proved = tuple[Decimal | None, Decimal | None]


@dataclass(frozen=True)
class Pack:
    name: str                                    # saved bills carry it, so it never changes
    papers: tuple[PaperKind, ...]                # what belongs in the file, in the order of the checklist. The first one is the bill
    view: Callable[..., Papers]                  # joins each line of the bill to the papers behind it
    stages: tuple[str, ...]                      # its rules are the ones registered for these stages. The sums come with every pack
    proved: Callable[..., Proved]                # (view, line, findings) -> the quantity and the rate that the papers prove for one line
    items: bool = False                          # its lines stand for items of an agreement, so a person can say which item a line is

    def rules(self) -> list[Rule]:
        own = [r for r in RULES if r.stage in self.stages]
        return own + [replace(r, stage=self.stages[0], needs=self.papers[:1]) for r in RULES if r.name in SUMS and r not in own]


PACKS: dict[str, Pack] = {}


def add(pack: Pack) -> Pack:
    assert pack.name not in PACKS, pack.name
    PACKS[pack.name] = pack
    return pack


def pack_of(papers: Iterable[Paper]) -> Pack:
    """The pack whose bill is in the file. Without a bill the first one."""
    kinds = {p.kind for p in papers}
    return next((p for p in PACKS.values() if p.papers[0] in kinds), next(iter(PACKS.values())))


def proven(op, s) -> Decimal | None:
    """The proved value of one figure as it is written, 24835.20 and not 24835.2. None while it is open."""
    r = read(op, s)
    if not r.proven:
        return None
    v = num(r.options[0][0])
    return op.fig.value if op.fig and op.fig.value == v else v
