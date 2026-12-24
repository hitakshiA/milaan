"""Every number a customer may want to change. Private builders follow the contract, so nothing here is fixed in a rule."""
from __future__ import annotations
from dataclasses import dataclass
from decimal import Decimal


@dataclass(frozen=True)
class Settings:
    # small differences
    money_limit: Decimal = Decimal(50)          # a difference worth this many rupees or less is a note
    qty_step: Decimal = Decimal("0.01")         # one step of rounding in a measurement
    total_step: Decimal = Decimal(1)            # a bill total may be rounded to the rupee
    notes_limit: Decimal = Decimal(500)         # many notes on one line that add up to more than this become a hold
    # open figures
    likely_p: float = 0.01                      # a candidate below this is not a likely reading
    likely_mass: float = 0.95                   # the likely readings must cover this much before we say "no reading changes the result"
    max_combos: int = 2000                      # more combinations of open figures than this: always ask
    page_question_rows: int = 3                 # one page question instead of this many single ones
    # contract
    quantity_limit_percent: Decimal = Decimal(0)   # allowed above the agreement quantity when the agreement says nothing
    # materials and tests, by kind of item
    invoice_needed: tuple[str, ...] = ("pipe", "steel")       # no invoice in the file: cannot check
    invoice_noted: tuple[str, ...] = ("valve",)               # no invoice in the file: only a note
    test_needed: tuple[str, ...] = ("concrete", "pipe", "steel")
    # test check at site (CPWD SOP 5/24)
    assistant_engineer_percent: Decimal = Decimal(50)
    engineer_in_charge_percent: Decimal = Decimal(10)
    riskiest_share: Decimal = Decimal(60)       # of each officer's target, this part goes to the riskiest rows, the rest is drawn at random


DEFAULT = Settings()
