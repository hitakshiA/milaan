"""Downloads every weight the product runs. Each has a fixed version, so two machines run the same thing. What is there already is kept.
Runs in the helpers image: see gpu.sh. HF_TOKEN must belong to somebody who has accepted BharatGen's terms on the page of Patram 1.5."""
import os, shutil, sys
from pathlib import Path
from huggingface_hub import hf_hub_download, snapshot_download
from huggingface_hub.errors import GatedRepoError, RepositoryNotFoundError

W = Path(sys.argv[1]); token = os.environ.get("HF_TOKEN") or None; OURS = os.environ.get("MILAAN_TUNING", "hitakshiA/milaan-mb-reader-7b-lora"); ROUND = os.environ.get("MILAAN_TUNING_ROUND", "r4")
BASE = ("bharatgenai/Patram1.5-7B", "02bef1fe7f87ee19288aacca852a7314567e3d96")
SEARCH = [("nvidia/Nemotron-3.5-Embed-1B-BF16", "ab4d88a"), ("nvidia/Nemotron-3.5-Rerank-1B-BF16", "d92998e")]


def get(what, work):
    print(what, flush=True)
    try: return work()
    except GatedRepoError: sys.exit(f"{what}: Hugging Face does not let you in yet. Open https://huggingface.co/{what}, accept the terms there, and set HF_TOKEN to a token of the same account.")
    except RepositoryNotFoundError: sys.exit(f"{what}: not found, or private to somebody else.")


if not list((W / "base").glob("*.safetensors")) and not (W / "patram/config.json").exists():
    get(BASE[0], lambda: snapshot_download(BASE[0], revision=BASE[1], local_dir=W / "base", token=token))
if not (W / "adapter/adapter_model.safetensors").exists():
    (W / "adapter").mkdir(parents=True, exist_ok=True)
    for f in ("adapter_config.json", "adapter_model.safetensors"): shutil.copy(get(OURS, lambda: hf_hub_download(OURS, f"{ROUND}/{f}", token=token, cache_dir=W / ".cache")), W / "adapter" / f)
if not (W / "finder.pth").exists():
    shutil.copy(get(OURS, lambda: hf_hub_download(OURS, "finder/finder.pth", token=token, cache_dir=W / ".cache")), W / "finder.pth")
for repo, version in SEARCH:
    if not (W / "search" / repo.split("/")[1] / "config.json").exists():
        get(repo, lambda: snapshot_download(repo, revision=version, local_dir=W / "search" / repo.split("/")[1], token=token))
shutil.rmtree(W / ".cache", ignore_errors=True); print("all weights are here")
