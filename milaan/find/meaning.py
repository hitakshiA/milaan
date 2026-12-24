"""Search by meaning, with two small open models on the helper server. They see only text that Patram has read, never the picture.

  embed    every piece and the question become a vector; near vectors mean the same thing, in any language     Nemotron-3.5-Embed-1B
  rerank   reads the question and one piece together and says how well it answers: 0 not at all, about 4 fully   Nemotron-3.5-Rerank-1B
"""
from __future__ import annotations
import base64, json, urllib.request
import numpy as np


class Meaning:
    def __init__(self, url: str, wait: float = 60.):
        self.url = url.rstrip("/"); self.wait = wait

    def _post(self, path: str, body: dict) -> dict:
        r = urllib.request.Request(self.url + path, json.dumps(body).encode(), {"Content-Type": "application/json"})
        with urllib.request.urlopen(r, timeout=self.wait) as f:
            return json.load(f)

    def vectors(self, texts: list[str], query: bool = False) -> np.ndarray:
        out = []
        for i in range(0, len(texts), 1024):
            d = self._post("/embed", {"texts": texts[i:i + 1024], "query": query}); out.append(np.frombuffer(base64.b64decode(d["vectors"]), np.float16).reshape(d["n"], d["size"]).astype(np.float32))
        return np.concatenate(out) if out else np.zeros((0, 1), np.float32)

    def near(self, X, question: str) -> np.ndarray:
        """How near every piece is to the question. The pieces' vectors are kept with the index."""
        if X.vectors is None:
            X.vectors = self.vectors([p.told() for p in X.P])
        return X.vectors @ self.vectors([question], True)[0]

    def rerank(self, question: str, texts: list[str]) -> list[float]:
        return [s for i in range(0, len(texts), 256) for s in self._post("/rerank", {"question": question, "texts": texts[i:i + 256]})["scores"]]
