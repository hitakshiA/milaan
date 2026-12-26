"""Patram, asked in one place. Every reading in the product goes through here: one picture, one instruction, the text back with the other readings Patram considered."""
from __future__ import annotations
import base64, hashlib, json, math, re, threading, time
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from itertools import count
import cv2
import httpx
import numpy as np
from .prompts import CELL, PAGE

DEVANAGARI = str.maketrans("०१२३४५६७८९", "0123456789")


@dataclass
class Look:
    text: str
    alts: list[tuple[str, float]] = field(default_factory=list)   # whole texts with their probability, the given one first
    sure: float = 0.                                          # mean probability per token. Used to rank work, never as proof
    finish: str = "stop"                                      # stop, length, loop (went round in circles and was stopped), error
    seconds: float = 0.
    tokens: int = 0
    first: str = ""                                           # the first answer, when the box was asked again


@dataclass
class Job:
    im: np.ndarray
    prompt: str = PAGE
    most: int = 64
    detail: bool = True                                       # also the other likely readings
    only: str = ""                                            # the answer may only be written like this (a pattern)
    tag: dict = field(default_factory=dict)


def refused(e: Exception) -> bool:
    """The server looked at this picture and will not take it. Every other fault means the server is not there, or not ready."""
    return isinstance(e, httpx.HTTPStatusError) and e.response.status_code in (400, 413, 422)


def away(l: Look) -> bool:
    """No answer, because nobody was there to answer. That says nothing about the page."""
    return l.finish == "error" and not l.text.startswith("refused")


def wait_for(urls: list[str], most: float = 3600., every: float = 2.) -> None:
    """Until one of these servers has loaded its model. That takes minutes after a start, and papers may be added before: they wait."""
    end = time.time() + most
    while True:
        for u in urls:
            try:
                if httpx.get(u.rstrip("/") + "/health", timeout=5).status_code == 200:
                    return
            except httpx.HTTPError:
                pass
        if time.time() > end:
            raise ConnectionError("the model server does not answer")
        time.sleep(every)


def jpeg(im: np.ndarray, quality: int = 94) -> bytes:
    return cv2.imencode(".jpg", im, [cv2.IMWRITE_JPEG_QUALITY, quality])[1].tobytes()


def variants(tokens: list[tuple[str, float, list[tuple[str, float]]]], keep: int = 12) -> list[tuple[str, float]]:
    """All texts that differ from the answer in one token, with their probability. Patram writes digits in groups of up to three, so one other token can be another figure altogether."""
    best = "".join(t for t, _, _ in tokens); lp = sum(p for _, p, _ in tokens); out = {best.strip(): lp}
    for i, (t, p, others) in enumerate(tokens):
        for o, q in others:
            if o == t or q < -9 or not re.search(r"\w|[.?]", o):
                continue
            s = ("".join(x for x, _, _ in tokens[:i]) + o + "".join(x for x, _, _ in tokens[i + 1:])).strip(); out[s] = max(out.get(s, -99.), lp - p + q)
    return [(t, round(math.exp(min(0., p)), 6)) for t, p in sorted(out.items(), key=lambda x: -x[1])[:keep]]


LATIN = r"EMPTY|[0-9(][0-9x/().,=+? \-]{0,15}"
LINE = r"[A-Za-z0-9@][A-Za-z0-9@/.,:=()&+' \-]{0,48}"           # one line of English words and figures
RATE = r"@ Rs\.? ?[0-9]{1,6}\.[0-9]{2} ?/ ?(?:Sqm|Cum|Rmt|Mtr|Kg|Tonne|Nos|No|Each|M)"      # "@ Rs 583.00/Sqm"


def other_script(t: str) -> bool:
    """Figures in a script other than 0-9: १२.५०, ೧೨.೫೦."""
    return any(c.isdecimal() and not c.isascii() for c in t)


def going_round(t: str) -> bool:
    """The same few letters eight times over, or one whole table row twenty times: a model that will not stop by itself. Empty table rows are the usual case."""
    return len(t) > 300 and (any(t[-n:] * 8 == t[-8 * n:] for n in range(4, 90)) or any(t[-n:] * 20 == t[-20 * n:] for n in range(90, 420)))


def unwound(t: str, most: int = 12) -> str:
    """Eight rows alike on the page, and Patram may go on writing that row until it runs out of room. No page holds twenty; how many of those left are really there, the ink says."""
    return re.sub(r"(<tr>(?:(?!</tr>).)*</tr>)(?:\s*\1){19,}", lambda m: m[1] * most if re.search(r"\d", m[1]) else m[0], t, flags=re.S)


