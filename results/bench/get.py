"""Gets the public test sets, each at the version we measured on. usage: python results/bench/get.py cord|ohr|lang|weather|all       into MILAAN_BENCH (default ~/.cache/milaan-bench)
None of these pages was used for training. Of the weather books, 308 other pages were (results/raw/weather/split.json).
  cord   CORD v2, 1,000 photographed till receipts                     CC BY 4.0    2.3 GB
  ohr    OHR-Bench v2, 8,561 pages of 7 kinds with 7,695 questions     CC BY 4.0    3 GB and more
  lang   Sarvam Indic OCR Bench (Apache 2.0), Hindi business papers by Hyperbots (CC BY 4.0)
  weather  UoS Data Rescue, handwritten weather books 1874 to 1964     CC BY 4.0    1.3 GB"""
import hashlib, os, shutil, sys, urllib.request, zipfile
from pathlib import Path
from huggingface_hub import hf_hub_download, snapshot_download

ROOT = Path(os.environ.get("MILAAN_BENCH") or Path.home() / ".cache/milaan-bench"); want = set(sys.argv[1:]) or {"all"}


def whole(repo: str, version: str, to: Path, **k) -> Path: return Path(snapshot_download(repo, repo_type="dataset", revision=version, local_dir=to, **k))


if want & {"cord", "all"}:
    d = whole("naver-clova-ix/cord-v2", "7f0115a4b758a71d6473b8d085751692da2fef98", ROOT / "cord/get", allow_patterns="data/*.parquet")
    for f in (d / "data").glob("*.parquet"): (ROOT / "cord" / f.name).exists() or (ROOT / "cord" / f.name).symlink_to(f)
if want & {"ohr", "all"}:
    whole("opendatalab/OHR-Bench", "7f833e3eda9a571a9ea545a8f6d476fa1685033d", ROOT / "ohr", allow_patterns=["OHR-Bench_v2.parquet", "pdfs.zip"])
    q = ROOT / "ohr/qas_v2.json"; Q = q.read_bytes() if q.exists() else urllib.request.urlopen("https://raw.githubusercontent.com/opendatalab/OHR-Bench/798dd3db7c27bb07019ff6b3661abd37cedae145/data/qas_v2.json", timeout=120).read()
    if hashlib.sha256(Q).hexdigest() != "2446db28741fa9f392067ee7aae7f3b05e0d85c584069a50ddd5b1b5bc783f58": sys.exit("The questions of OHR-Bench are not the ones we measured on. Nothing was read.")
    q.write_bytes(Q)
if want & {"lang", "all"}:
    whole("sarvamai/indic-ocr-bench", "84ce7ce447456a92bcbf25f3c0a55d6a5a44a24b", ROOT / "lang/sarvam"); whole("hyperbots-inc/synthetic-hindi-business-documents", "2b6ebeeda4f3ebbb45041b11923c404d3719bbb5", ROOT / "lang/hyper")
if want & {"weather", "all"} and not (ROOT / "weather/Images").exists():
    z = ROOT / "weather/get.zip"; z.parent.mkdir(parents=True, exist_ok=True); h = hashlib.sha256()
    with urllib.request.urlopen("https://zenodo.org/api/records/15730546/files/UoS_Data_Rescue.zip/content", timeout=300) as r, z.open("wb") as f:
        while part := r.read(1 << 22): f.write(part); h.update(part)
    if h.hexdigest() != "11ba404b26ea4dc00d6014504b2d98c5229111f63ec247e14974e7becff74fa1": sys.exit("The weather books arrived changed. Nothing was unpacked.")
    zipfile.ZipFile(z).extract("UoS_Data_Rescue/Images.zip", ROOT / "weather"); inner = ROOT / "weather/UoS_Data_Rescue/Images.zip"; zipfile.ZipFile(inner).extractall(ROOT / "weather/open"); one = next((ROOT / "weather/open").rglob("*.jpg")).parent; one.rename(ROOT / "weather/Images"); z.unlink(); shutil.rmtree(ROOT / "weather/UoS_Data_Rescue"); shutil.rmtree(ROOT / "weather/open", ignore_errors=True)
print("ready in", ROOT)
