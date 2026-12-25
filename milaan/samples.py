"""Sample files a person can open with one click: samples/samples.json names them, samples/fetch.py gets the ones we may not hand out ourselves.
A saved reading is what Patram saw on every page of one file, kept under the file's own hash, so the same file always finds it and a changed file never does."""
from __future__ import annotations
import gzip, hashlib, json
from pathlib import Path

SAMPLES = Path(__file__).resolve().parent.parent / "samples"


def listed(folder: Path = SAMPLES) -> list[dict]:
    """The samples with what is on this machine: `ready` is false while papers are missing."""
    f = folder / "samples.json"; out = json.loads(f.read_text()) if f.exists() else []
    for s in out:
        for x in s["files"]:
            x["at"] = (folder / x["path"]).resolve()
        s["ready"] = all(x["at"].exists() for x in s["files"])
    return out


def papers(id: str, folder: Path = SAMPLES) -> tuple[dict, list[tuple[str, bytes]]] | None:
    s = next((s for s in listed(folder) if s["id"] == id and s["ready"]), None); return (s, [(x["name"], x["at"].read_bytes()) for x in s["files"]]) if s else None


def sha(data: bytes) -> str: return hashlib.sha256(data).hexdigest()


def keep(data: bytes, pages: list[dict], name: str, folder: Path = SAMPLES) -> Path:
    """pages: [{number, turn, of, part, id, reads, hide}]. The page's name in that run is taken out, because it is another one in every project."""
    f = folder / "readings" / f"{sha(data)[:32]}.json.gz"; f.parent.mkdir(parents=True, exist_ok=True); T = [{"number": p["number"], "turn": p["turn"], **{k: p[k] for k in ("of", "part") if k in p}, **({"hide": p["hide"]} if p.get("hide") else {}), "reads": json.loads(json.dumps(p["reads"], ensure_ascii=False).replace(p["id"], "@page"))} for p in pages]
    f.write_bytes(gzip.compress(json.dumps({"file": name, "pages": T}, ensure_ascii=False, separators=(",", ":")).encode(), 9, mtime=0)); return f


def saved(key: str, folder: Path = SAMPLES) -> dict | None:
    f = folder / "readings" / f"{key[:32]}.json.gz"; return json.loads(gzip.decompress(f.read_bytes())) if f.exists() else None


def veil(page, boxes: list[list[float]]) -> None:
    """Blurs names, addresses and signatures of real people on a page and on its original. `boxes` are fractions of the straightened page."""
    import cv2
    turn = next((m["by"] for m in page.marks if m.get("kind") == "turned"), 0); T = {90: cv2.ROTATE_90_CLOCKWISE, 180: cv2.ROTATE_180, 270: cv2.ROTATE_90_COUNTERCLOCKWISE}

    def blur(im, more: float = 0.):
        h, w = im.shape[:2]
        for x0, y0, x1, y1 in boxes:
            a, b, c, d = (int(max(0, min(1, v)) * n) for v, n in ((x0 - more, w), (y0 - more, h), (x1 + more, w), (y1 + more, h))); q = im[b:d, a:c]
            if q.size:                                     # a few big blocks first, so that no blur can be turned back into letters
                im[b:d, a:c] = cv2.GaussianBlur(cv2.resize(cv2.resize(q, (max(2, q.shape[1] // 60), max(1, q.shape[0] // 60)), interpolation=cv2.INTER_AREA), (q.shape[1], q.shape[0]), interpolation=cv2.INTER_LINEAR), (0, 0), 6)
        return im
    new = blur(cv2.imread(page.image_url)); cv2.imwrite(page.image_url, new, [cv2.IMWRITE_JPEG_QUALITY, 94]); old = cv2.imread(page.original_url); old = cv2.rotate(old, T[turn]) if turn else old
    same = not any(m.get("kind") in ("part", "levelled") for m in page.marks) and abs(old.shape[1] / old.shape[0] - new.shape[1] / new.shape[0]) < .01 * new.shape[1] / new.shape[0]
    cv2.imwrite(page.original_url, cv2.rotate(blur(old, .006), T[360 - turn]) if same and turn else blur(old, .006) if same else new, [cv2.IMWRITE_JPEG_QUALITY, 92])      # another shape: the places do not fit, so the straight page stands in
