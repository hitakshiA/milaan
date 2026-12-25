"""Which measurements should an engineer check at site?

The Assistant Engineer checks at least half of the measurements by rupee value; the Engineer-in-Charge checks a tenth, picked without looking at the
other list (CPWD SOP 5/24; percentages are settings). Part of each list is the riskiest rows, the rest is drawn at random, because only a random draw
can find a mistake nobody suspects. It guides the site visit. It proves nothing about the work.
"""
from __future__ import annotations
import hashlib
import math
from decimal import Decimal
from fractions import Fraction
from pydantic import BaseModel
from ..engine import CheckOut
from ..types import Paper, Result
from .base import Papers, qty_value
from .judge import ZERO
from .num import half_up
from .settings import DEFAULT, Settings


class SitePick(BaseModel):
    row_id: str
    paper_id: str
    page_id: str
    where: str                     # "row 3, page 44"
    item_no: str
    description: str
    value: Decimal                 # rupees
    why: str                       # "risk: ..." or "random"


class SiteList(BaseModel):
    officer: str                   # assistant_engineer, engineer_in_charge
    percent_wanted: Decimal
    percent_covered: Decimal
    value_covered: Decimal
    picks: list[SitePick] = []


class SitePlan(BaseModel):
    value: Decimal                 # rupee value of all measurements that could be priced
    lists: list[SiteList] = []
    not_priced: list[str] = []     # rows whose figures are still open; they are not in the percentages
    text: str = "This plan says where to look. It does not say the work was done."


def _chance(seed: str, officer: str, row: str) -> float:
    n = int.from_bytes(hashlib.sha256(f"{seed}|{officer}|{row}".encode()).digest()[:8], "big")
    return (n + 1) / (2 ** 64 + 1)


def plan_site_checks(papers: list[Paper], out: CheckOut, seed: str = "milaan", settings: Settings = DEFAULT) -> SitePlan:
    ctx = Papers(papers, settings)
    trouble: dict[str, tuple[int, str]] = {}
    weight = {Result.HOLD: 3, Result.ASK: 2, Result.CANNOT_CHECK: 2, Result.NOTE: 1}
    of_figure = {x.id: r.id for p in ctx.all for r in p.rows for x in r.figures.values()}
    for c in out.checks:
        if c.stage in ("measurement", "materials") and c.result in weight:
            narrow = 1 if len(c.figures) <= 12 else 0           # a finding about one row says more than one about a whole page
            for row in dict.fromkeys(of_figure[x] for x in c.figures if x in of_figure):
                score = weight[c.result] + narrow
                if score > trouble.get(row, (0, ""))[0]:
                    trouble[row] = (score, c.title)
    rows: dict[str, SitePick] = {}
    risk: dict[str, float] = {}
    lost: list[str] = []
    for line in ctx.lines:
        for s in line.segs:
            for r in s.rows:
                worth = qty_value(ctx, line, r)
                if worth is None:
                    lost.append(r.id)
                    continue
                if r.id in rows:       # one row measured for two items
                    rows[r.id].value += worth
                    continue
                score, why = trouble.get(r.id, (0, "high value"))
                rows[r.id] = SitePick(row_id=r.id, paper_id=s.paper.id, page_id=s.page_id, where=ctx.where(r), item_no=line.row.item_no or "", description=r.description, value=worth, why=why)
                risk[r.id] = 1 + 2 * score
    total = sum((p.value for p in rows.values()), ZERO)
    plan = SitePlan(value=total, not_priced=sorted(set(lost)))
    for officer, percent in (("assistant_engineer", settings.assistant_engineer_percent), ("engineer_in_charge", settings.engineer_in_charge_percent)):
        want, got = total * percent / 100, ZERO
        picks: list[SitePick] = []
        first = sorted(rows, key=lambda i: (-float(rows[i].value) * risk[i], i))
        for i in first:
            if got >= want * settings.riskiest_share / 100:
                break
            picks.append(rows[i].model_copy(update={"why": f"risk: {rows[i].why[:1].lower() + rows[i].why[1:]}"}))
            got += rows[i].value
        # The rest by chance, in proportion to rupees. The draw depends on the officer, so the two lists don't follow each other.
        have = {p.row_id for p in picks}
        pool = sorted((i for i in rows if i not in have and rows[i].value > 0), key=lambda i: (-math.log(_chance(seed, officer, i)) / float(rows[i].value), i))
        for i in pool:
            if got >= want and any(p.why == "random" for p in picks):
                break
            picks.append(rows[i].model_copy(update={"why": "random"}))
            got += rows[i].value
        plan.lists.append(SiteList(officer=officer, percent_wanted=percent, percent_covered=half_up(Fraction(got) * 100 / Fraction(total)) if total else ZERO, value_covered=got, picks=picks))
    return plan
