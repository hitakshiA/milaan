"""The small models beside Patram, one service on the GPU machine. None of them reads the page.
  POST /find     a picture -> where rows, figures, totals, ticks, stamps, signatures and strike-outs are (RF-DETR Small, trained by us on made-up pages)
  POST /embed    {"texts": [...], "query": false} -> one vector per text (search by meaning). "by": "param2" asks BharatGen's model, which knows all the languages of India
  POST /rerank   {"question": "...", "texts": [...]} -> how well each text answers the question (0 = not at all, about 4 = fully)
Start: python helpers/server.py [--finder weights.pth] [--search folder] [--port 8100]
The search folder holds Nemotron-3.5-Embed-1B-BF16 and Nemotron-3.5-Rerank-1B-BF16 (NVIDIA, OpenMDW-1.1) and Param2-Embedding-1.4B (BharatGen, Apache-2.0; may be missing). They see only text that Patram has read."""
import argparse, base64, io, threading, time
from pathlib import Path

import anyio
import numpy as np
import uvicorn
from fastapi import FastAPI, HTTPException, Request
from pydantic import BaseModel, Field

KINDS = ["row", "number", "length", "breadth", "depth", "quantity", "total", "carry", "rate", "amount", "pipe_no", "tick", "struck_out", "stamp", "signature", "table"]
MODEL = {"dtype": "bfloat16", "attn_implementation": "sdpa"}
app = FastAPI(); M: dict = {}; finding, thinking = threading.Lock(), threading.Lock()


class Texts(BaseModel):
    texts: list[str] = Field(max_length=4096)
    query: bool = False
    by: str = "embed"


class Pairs(BaseModel):
    question: str = Field(max_length=2000)
    texts: list[str] = Field(max_length=256)


def fitting(run, sizes=(64, 16, 4, 1)):
    """The same work in smaller lots when the GPU is full (the reader shares the card and holds most of it)."""
    import torch
    for n in sizes:
        try:
            return run(n)
        except torch.OutOfMemoryError:
            torch.cuda.empty_cache()
    raise HTTPException(503, "the GPU is full")


def need(name: str):
    if name not in M:
        raise HTTPException(503, f"{name} is not running")
    return M[name]


@app.post("/find")
async def find(r: Request, least: float = .3):
    from PIL import Image
    model = need("finder"); im = Image.open(io.BytesIO(await r.body())).convert("RGB")

    def run():
        t = time.time()
        with finding:
            d = model.predict(im, threshold=least)
        w, h = im.size; return {"boxes": [{"kind": KINDS[int(c)], "p": round(float(s), 3), "box": [round(float(b[0]) / w, 5), round(float(b[1]) / h, 5), round(float(b[2]) / w, 5), round(float(b[3]) / h, 5)]} for b, c, s in zip(d.xyxy, d.class_id, d.confidence)], "seconds": round(time.time() - t, 3)}
    return await anyio.to_thread.run_sync(run)


@app.post("/embed")
async def embed(q: Texts):
    model = need("param2" if q.by == "param2" else "embed")

    def run():
        with thinking:
            v = fitting(lambda n: model(q.texts, q.query, n), (32, 8, 2, 1)) if q.by == "param2" else fitting(lambda n: (model.encode_query if q.query else model.encode_document)([t[:4000] or " " for t in q.texts], batch_size=n, normalize_embeddings=True, show_progress_bar=False))
        v = np.asarray(v, np.float16); return {"n": len(v), "size": v.shape[1] if len(v) else 0, "vectors": base64.b64encode(v.tobytes()).decode()}
    return await anyio.to_thread.run_sync(run)


@app.post("/rerank")
async def rerank(q: Pairs):
    model = need("rerank")

    def run():
        with thinking:
            s = fitting(lambda n: model.predict([(q.question, t[:4000] or " ") for t in q.texts], batch_size=n, show_progress_bar=False), (32, 8, 2, 1)) if q.texts else []
        return {"scores": [round((float(x) + 3.8) * 10, 3) for x in s]}      # the model gives about -3.8 for "nothing to do with it" and -3.4 for a full answer
    return await anyio.to_thread.run_sync(run)


@app.get("/health")
def health():
    return {k: k in M for k in ("finder", "embed", "rerank", "param2")}


def param2(folder: Path):
    """BharatGen's search model. Its own code stands beside the weights."""
    import torch
    from transformers import AutoModel, AutoTokenizer
    tok = AutoTokenizer.from_pretrained(folder, trust_remote_code=True); model = AutoModel.from_pretrained(folder, trust_remote_code=True, dtype=torch.bfloat16).to("cuda").eval()

    def encode(texts: list[str], query: bool, n: int):
        ask = {"instruction": "Retrieve text based on user query."} if query else {}; T = [t[:4000] or " " for t in texts]; v = np.concatenate([torch.as_tensor(model.encode(T[i:i + n], tok, **ask)).float().cpu().numpy() for i in range(0, len(T), n)]) if T else np.zeros((0, 1))
        return v / np.maximum(np.linalg.norm(v, axis=1, keepdims=True), 1e-9)
    return encode


if __name__ == "__main__":
    A = argparse.ArgumentParser(); A.add_argument("--finder"); A.add_argument("--search"); A.add_argument("--port", type=int, default=8100); a = A.parse_args()
    if a.finder:
        from PIL import Image
        from rfdetr import RFDETRSmall
        M["finder"] = RFDETRSmall(pretrain_weights=a.finder, num_classes=16, resolution=1024, num_queries=500, num_select=500); M["finder"].predict(Image.fromarray(np.zeros((64, 64, 3), np.uint8) + 255))
    if a.search:
        from sentence_transformers import CrossEncoder, SentenceTransformer
        D = Path(a.search); M["embed"] = SentenceTransformer(str(D / "Nemotron-3.5-Embed-1B-BF16"), device="cuda", model_kwargs=MODEL); M["rerank"] = CrossEncoder(str(D / "Nemotron-3.5-Rerank-1B-BF16"), device="cuda", model_kwargs=MODEL, trust_remote_code=True, max_length=2048)
        if (D / "Param2-Embedding-1.4B" / "config.json").exists():
            M["param2"] = param2(D / "Param2-Embedding-1.4B")
    uvicorn.run(app, host="0.0.0.0", port=a.port, log_level="warning")
