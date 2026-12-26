"""Decides one comparison when some of its figures are open.

A rule gives the figures it needs and one small sum. The judge runs that sum for every likely reading:
- all figures proved: pass, note or hold, whatever the sum says
- a paper missing or a box blank: cannot check
- open, and a likely reading changes the result: ask
- open, but every likely reading passes: the result stands, never better than a note, and nobody is asked
- open, and every likely reading holds: ask all the same. Money is held only on figures that are proved
"""
from __future__ import annotations
from collections.abc import Callable
from dataclasses import dataclass
from decimal import Decimal
from fractions import Fraction
from functools import cached_property
from itertools import product
from ..links import id_set, norm_id, proved
from ..types import Figure, ProofKind, Result, State
from .num import dec, parse, parse_date
from .settings import Settings

ZERO = Decimal(0)


@dataclass(frozen=True)
class Op:
    """One figure a rule uses. `fig` None means it isn't there; `missing` says why in plain words."""
    fig: Figure | None
    role: str                      # "length, row 3 of page 44"
    kind: str = "num"              # num, id, ids, date, text
    missing: str | None = None
    paper: str | None = None
    fixed: object = None           # a value that is not read from paper (a setting, a count)
    here: bool = False             # nothing is missing from the file: the papers are there and a person can say what belongs together


@dataclass(frozen=True)
class Reading:
    options: tuple[tuple[object, float], ...] = ()
    proven: bool = False
    loose: bool = False            # readings outside the list are possible
    blocked: str | None = None

    @property
    def rest(self) -> float:
        """Chance that the truth is not in the list. Never zero for an open figure."""
        return 0.0 if self.proven else max(.02, 1 - sum(p for _, p in self.options))


def value_of(text: str | None, value: Decimal | None, kind: str) -> tuple[object, bool]:
    """(value, does the text agree with it)"""
    if kind == "num":
        t = parse(text)
        if t is None:
            return (Fraction(value) if value is not None else None), True
        if value is not None and t != Fraction(value):
            close = any(c in (text or "") for c in "+/x×*") and abs(t - Fraction(value)) <= Fraction(1, 100)
            return t, close
        return t, True
    text = text if text is not None else (str(value) if value is not None else None)
    if text is None:
        return None, True
    if kind == "id":
        return norm_id(text) or None, True
    if kind == "ids":
        return id_set(text) or None, True
    if kind == "date":
        return parse_date(text), True
    return " ".join(text.lower().split()) or None, True


def read(op: Op, s: Settings) -> Reading:
    f = op.fig
    if op.fixed is not None:
        return Reading(((op.fixed, 1.0),), proven=True)
    if f is None:
        return Reading(blocked=op.missing or f"{op.role} is not on the papers")
    if f.state == State.PAPER_MISSING:
        return Reading(blocked=op.missing or f"the paper with {op.role} is not in the file")
    if f.state == State.BLANK:
        return Reading(blocked=f"the box for {op.role} is blank")
    if f.state == State.CANNOT_READ and (f.read_by == "person" or any(p.kind == ProofKind.PERSON for p in f.proofs)):
        return Reading(blocked=f"a person could not read {op.role}")
    best, agrees = value_of(f.text, f.value, op.kind)
    if proved(f) and best is not None and agrees:
        return Reading(((best, 1.0),), proven=True)
    if f.state == State.ACCEPT:           # no proof but agreeing looks, or its text and value differ
        return Reading(((best, .5),) if best is not None else (), loose=True)
    seen: dict[object, float] = {}
    for c in f.candidates:
        v, _ = value_of(c.text, None, op.kind)
        if v is not None and c.p >= s.likely_p:
            seen[v] = seen.get(v, 0.0) + c.p
    mass = sum(seen.values())
    if mass > 1:
        seen = {v: p / mass for v, p in seen.items()}
    if not seen and best is not None:
        seen = {best: .5}
    options = tuple(sorted(seen.items(), key=lambda x: (-x[1], str(x[0]))))
    # A list with one reading only says the model was sure. That proves nothing.
    return Reading(options, loose=f.state == State.CANNOT_READ or len(options) < 2 or mass < s.likely_mass)


