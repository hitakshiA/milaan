"""Which model should find a piece of an English paper from a question in Hindi or Marathi? Public test on Belebele (Meta, CC BY-SA 4.0): 900 questions, each in English, Hindi and Marathi, 488 passages.
The question in one language has to find its passage among all 488 passages in English (as with our papers), and among the passages in its own language.
usage: meaning.py folder_with_belebele OUT.json helpers=http://127.0.0.1:8100        the search model of the product, through its own server
       meaning.py folder_with_belebele OUT.json param2=folder_of_Param2-Embedding-1.4B  BharatGen's model, needs torch and transformers
The word all behind it adds eleven more languages of India."""
import json, os, sys, time
from pathlib import Path
import numpy as np

N = int(os.environ.get("BATCH", 32)); D, OUT = Path(sys.argv[1]), Path(sys.argv[2]); kind, _, at = sys.argv[3].partition("="); LANG = {"English": "eng_Latn", "Hindi": "hin_Deva", "Marathi": "mar_Deva"} | ({"Bengali": "ben_Beng", "Tamil": "tam_Taml", "Telugu": "tel_Telu", "Gujarati": "guj_Gujr", "Kannada": "kan_Knda", "Malayalam": "mal_Mlym", "Punjabi": "pan_Guru", "Urdu": "urd_Arab", "Odia": "ory_Orya", "Assamese": "asm_Beng", "Nepali": "npi_Deva"} if "all" in sys.argv else {})
S = {n: [json.loads(l) for l in open(D / f"{c}.jsonl")] for n, c in LANG.items()};
for n in S: S[n].sort(key=lambda r: (r["link"], r["question_number"]))
where, P = {}, {n: [] for n in S}
for i, r in enumerate(S["English"]):                             # the same order in all languages: one line is one question
    if r["flores_passage"] not in where:
        where[r["flores_passage"]] = len(where)
        for n in S: P[n].append(S[n][i]["flores_passage"])
right = np.array([where[r["flores_passage"]] for r in S["English"]])
if kind == "helpers":
    import base64, urllib.request
    def embed(T, query):
        out = []
        for i in range(0, len(T), 256):
            d = json.loads(urllib.request.urlopen(urllib.request.Request(at + "/embed", json.dumps({"texts": T[i:i + 256], "query": query}).encode(), {"Content-Type": "application/json"}), timeout=600).read()); out.append(np.frombuffer(base64.b64decode(d["vectors"]), np.float16).reshape(d["n"], d["size"]).astype(np.float32))
        return np.concatenate(out)
else:
    import os, torch
    from transformers import AutoModel, AutoTokenizer
    tok = AutoTokenizer.from_pretrained(at, trust_remote_code=True); model = AutoModel.from_pretrained(at, trust_remote_code=True, torch_dtype=torch.bfloat16).to(os.environ.get("DEVICE", "cuda")).eval()
    def embed(T, query): return np.concatenate([torch.as_tensor(model.encode(T[i:i + N], tok, **({"instruction": "Retrieve text based on user query."} if query else {}))).float().cpu().numpy() for i in range(0, len(T), N)])
norm = lambda M: M / np.linalg.norm(M, axis=1, keepdims=True); t = time.time(); V = {n: norm(embed(P[n], False)) for n in P}; R = {}
for n in S:
    q = norm(embed([r["question"] for r in S[n]], True))
    for m in dict.fromkeys(("English", n)):
        s = q @ V[m].T; place = (s > s[np.arange(len(q)), right][:, None]).sum(1); R[f"{n} question, {m} paper"] = {"questions": len(q), "passages": len(P[m]), "first": round(float((place == 0).mean()), 4), "top5": round(float((place < 5).mean()), 4)}
OUT.write_text(json.dumps({"model": kind, "seconds": round(time.time() - t, 1), "table": R}, indent=1)); print(json.dumps(R, indent=1))
