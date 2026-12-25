"""The same readings have to give the same bill on every run. Python gives texts another order in every process (PYTHONHASHSEED), and that once moved two figures of the school file: a sum of decimals ran over a set of column names, and its last digit decided which line a reading belongs to."""
import json, os, subprocess, sys
from pathlib import Path

import pytest

ROOT = Path(__file__).parents[2]
WORK = """
import sys; sys.path[:0] = ["tests", "."]
from pathlib import Path
import score_samples as S
S.hash = lambda n: int.from_bytes(n.encode()[-6:], "big")      # the page numbers of the test do not matter, they only have to be the same twice
r = S.one(sys.argv[1], False, Path(sys.argv[2])); (Path(sys.argv[2]) / "money.json").write_text(__import__("json").dumps([r[1], r[2]]))
"""


@pytest.mark.parametrize("sample", ["school"])
def test_the_order_of_texts_in_memory_changes_nothing(sample, tmp_path):
    runs = []
    for seed in ("0", "1"):
        (d := tmp_path / seed).mkdir(); runs.append((d, subprocess.Popen([sys.executable, "-c", WORK, sample, str(d)], cwd=ROOT, env={**os.environ, "PYTHONHASHSEED": seed}, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)))
    for d, p in runs: assert p.wait(600) == 0, p.stderr.read().decode()[-2000:]
    a, b = (json.loads((d / f"{sample}.build.json").read_text()) for d, _ in runs); assert a == b
    assert (runs[0][0] / "money.json").read_text() == (runs[1][0] / "money.json").read_text()
