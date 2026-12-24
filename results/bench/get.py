"""Gets the public test sets, each at the version we measured on. usage: python results/bench/get.py cord|ohr|lang|all       into MILAAN_BENCH (default ~/.cache/milaan-bench)
None of them was used for training.
  cord   CORD v2, 1,000 photographed till receipts                     CC BY 4.0    2.3 GB
  ohr    OHR-Bench v2, 8,561 pages of 7 kinds with 7,695 questions     CC BY 4.0    3 GB and more
  lang   Sarvam Indic OCR Bench (Apache 2.0), Hindi business papers by Hyperbots (CC BY 4.0)"""
import os, sys, urllib.request
from pathlib import Path
from huggingface_hub import hf_hub_download, snapshot_download

ROOT = Path(os.environ.get("MILAAN_BENCH") or Path.home() / ".cache/milaan-bench"); want = set(sys.argv[1:]) or {"all"}


def whole(repo: str, version: str, to: Path, **k) -> Path: return Path(snapshot_download(repo, repo_type="dataset", revision=version, local_dir=to, **k))


if want & {"cord", "all"}:
    d = whole("naver-clova-ix/cord-v2", "7f0115a4b758a71d6473b8d085751692da2fef98", ROOT / "cord/get", allow_patterns="data/*.parquet")
    for f in (d / "data").glob("*.parquet"): (ROOT / "cord" / f.name).exists() or (ROOT / "cord" / f.name).symlink_to(f)
if want & {"ohr", "all"}:
    whole("opendatalab/OHR-Bench", "7f833e3eda9a571a9ea545a8f6d476fa1685033d", ROOT / "ohr", allow_patterns=["OHR-Bench_v2.parquet", "pdfs.zip"])
    q = ROOT / "ohr/qas_v2.json"; q.exists() or q.write_bytes(urllib.request.urlopen("https://raw.githubusercontent.com/opendatalab/OHR-Bench/main/data/qas_v2.json", timeout=120).read())
if want & {"lang", "all"}:
    whole("sarvamai/indic-ocr-bench", "84ce7ce447456a92bcbf25f3c0a55d6a5a44a24b", ROOT / "lang/sarvam"); whole("hyperbots-inc/synthetic-hindi-business-documents", "2b6ebeeda4f3ebbb45041b11923c404d3719bbb5", ROOT / "lang/hyper")
print("ready in", ROOT)
