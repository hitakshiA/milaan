"""Names the weights a machine runs, so that every result can say which ones made it. usage: name_weights.py folder [note]
The folder holds patram/, finder.pth and search/, and patram2/ when the note is "both". Writes folder/weights.json: for each part its files' joined SHA-256, its size, and what it says about itself."""
import hashlib, json, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
KEEP = {".safetensors", ".json", ".pth", ".py", ".jinja", ".txt"}


def sha(p: Path) -> str:
    with open(p, "rb") as f: return hashlib.file_digest(f, "sha256").hexdigest()


def part(p: Path) -> dict | None:
    if not p.exists(): return None
    F = sorted(x for x in ([p] if p.is_file() else p.rglob("*")) if x.is_file() and x.suffix in KEEP and ".cache" not in x.parts)
    with ThreadPoolExecutor(6) as ex: H = list(ex.map(sha, F))
    told = p / "tuned"; return {"sha256": hashlib.sha256("".join(H).encode()).hexdigest(), "files": len(F), "bytes": sum(x.stat().st_size for x in F), **({"tuned": told.read_text().strip()} if told.is_file() else {})}


if __name__ == "__main__":
    D = Path(sys.argv[1]); out = {"patram": part(D / "patram"), "patram_2": part(D / "patram2") if sys.argv[2:3] == ["both"] else None, "finder": part(D / "finder.pth"), **{f"search/{x.name}": part(x) for x in sorted((D / "search").glob("*")) if x.is_dir()}, "note": " ".join(sys.argv[2:])}
    (D / "weights.json").write_text(json.dumps({k: v for k, v in out.items() if v}, indent=1)); print((D / "weights.json").read_text())
