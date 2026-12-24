"""Where the parts meet. The server only knows these functions; the reader, solver, rules and search sit behind them.
Every function is pure: plain data in, plain data out. The server saves inputs and outputs, so any step can be run again and gives the same answer.

prepare  ->  read  ->  assemble (sort + solve)  ->  check (rules)  ->  questions  ->  (a person answers)  ->  assemble again
"""
from __future__ import annotations
from typing import Protocol
from pydantic import BaseModel
from .types import Answer, BillLine, Check, Checklist, Page, Paper, Question


class PageReads(BaseModel):
    """Everything the reader saw on one page. Saved as it is, never edited."""
    page_id: str
    release: str
    reads: list[dict] = []           # {"by": "tuned|plain|ink|pdf", "kind": "page|strip|cell", "box": Box, "text": str, "candidates": [Candidate], "seconds": float, "tokens": int}


class PersonAnswer(BaseModel):
    figure_id: str
    text: str | None                 # None = the person could not read it either
    who: str
    at: str


class CheckOut(BaseModel):
    lines: list[BillLine] = []
    checks: list[Check] = []
    checklist: list[Checklist] = []


class Engine(Protocol):
    def prepare(self, project_id: str, file_name: str, data: bytes, out_dir: str) -> list[Page]:
        """One uploaded file -> pages, turned upright and flattened, pictures written to out_dir."""
    def read(self, page: Page, urgent: bool = False) -> PageReads:
        """Slow, uses the GPU. Safe to repeat."""
    def assemble(self, project_id: str, pack: str, pages: list[Page], reads: list[PageReads], answers: list[PersonAnswer]) -> list[Paper]:
        """Sorts pages into papers, then solves every figure together. Seconds, CPU only."""
    def check(self, pack: str, papers: list[Paper]) -> CheckOut:
        """Rules only, no model. See milaan/rules."""
    def questions(self, papers: list[Paper], out: CheckOut) -> list[Question]:
        """Best question first: most rupees settled per answer."""
    def ask(self, papers: list[Paper], reads: list[PageReads], question: str) -> Answer:
        """Ask the file. Says not_found when no reading is likely enough."""
    def release(self) -> dict:
        """Numbered release: weights, prompts, rules, tables, code, test results."""
