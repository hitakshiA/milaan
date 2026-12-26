"""Asks the finder where things are on a page. An installation without one still reads, from printed lines and ink alone. Where there is one it has to answer: a page must not count as a page without stamps because nobody looked."""
from __future__ import annotations
from dataclasses import dataclass
import time
import cv2
import httpx
import numpy as np
from .ink import Piece
from .look import jpeg, refused

FIGURES = ("number", "length", "breadth", "depth", "quantity", "total", "carry", "rate", "amount", "pipe_no")


@dataclass
class Mark:
    kind: str
    p: float
    at: Piece                                                 # in dots of the page picture


class Finder:
    def __init__(self, url: str):
        self.url = url.rstrip("/"); self.http = httpx.Client(timeout=60)

    def __call__(self, im: np.ndarray) -> list[Mark]:
        h, w = im.shape[:2]; k = min(1., 1600 / max(h, w)); s = cv2.resize(im, None, fx=k, fy=k, interpolation=cv2.INTER_AREA)
        for turn in range(4):
            try:
                r = self.http.post(self.url + "/find", content=jpeg(s, 92)); r.raise_for_status()
                return [Mark(b["kind"], b["p"], Piece(b["box"][0] * w, b["box"][1] * h, b["box"][2] * w, b["box"][3] * h)) for b in r.json()["boxes"]]
            except httpx.HTTPError as e:
                if refused(e):
                    return []
                time.sleep(.5 * 2 ** turn)
        raise ConnectionError("the finder did not answer")
