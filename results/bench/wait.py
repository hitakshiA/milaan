"""How long one person waits for one answer: one page at a time, nothing else on the card. Three questions to the same page: read all of it, one short question, one cut-out figure.
usage: wait.py PAGES OUT.json name=URL ...      PAGES: a folder of <job>/pages/*.jpg"""
import base64, io, json, random, statistics as st, sys, time, urllib.request
from pathlib import Path
from PIL import Image
sys.path[:0] = [str(Path(__file__).resolve().parents[2])]
from milaan.reader.prompts import CELL, PAGE

SHORT = "What is the total amount or total quantity on this page? Answer with the figure only."


def ask(url: str, im: bytes, text: str, most: int) -> dict:
    body = {"model": "patram", "temperature": 0, "max_tokens": most, "stream": True, "stream_options": {"include_usage": True}, "messages": [{"role": "user", "content": [{"type": "image_url", "image_url": {"url": "data:image/jpeg;base64," + base64.b64encode(im).decode()}}, {"type": "text", "text": text}]}]}
    t = time.time(); first = None; n = 0
    for l in urllib.request.urlopen(urllib.request.Request(url + "/v1/chat/completions", json.dumps(body).encode(), {"Content-Type": "application/json"}), timeout=600):
        if not l.startswith(b"data: {"): continue
        d = json.loads(l[6:]); n = (d.get("usage") or {}).get("completion_tokens", n)
        if first is None and d["choices"] and d["choices"][0]["delta"].get("content"): first = time.time() - t
    return {"first": round(first or time.time() - t, 3), "all": round(time.time() - t, 3), "tokens": n}


def main(folder: Path, out: Path, servers: list[str]) -> None:
    F = sorted(folder.glob("*/pages/*.jpg")); F = [f for f in F if "original" not in f.name]; random.Random(7).shuffle(F); F = F[:40]; R = {}
    for s in servers:
        name, url = s.split("=", 1); W = {"page": [], "short": [], "cell": []}; ask(url, F[0].read_bytes(), "Hello", 4)
        for f in F:
            im = Image.open(f).convert("RGB"); w, h = im.size; b = io.BytesIO(); im.crop((int(.4 * w), int(.4 * h), int(.55 * w), int(.43 * h))).save(b, "JPEG", quality=95)
            W["page"].append(ask(url, f.read_bytes(), PAGE, 8192)); W["short"].append(ask(url, f.read_bytes(), SHORT, 40)); W["cell"].append(ask(url, b.getvalue(), CELL, 40))
        R[name] = W
        for k, L in W.items():
            q = lambda key, p: sorted(x[key] for x in L)[min(len(L) - 1, int(p * len(L)))]
            print(f"{name:8s} {k:6s} {len(L)} asked: first word middle {q('first', .5):.2f} s, whole answer middle {q('all', .5):.2f} s, 95 of 100 within {q('all', .95):.2f} s, {st.mean(x['tokens'] for x in L):.0f} tokens on average", flush=True)
    out.write_text(json.dumps(R))


if __name__ == "__main__": main(Path(sys.argv[1]).expanduser(), Path(sys.argv[2]).expanduser(), sys.argv[3:])
