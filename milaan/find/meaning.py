"""Search by meaning, with small open models on the helper server. They see only text that Patram has read, never the picture.

  embed    every piece and the question become a vector; near vectors mean the same thing                      Nemotron-3.5-Embed-1B and BharatGen's Param2-Embedding-1.4B
  rerank   reads the question and one piece together and says how well it answers: 0 not at all, about 4 fully   Nemotron-3.5-Rerank-1B
Why two for the first step: on 900 public questions a language (Belebele), the first finds the right passage at once in English (95 %), Hindi, Bengali, Tamil, Telugu and Urdu, but for 5 to 39 % of the questions
in Gujarati, Kannada, Malayalam, Punjabi and Odia. BharatGen's finds 81 to 93 % in all fourteen. Together they are the best in every language (results/bench/chain.py).
"""
from __future__ import annotations
import base64, json, urllib.request
import numpy as np


class Meaning:
    def __init__(self, url: str, wait: float = 60.):
        self.url = url.rstrip("/"); self.wait = wait; self.models: tuple[str, ...] = ()

    def _post(self, path: str, body: dict) -> dict:
        r = urllib.request.Request(self.url + path, json.dumps(body).encode(), {"Content-Type": "application/json"})
        with urllib.request.urlopen(r, timeout=self.wait) as f:
            return json.load(f)

    def running(self) -> tuple[str, ...]:
        """Which of the two search models are there."""
        if not self.models:
            with urllib.request.urlopen(self.url + "/health", timeout=self.wait) as f:
                self.models = ("embed", "param2") if json.load(f).get("param2") else ("embed",)
        return self.models

    def vectors(self, texts: list[str], query: bool = False, by: str = "embed") -> np.ndarray:
        out = []
        for i in range(0, len(texts), 1024):
            d = self._post("/embed", {"texts": texts[i:i + 1024], "query": query, "by": by}); out.append(np.frombuffer(base64.b64decode(d["vectors"]), np.float16).reshape(d["n"], d["size"]).astype(np.float32))
        return np.concatenate(out) if out else np.zeros((0, 1), np.float32)

    def near(self, X, question: str) -> np.ndarray:
        """How near every piece is to the question: by how many spreads it stands above the middle of all pieces, the mean of both models. The pieces' vectors are kept with the index."""
        if X.vectors is None:
            T = [p.told() for p in X.P]; X.vectors = {m: self.vectors(T, by=m) for m in self.running()}
        S = [V @ self.vectors([question], True, m)[0] for m, V in X.vectors.items()]; return sum((s - s.mean()) / (s.std() + 1e-6) for s in S) / len(S)

    def rerank(self, question: str, texts: list[str]) -> list[float]:
        return [s for i in range(0, len(texts), 256) for s in self._post("/rerank", {"question": question, "texts": texts[i:i + 256]})["scores"]]
