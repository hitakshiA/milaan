"""For the people who make Milaan: writes weights.lock, the version and the hash of every file that fetch.py downloads. Run it after a model was published anew, look at the difference, then test.
usage: python deploy/lock_weights.py [repo ...]      without names every repo is asked; with names the others stay as they are. HF_TOKEN helps with gated repos"""
import fnmatch, json, os, sys, urllib.request
from pathlib import Path

LOCK = Path(__file__).parent / "weights.lock"; old = json.loads(LOCK.read_text()) if LOCK.exists() else {"repos": {}}
READERS = {"full": "hitakshiA/Milaan-Reader-7B", "fp8": "hitakshiA/Milaan-Reader-7B-FP8", "4bit": "hitakshiA/Milaan-Reader-7B-W4A16", "published": "bharatgenai/Patram1.5-7B"}
CHANGE, FINDER, INDIAN = "hitakshiA/Milaan-Reader-7B-LoRA", "hitakshiA/Milaan-Finder", "bharatgenai/Param2-Embedding-1.4B"; SEARCH = ["nvidia/Nemotron-3.5-Embed-1B-BF16", "nvidia/Nemotron-3.5-Rerank-1B-BF16"]
FIXED = {"bharatgenai/Patram1.5-7B": "02bef1fe7f87ee19288aacca852a7314567e3d96", INDIAN: "cba1c07aa46a054f97e8a9292e73f54c6a769f16", SEARCH[0]: "ab4d88a", SEARCH[1]: "d92998e"}      # the versions we tested
NEED = ["*.safetensors", "*.json", "*.py", "*.jinja", "*.txt", "LICENSE*", "NOTICE*", "vllm_patch/*"]; ONLY = {CHANGE: ["adapter_config.json", "adapter_model.safetensors"], FINDER: ["finder.pth"]}


def ask(repo):
    r = urllib.request.Request(f"https://huggingface.co/api/models/{repo}/revision/{FIXED.get(repo, 'main')}?blobs=true", headers={"Authorization": f"Bearer {os.environ['HF_TOKEN']}"} if os.environ.get("HF_TOKEN") else {})
    d = json.load(urllib.request.urlopen(r, timeout=60)); files = {}
    for s in sorted(d["siblings"], key=lambda s: s["rfilename"]):
        if any(fnmatch.fnmatch(s["rfilename"], p) for p in ONLY.get(repo, NEED)): files[s["rfilename"]] = [s["size"], f"sha256:{s['lfs']['sha256']}" if s.get("lfs") else f"git:{s['blobId']}"]
    assert files, f"{repo}: no files"; return {"revision": d["sha"], "files": files}


names = sys.argv[1:]; repos = {}
for repo in [*READERS.values(), CHANGE, FINDER, *SEARCH, INDIAN]:
    repos[repo] = old["repos"][repo] if names and repo not in names and repo in old["repos"] else ask(repo); r = repos[repo]
    print(f"{repo}  {r['revision'][:12]}  {len(r['files'])} files  {sum(s for s, _ in r['files'].values()) / 1e9:.2f} GB" + ("" if old["repos"].get(repo) == r else "  new"))
LOCK.write_text(json.dumps({"readers": READERS, "change": CHANGE, "finder": FINDER, "search": SEARCH, "indian": INDIAN, "repos": repos}, indent=1) + "\n")
