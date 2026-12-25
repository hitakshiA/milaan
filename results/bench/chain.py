"""The whole search on public questions in three languages, not only its first step: which pieces come up, and which one is first after the second reading.
Belebele (Meta, CC BY-SA 4.0): every third question, in English, Hindi and Marathi, against its 488 English passages.
usage: chain.py folder_with_belebele OUT.json http://127.0.0.1:8100 folder_of_Param2-Embedding-1.4B"""
import base64, json, os, sys, time, urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import numpy as np
import torch
from transformers import AutoModel, AutoTokenizer

D, OUT, URL, P2 = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3].rstrip("/"), sys.argv[4]; LANG = {"English": "eng_Latn", "Hindi": "hin_Deva", "Marathi": "mar_Deva"}; TOP = 24
S = {n: sorted((json.loads(l) for l in open(D / f"{c}.jsonl")), key=lambda r: (r["link"], r["question_number"])) for n, c in LANG.items()}; P = list(dict.fromkeys(r["flores_passage"] for r in S["English"])); where = {p: i for i, p in enumerate(P)}
right = np.array([where[r["flores_passage"]] for r in S["English"]])[::3]; Q = {n: [r["question"] for r in S[n]][::3] for n in S}


def post(path, body): return json.loads(urllib.request.urlopen(urllib.request.Request(URL + path, json.dumps(body).encode(), {"Content-Type": "application/json"}), timeout=900).read())
def nemotron(T, query):
    d = post("/embed", {"texts": T, "query": query}); return np.frombuffer(base64.b64decode(d["vectors"]), np.float16).reshape(d["n"], d["size"]).astype(np.float32)


tok = AutoTokenizer.from_pretrained(P2, trust_remote_code=True); model = AutoModel.from_pretrained(P2, trust_remote_code=True, torch_dtype=torch.bfloat16).to(os.environ.get("DEVICE", "cuda")).eval()
def param2(T, query): return np.concatenate([torch.as_tensor(model.encode(T[i:i + 32], tok, **({"instruction": "Retrieve text based on user query."} if query else {}))).float().cpu().numpy() for i in range(0, len(T), 32)])
norm = lambda M: M / np.linalg.norm(M, axis=1, keepdims=True); A, B = norm(nemotron(P, False)), norm(param2(P, False)); R = {}
for n in S:
    a, b = norm(nemotron(Q[n], True)) @ A.T, norm(param2(Q[n], True)) @ B.T; z = lambda s: (s - s.mean(1, keepdims=True)) / s.std(1, keepdims=True); both = z(a) + z(b)
    top = {k: np.argsort(-s, 1)[:, :TOP] for k, s in (("nemotron", a), ("param2", b), ("both", both))}; pairs = [sorted(set(top["nemotron"][i]) | set(top["param2"][i])) for i in range(len(right))]
    with ThreadPoolExecutor(4) as pool: scores = list(pool.map(lambda i: dict(zip(pairs[i], post("/rerank", {"question": Q[n][i], "texts": [P[j] for j in pairs[i]]})["scores"])), range(len(right))))
    r = {"questions": len(right)}
    for k, s in (("nemotron", a), ("param2", b), ("both", both)):
        place = (s > s[np.arange(len(right)), right][:, None]).sum(1); r[k] = {"first": round(float((place == 0).mean()), 4), f"in {TOP}": round(float((place < TOP).mean()), 4), "in 12": round(float((place < 12).mean()), 4)}
    for k, C in (("nemotron", top["nemotron"].tolist()), ("param2", top["param2"].tolist()), ("both, 12 each", [list(dict.fromkeys(x[:12] + y[:12])) for x, y in zip(top["nemotron"].tolist(), top["param2"].tolist())]), ("both, 24 each", pairs)):
        r[f"then read again: {k}"] = round(float(np.mean([max(c, key=lambda j: scores[i][j]) == right[i] for i, c in enumerate(C)])), 4)
        mix = lambda i, j: scores[i][j] + 0.5 * float(both[i][j]); r[f"read again and near: {k}"] = round(float(np.mean([max(c, key=lambda j: mix(i, j)) == right[i] for i, c in enumerate(C)])), 4)
    R[n] = r; OUT.write_text(json.dumps(R, indent=1)); print(n, json.dumps(r), flush=True)
