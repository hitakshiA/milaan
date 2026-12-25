"""The real engine without a GPU: Patram's readings of the sample papers were saved once, everything after them runs live on this machine.

    MILAAN_ENGINE=milaan.saved_engine:SavedEngine

The page is straightened, every figure is proved, the bill is checked, questions are asked and searched, exactly as with a GPU.
Only new papers can't be read. Such a file is refused at the door with a plain sentence; no reading is ever invented."""
from __future__ import annotations
import json, os
from functools import cached_property
from pathlib import Path
from . import samples
from .engine import PageReads
from .patram_engine import PatramEngine
from .types import Page


class SavedEngine(PatramEngine):
    def __init__(self):
        super().__init__(); self.folder = Path(os.environ.get("MILAAN_SAMPLES") or samples.SAMPLES); self.known: dict[str, dict] = {}

    @cached_property
    def weights(self) -> dict:
        f = self.folder / "readings" / "weights.json"; return {**(json.loads(f.read_text()) if f.exists() else {"patram": "not named"}), "mode": "saved readings, no model on this machine"}

    def _of(self, key: str) -> dict | None:
        if key not in self.known and (d := samples.saved(key, self.folder)):
            self.known[key] = d
        return self.known.get(key)

    def refuses(self, file_name: str, data: bytes) -> str | None:
        """Why this file can't be taken here, or None."""
        return None if self._of(samples.sha(data)) else f"{file_name} is a new paper. This machine has no graphics card, so it only knows the sample files. To read new papers, set Milaan up on a machine that has one: ./milaan.sh setup."

    def prepare(self, project_id: str, file_name: str, data: bytes, out_dir: str) -> list[Page]:
        from .reader.prepare import prepare
        key = samples.sha(data); d = self._of(key)
        if d is None:
            raise ValueError(self.refuses(file_name, data))
        P = prepare(project_id, file_name, data, out_dir, known=[{k: p[k] for k in ("number", "turn", "of", "part") if k in p} for p in d["pages"]])
        for p, boxes in ((p, q["hide"]) for p in P for q in d["pages"] if q["number"] == p.number and q.get("hide")):
            samples.veil(p, boxes)
        return [p.model_copy(update={"marks": [*p.marks, {"kind": "saved", "file": key, "number": p.number}]}) for p in P]

    def read(self, page: Page, urgent: bool = False) -> PageReads:
        m = next((m for m in page.marks if m.get("kind") == "saved"), None); d = self._of(m["file"]) if m else None
        if d is None:
            raise ValueError("there is no saved reading of this page")
        r = next(p["reads"] for p in d["pages"] if p["number"] == m["number"])
        return PageReads(page_id=page.id, release=self.release()["step_ids"]["read"], reads=json.loads(json.dumps(r, ensure_ascii=False).replace("@page", page.id)))