@dataclass(frozen=True)
class Effect:
    """What one set of readings gives. Positive = the bill claims too much."""
    qty: Decimal = ZERO
    money: Decimal | None = ZERO   # None: there is a difference but no rate to price it
    tiny: bool = False
    rows: tuple[tuple[str, Decimal], ...] = ()      # per book row, so the same row is never charged twice
    real: bool = False             # something is there even without money: a note at least

    def kind(self, s: Settings) -> str:
        if self.money is None:
            return "note" if self.tiny or self.qty < 0 else "hold"
        if self.qty == 0 and self.money == 0:
            return "note" if self.real else "pass"
        return "note" if self.tiny or self.money <= s.money_limit else "hold"


class Cannot(Exception):
    """Raised by a rule's sum when a paper that should be there is not."""


class _Unknown(Exception):
    pass


class Values:
    """The readings for one try. Remembers which figures the sum really used."""

    def __init__(self, now: dict[str, object], blocked: dict[str, str], used: set[str], wanted: set[str]):
        self.now, self.blocked, self.used, self.wanted = now, blocked, used, wanted

    def __getitem__(self, name: str):
        self.used.add(name)
        if name in self.blocked:
            raise Cannot(self.blocked[name])
        if self.now.get(name) is None:
            self.wanted.add(name)
            raise _Unknown(name)
        return self.now[name]

    def maybe(self, name: str):
        """None when the figure is not there. Only for figures the sum can do without."""
        return None if name in self.blocked or name not in self.now else self[name]


@dataclass
class Verdict:
    result: Result
    effect: Effect                 # the one to act on: the smallest hold when figures are open
    used: list[str]                # names of the figures used
    open: list[str]                # open figures that could change the result
    idle: list[str]                # open figures that can't
    blocked: str | None = None
    risk: float = 0.0              # rupees that hang on the open figures
    values: dict[str, object] | None = None         # best readings, for the steps
    firm: bool = False             # every likely reading holds; only the proof is missing


