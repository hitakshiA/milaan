"""The rules, run on the made-up papers as if every figure had been read right, must give the answer key to the paisa."""
import json
from decimal import Decimal
from pathlib import Path

import pytest

from milaan import rules
from milaan.types import Paper

DEMO = Path(__file__).parent.parent / "demo"
PERFECT = json.loads((DEMO / "perfect.json").read_text())["projects"]
KEY = json.loads((DEMO / "key" / "key.json").read_text())["totals"]


@pytest.mark.parametrize("project", PERFECT, ids=lambda p: p["id"])
def test_money_matches_the_key(project):
    papers = [Paper.model_validate({**p, "project_id": project["id"]}) for p in project["papers"]]
    got = rules.money(rules.check(project["pack"], papers))
    got = got if isinstance(got, dict) else got.model_dump() if hasattr(got, "model_dump") else vars(got)
    for name in ("claimed", "payable", "held", "waiting"):
        assert Decimal(str(got[name])) == Decimal(KEY[project["id"]][name]), name
