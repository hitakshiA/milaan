"""The real engine: Patram reads, our own geometry says where, sums and second papers prove, rules check, search finds.

    MILAAN_ENGINE=milaan.patram_engine:PatramEngine
    MILAAN_PATRAM   addresses of the Patram servers, with commas between them    http://127.0.0.1:8000
    MILAAN_PATRAM_2 address of a second, different copy of Patram                may be left out. With it every page is read by both, and build/two.py lays the results over each other
    MILAAN_HELPERS  address of the small models beside it (finder, search)       http://127.0.0.1:8100   may be left out
    MILAAN_WEIGHTS  a file that names the weights in use (written by tune/merge.py and helpers/start.sh)

`check`, `assemble` and `questions` need no GPU and no picture. OpenCV is only loaded where a picture is opened.
"""
from __future__ import annotations
import hashlib, json, os
from concurrent.futures import ThreadPoolExecutor
from functools import cached_property
from pathlib import Path
from . import rules
from .build import assemble
from .engine import CheckOut, PageReads, PersonAnswer
from .types import Answer, Page, Paper, Question

HERE = Path(__file__).parent
PICTURE = tuple(f"reader/{n}.py" for n in ("prepare", "flat", "ink", "table", "leaves", "point", "look", "prompts"))      # what changes the page picture, where a photo is cut, and what is set aside
READING = tuple(sorted(f"reader/{f.name}" for f in (HERE / "reader").glob("*.py"))) + ("solve/figures.py",)      # all of the reader: a file left out of a list here would bring old readings back


def _hash(names) -> str:
    return hashlib.sha256(b"".join((HERE / n).read_bytes() for n in names)).hexdigest()[:20]


class PatramEngine:
    def __init__(self):
        self.urls = [u.strip() for u in os.environ.get("MILAAN_PATRAM", "http://127.0.0.1:8000").split(",") if u.strip()]; self.second = [u.strip() for u in os.environ.get("MILAAN_PATRAM_2", "").split(",") if u.strip()]; self.helpers = os.environ.get("MILAAN_HELPERS", "").strip()

    @cached_property
    def weights(self) -> dict:
        """What the running servers say they are, so that a release names the weights and not only a folder."""
        f = os.environ.get("MILAAN_WEIGHTS"); return json.loads(Path(f).read_text()) if f and Path(f).exists() else {"patram": "not named"}

    @cached_property
    def patram(self):
        from .reader.look import Patram
        return Patram(self.urls, model=os.environ.get("MILAAN_MODEL", "patram"), key=json.dumps(self.weights, sort_keys=True))

    @cached_property
    def patram2(self):
        from .reader.look import Patram
        return Patram(self.second, model=os.environ.get("MILAAN_MODEL_2", os.environ.get("MILAAN_MODEL", "patram")), key="second " + json.dumps(self.weights, sort_keys=True))

    @cached_property
    def finder(self):
        from .reader.finder import Finder
        return Finder(self.helpers) if self.helpers else None

    @cached_property
    def search(self):
        from .find import Search
        return Search(self.helpers)

    def prepare(self, project_id: str, file_name: str, data: bytes, out_dir: str, cache=None) -> list[Page]:
        from .reader.look import wait_for
        from .reader.prepare import prepare
        wait_for(self.urls); return prepare(project_id, file_name, data, out_dir, self.patram.with_cache(cache) if cache is not None else self.patram)

    def read(self, page: Page, urgent: bool = False, cache=None) -> PageReads:
        if page.quality == "private":
            return PageReads(page_id=page.id, release=self.release()["step_ids"]["read"], reads=[])
        import cv2
        from .reader.look import wait_for
        from .reader.page import Reading
        for urls in (self.urls, self.second, [self.helpers] if self.helpers else []):
            if urls:
                wait_for(urls)
        im = cv2.imread(page.image_url)
        if im is None:
            raise ValueError("the picture of this page can't be opened")
        look = lambda p: Reading(page.id, im, p.with_cache(cache) if cache is not None else p, self.finder).run()
        if self.second:                                       # both at the same time: a page then takes as long as the slower one
            with ThreadPoolExecutor(2) as ex: one, two = ex.map(look, (self.patram, self.patram2)); R = one + [r | {"copy": 2} for r in two]
        else: R = look(self.patram)
        if sum(r.get("finish") == "error" for r in R) > .1 * len(R):      # a server that went away is not a page that can't be read
            raise ConnectionError("Patram did not answer")
        return PageReads(page_id=page.id, release=self.release()["step_ids"]["read"], reads=R)

    def assemble(self, project_id: str, pack: str, pages: list[Page], reads: list[PageReads], answers: list[PersonAnswer]) -> list[Paper]:
        return assemble(project_id, pack, pages, reads, answers)

    def check(self, pack: str, papers: list[Paper]) -> CheckOut:
        return rules.check(pack, papers)

    def questions(self, papers: list[Paper], out: CheckOut) -> list[Question]:
        return rules.questions(papers, out)

    def ask(self, papers: list[Paper], reads: list[PageReads], question: str) -> Answer:
        return self.search.ask(papers, [x.model_copy(update={"reads": [r for r in x.reads if not r.get("copy")]}) for x in reads], question)

    def release(self) -> dict:
        from .reader import prompts
        w = json.dumps(self.weights, sort_keys=True); said = hashlib.sha256("|".join((prompts.PAGE, prompts.CELL, prompts.UPSIDE_DOWN, prompts.POINT, prompts.BY_HAND, prompts.PRIVATE, prompts.FACTS)).encode()).hexdigest()[:20]; tag = lambda *a: hashlib.sha256("|".join(a).encode()).hexdigest()[:20]
        return {"weights": self.weights, "prompts": said, "rules": None, "tables": None, "code": _hash(READING), "server_flags": {"patram": os.environ.get("MILAAN_PATRAM_FLAGS", "vllm 0.30.0, temperature 0")},
                "step_ids": {"prepare": tag(_hash(PICTURE), w), "read": tag(_hash(READING), w, said, "finder" if self.helpers else "no finder", *(["two readers"] if self.second else []))}, "tests": None}