@dataclass
class Judge:
    ops: dict[str, Op]
    sum: Callable[[Values], Effect]
    s: Settings
    stake: Decimal = ZERO          # rupees at stake when a figure can't be read at all
    links: tuple[str, ...] = ()    # names in ops that only join two papers; unproved, they always lead to ask
    optional: tuple[str, ...] = () # names the sum can do without (it reads them with maybe)

    @cached_property
    def reads(self) -> dict[str, Reading]:
        return {n: read(o, self.s) for n, o in self.ops.items()}

    @cached_property
    def now(self) -> Verdict:
        return self.run()

    def run(self, fix: dict[str, object] | None = None) -> Verdict:
        reads = dict(self.reads)
        for n, v in (fix or {}).items():
            reads[n] = Reading(((v, 1.0),), proven=True)
        blocked = {n: r.blocked for n, r in reads.items() if r.blocked}
        unproven = [n for n, r in reads.items() if not r.proven and not r.blocked]
        base = {n: (r.options[0][0] if r.options else None) for n, r in reads.items() if not r.blocked}
        used: set[str] = set(self.links) & set(self.ops)
        wanted: set[str] = set()
        for n in self.ops:         # a missing paper or a blank box: no answer to a question can help
            if n in blocked and n not in self.optional:
                return Verdict(Result.CANNOT_CHECK, Effect(), [m for m in self.ops if m not in blocked or m == n], [], unproven, blocked[n], values=base)

        def attempt(values: dict[str, object]) -> tuple[str, Effect | str | None]:
            try:
                e = self.sum(Values(values, blocked, used, wanted))
                return e.kind(self.s), e
            except Cannot as c:
                return "cannot", str(c)
            except _Unknown:
                return "unknown", None

        # Find the figures this sum really uses, then try all their likely readings together.
        first = attempt(base)
        while True:
            live = [n for n in unproven if n in used]
            size = 1
            for n in live:
                size *= max(1, len(reads[n].options))
            wide = size > self.s.max_combos
            if wide:                # too many to try together: move one at a time, and always ask
                tries = [(base, first)]
                for n in live:
                    tries += [({**base, n: v}, attempt({**base, n: v})) for v, _ in reads[n].options[1:]]
            else:
                tries = []
                for combo in product(*[[v for v, _ in reads[n].options] or [None] for n in live]):
                    now = {**base, **dict(zip(live, combo))}
                    tries.append((now, attempt(now)))
            if [n for n in unproven if n in used] == live:
                break

        kinds = {k for _, (k, _) in tries}
        effects = [e for _, (_, e) in tries if isinstance(e, Effect)]
        order = [n for n in self.ops if n in used]
        if kinds == {"cannot"} or not live and kinds == {"unknown"}:
            return Verdict(Result.CANNOT_CHECK, Effect(), order, [], live, first[1] if isinstance(first[1], str) else None, values=base)
        if not live:
            kind, e = tries[0][1]
            return Verdict(Result(kind), e, order, [], [], values=base)

        loose = [n for n in live if reads[n].loose]
        linked = [n for n in live if n in self.links]
        worth = [float(e.money or 0) for e in effects] or [0.0]
        risk = max(worth) - min(worth) + float(self.stake) * sum(reads[n].rest for n in loose)
        if "unknown" in kinds:
            risk = max(risk, float(self.stake))

        def moves(n: str) -> bool:
            """Does another reading of this one figure change the result, or the money by more than the limit?"""
            groups: dict[tuple, list] = {}
            for now, out in tries:
                key = () if wide else tuple(str(now[m]) for m in live if m != n)
                if not wide or all(now[m] == base[m] for m in live if m != n):
                    groups.setdefault(key, []).append(out)
            for g in groups.values():
                money = [e.money or ZERO for k, e in g if isinstance(e, Effect) and k != "pass"] + [ZERO for k, _ in g if k == "pass"]
                if len({"fine" if k in ("pass", "note") else k for k, _ in g}) > 1 or (money and max(money) - min(money) > self.s.money_limit):
                    return True
            return False

        matter = [n for n in live if n in loose or n in linked or moves(n)]
        idle = [n for n in live if n not in matter]
        least = min(effects, key=lambda e: (e.money if e.money is not None else ZERO), default=Effect())
        if loose or linked or wide or kinds & {"cannot", "unknown"}:
            return Verdict(Result.ASK, least, order, matter or live, [n for n in idle if matter], risk=risk, values=base)
        if kinds <= {"pass", "note"}:
            return Verdict(Result.NOTE, max(effects, key=lambda e: e.money or ZERO), order, [], live, values=base)
        if kinds == {"hold"}:       # every likely reading holds. But a figure in the wrong place has no right reading at all, so a person looks before money is held
            return Verdict(Result.ASK, least, order, live, [], risk=max(risk, float(least.money or self.stake)), values=base, firm=True)
        return Verdict(Result.ASK, least, order, matter or live, idle if matter else [], risk=risk, values=base)

    def gain(self, name: str) -> tuple[float, float]:
        """(rupees expected to be settled by one answer, open figures expected to be settled by it)"""
        now = self.now
        if name not in now.open:
            return 0.0, 0.0
        r = self.reads[name]
        if not r.options:
            return now.risk / len(now.open), 1.0
        whole = sum(p for _, p in r.options)
        after = settled = 0.0
        for v, p in r.options:
            then = self.run({name: v})
            after += p / whole * then.risk
            settled += p / whole * (len(now.open) - len(then.open))
        return max(0.0, now.risk - after), max(1.0, settled)


def num(v: object) -> Decimal:
    return dec(v)  # type: ignore[arg-type]
