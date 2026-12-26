"""Downloads every model the product runs and checks every file. weights.lock says which version and which files, so two machines run the same thing. What is there and right is kept.
usage: fetch.py FOLDER [--check]      --check downloads nothing and only looks whether each file is still the one it should be. Runs in the helpers image: see ../milaan.sh
No account is needed. HF_TOKEN, a token of somebody who has accepted BharatGen's terms on Hugging Face, is needed for:
  Param2-Embedding-1.4B, the second search model. Without it the search still runs, but is weak in Gujarati, Kannada, Malayalam, Punjabi and Odia
  MILAAN_READER=published, BharatGen's own Patram 1.5 without our tuning
  MILAAN_READER=both, our reader and the published one side by side
  MILAAN_READER=build, which takes the same and our change to it, and joins the two on this machine instead of downloading the result"""
import hashlib, json, os, shutil, sys
from pathlib import Path
from huggingface_hub import hf_hub_download
from huggingface_hub.errors import GatedRepoError, HfHubHTTPError, RepositoryNotFoundError

W, ONLY_LOOK = Path(sys.argv[1]), "--check" in sys.argv; token = os.environ.get("HF_TOKEN") or None; READER = os.environ.get("MILAAN_READER", "full")
LOCK = json.loads((Path(__file__).parent / "weights.lock").read_text()); READERS = LOCK["readers"]; SEEN = W / "checked.json"; seen = json.loads(SEEN.read_text()) if SEEN.exists() else {}


def right(path, size, name):
    """Is this the file the lock names? Large files take seconds to read, so a file that was right and has not been touched since is not read again."""
    if not path.exists() or path.stat().st_size != size: return False
    s = path.stat(); mark = [name, s.st_size, s.st_mtime_ns]; key = str(path.relative_to(W))
    if seen.get(key) == mark and not ONLY_LOOK: return True
    kind, want = name.split(":"); h = hashlib.sha256() if kind == "sha256" else hashlib.sha1(b"blob %d\0" % size)
    with path.open("rb") as f:
        while part := f.read(1 << 22): h.update(part)
    if h.hexdigest() != want: return False
    seen[key] = mark; SEEN.write_text(json.dumps(seen, indent=0)); return True


def folder(repo, to, must=True):
    r = LOCK["repos"][repo]; todo = [(n, *f) for n, f in r["files"].items() if not right(to / n, *f)]
    if not todo: print(f"{repo}: here, {len(r['files'])} files right", flush=True); return True
    if ONLY_LOOK and not must and not to.exists(): print(f"{repo}: not installed, Milaan works without it. With it, search is good in Gujarati, Kannada, Malayalam, Punjabi and Odia too. It needs HF_TOKEN, see docs/SETUP.md", flush=True); return True
    if ONLY_LOOK: print(f"{repo}: {len(todo)} of {len(r['files'])} files are missing or changed: {', '.join(n for n, *_ in todo[:4])}", flush=True); return not must
    print(f"{repo}: {len(todo)} files, {sum(s for _, s, _ in todo) / 1e9:.1f} GB", flush=True)
    for n, size, name in todo:
        for again in (False, True):
            try: hf_hub_download(repo, n, revision=r["revision"], token=token, local_dir=to, force_download=again)
            except GatedRepoError:
                said = f"{repo}: Hugging Face does not let you in yet. Open https://huggingface.co/{repo}, accept the terms there, and set HF_TOKEN to a token of the same account."
                if must: sys.exit(said)
                print(said + " Going on without it.", flush=True); shutil.rmtree(to, ignore_errors=True); return False
            except RepositoryNotFoundError: sys.exit(f"{repo}: not found, or private to somebody else.")
            except (HfHubHTTPError, OSError) as e: sys.exit(f"{repo}/{n}: {str(e).splitlines()[0]}\nWhat has arrived is kept. Run the same command again to go on.")
            if right(to / n, size, name): break
        else: sys.exit(f"{repo}/{n}: arrived twice and is not the file that weights.lock names. Nothing was started with it.")
    shutil.rmtree(to / ".cache", ignore_errors=True); return True


if READER not in (*READERS, "both", "build"): sys.exit(f"MILAAN_READER={READER}: it is one of {', '.join([*READERS, 'both', 'build'])}")
BOTH = READER == "both"; READER = "published" if BOTH else READER                                          # with both, the published one lies in patram/ and reads first, ours lies in patram2/: the order that was measured
mark = W / "reader"; was = (mark.read_text().strip() if mark.exists() else "").replace("both ", "published ", 1); P = W / "patram"; now = f"{READER} {LOCK['repos'][READERS.get(READER, LOCK['change'])]['revision'][:12]}"
if not ONLY_LOOK and P.exists() and READER != "build":                                                      # is another size in the place of the reader? It steps aside, so changing back is quick
    here = LOCK["repos"][READERS[READER]]["files"]["config.json"]
    if (was and was.split()[0] != READER) or (not was and not right(P / "config.json", *here)):
        aside = W / f"kept-{was.split()[0] if was else 'before'}"; shutil.rmtree(aside, ignore_errors=True); P.rename(aside); print(f"the reader that was here is now in {aside.name}. Delete it if the disk gets full", flush=True)
        if (W / f"kept-{READER}").exists(): (W / f"kept-{READER}").rename(P)
fine = True
if READER == "build":
    if not (P / "tuned").exists(): fine = folder(READERS["published"], W / "base") and folder(LOCK["change"], W / "adapter")
else: fine = folder(READERS[READER], P)
if BOTH: fine &= folder(READERS["full"], W / "patram2"); now = f"both {now.split()[1]} {LOCK['repos'][READERS['full']]['revision'][:12]}"
fine &= folder(LOCK["finder"], W)
for repo in LOCK["search"]: fine &= folder(repo, W / "search" / repo.split("/")[1])
folder(LOCK["indian"], W / "search" / LOCK["indian"].split("/")[1], must=False)
if ONLY_LOOK: sys.exit(0 if fine else 1)
if not mark.exists() or mark.read_text().strip() != now: mark.write_text(now + "\n")                                                                 # newer than weights.json: then the names of what runs are written again
shutil.rmtree(W / ".cache", ignore_errors=True); print("the models are here")