class Patram:
    def __init__(self, urls: list[str], model: str = "patram", threads: int = 48, timeout: float = 240., cache=None, key: str = ""):
        self.urls = [u.rstrip("/") for u in urls]; self.model = model; self.timeout = timeout; self.cache = cache; self.key = key; self.turn = count(); self.threads = threads
        self.http = httpx.Client(timeout=timeout, limits=httpx.Limits(max_connections=threads + 8, max_keepalive_connections=threads + 8)); self.pool = ThreadPoolExecutor(threads); self.lock = threading.Lock(); self.calls = 0

    def with_cache(self, cache) -> "Patram":
        o = object.__new__(Patram); o.__dict__.update(self.__dict__); o.cache = cache; return o

    def ask(self, j: Job) -> Look:
        b = jpeg(j.im); k = hashlib.sha256(b + f"|{j.prompt}|{j.most}|{j.detail}|{self.model}|{self.key}{'|' + j.only if j.only else ''}".encode()).hexdigest()[:40]
        if self.cache is not None and (got := self.cache.get(k)):
            return Look(**{**got, "text": unwound(got["text"]) if j.most > 400 else got["text"], "alts": [tuple(a) for a in got.get("alts", [])]})
        r = self._ask(b, j); r.text = unwound(r.text) if j.most > 400 else r.text
        if self.cache is not None and r.finish != "error":
            self.cache.put(k, r.__dict__)
        return r

    def _ask(self, b: bytes, j: Job) -> Look:
        body = {"model": self.model, "temperature": 0, "max_tokens": j.most, "messages": [{"role": "user", "content": [{"type": "image_url", "image_url": {"url": "data:image/jpeg;base64," + base64.b64encode(b).decode()}}, {"type": "text", "text": j.prompt}]}]}
        t0 = time.time(); last = ""
        if j.only:
            body["structured_outputs"] = {"regex": j.only}
        elif j.most <= 400:                                   # a speck or a stamp: Patram would describe it in a long sentence. The first letters of that are enough to know
            body |= {"stop": ["<img"], "include_stop_str_in_output": True}
        for turn in range(4):
            u = self.urls[next(self.turn) % len(self.urls)]
            try:
                if j.most > 400:
                    return self._stream(u, body, t0)
                if j.detail:
                    body |= {"logprobs": True, "top_logprobs": 10}
                r = self.http.post(u + "/v1/chat/completions", json=body); r.raise_for_status(); d = r.json(); c = d["choices"][0]; lp = (c.get("logprobs") or {}).get("content") or []
                T = [(x["token"], x["logprob"], [(a["token"], a["logprob"]) for a in x["top_logprobs"]]) for x in lp]
                return Look(re.sub(r"<img$", "<img/>", c["message"]["content"].strip()), variants(T) if T else [], math.exp(sum(p for _, p, _ in T) / len(T)) if T else 0., c["finish_reason"], round(time.time() - t0, 3), d["usage"]["completion_tokens"])
            except (httpx.HTTPError, KeyError, ValueError) as e:
                last = repr(e)[:160]
                if refused(e):
                    last = "refused: " + last; break
                time.sleep(.5 * 2 ** turn)
        return Look(last, finish="error", seconds=round(time.time() - t0, 3))

    def _stream(self, u: str, body: dict, t0: float) -> Look:
        txt, n, fin = "", 0, "length"
        with self.http.stream("POST", u + "/v1/chat/completions", json=body | {"stream": True}) as r:
            r.raise_for_status()
            for l in r.iter_lines():
                if not l.startswith("data: {"):
                    continue
                c = json.loads(l[6:])["choices"][0]; txt += c["delta"].get("content") or ""; n += 1; fin = c.get("finish_reason") or fin
                if n % 24 == 0 and going_round(txt):
                    fin = "loop"; break
        return Look(txt.strip(), finish=fin, seconds=round(time.time() - t0, 3), tokens=n)

    def lean(self, pictures: list[np.ndarray], question: str, a: str, b: str) -> list[float | None]:
        """How far Patram leans to answer a rather than b, for every picture, in log odds. It may say nothing else. None when it will not take the picture. A server that is not there is an error: a page must not count as upright, or as no bank paper, because nobody answered."""
        def one(im: np.ndarray) -> float | None:
            j = jpeg(im, 88); k = hashlib.sha256(j + f"|{question}|{a}|{b}|{self.model}|{self.key}".encode()).hexdigest()[:40]
            if self.cache is not None and (got := self.cache.get(k)):
                return got["lean"]
            body = {"model": self.model, "temperature": 0, "max_tokens": 1, "logprobs": True, "top_logprobs": 20, "structured_outputs": {"choice": [a, b]}, "messages": [{"role": "user", "content": [{"type": "image_url", "image_url": {"url": "data:image/jpeg;base64," + base64.b64encode(j).decode()}}, {"type": "text", "text": question}]}]}
            for turn in range(4):
                try:
                    r = self.http.post(self.urls[next(self.turn) % len(self.urls)] + "/v1/chat/completions", json=body); r.raise_for_status(); T = [(t["token"].strip().lower(), t["logprob"]) for t in r.json()["choices"][0]["logprobs"]["content"][0]["top_logprobs"]]
                    p = [max([q for t, q in T if t and w.startswith(t)], default=-30.) for w in (a, b)]; v = round(p[0] - p[1], 3)
                    if self.cache is not None:
                        self.cache.put(k, {"lean": v})
                    return v
                except (httpx.HTTPError, KeyError, ValueError, IndexError, TypeError) as e:
                    if refused(e):
                        return None
                    time.sleep(.5 * 2 ** turn)
            raise ConnectionError("Patram did not answer")
        self.calls += len(pictures); return list(self.pool.map(one, pictures))

    def many(self, jobs: list[Job]) -> list[Look]:
        self.calls += len(jobs); return list(self.pool.map(self.ask, jobs))
