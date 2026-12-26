"""Every setting, read once from the environment (MILAAN_...). Secrets are only ever in the environment, never in a file here."""
from __future__ import annotations
import importlib, os, socket
from decimal import Decimal
from functools import lru_cache
from pathlib import Path
from typing import Literal
from pydantic import BaseModel, Field

HERE = Path(__file__).resolve().parent
VERSION = (HERE.parent / "VERSION").read_text().strip() if (HERE.parent / "VERSION").exists() else "unknown"
ENGINE = {"patram", "patram_2", "patram_flags", "helpers", "weights", "model", "model_2"}      # read by the engine itself, see patram_engine.py


class Settings(BaseModel):
    # where things are
    db_url: str = ""                             # the app role: kept inside one customer by row-level security
    admin_url: str = ""                          # only for `milaan migrate`
    app_password: str = ""                       # only for `milaan migrate`: the password the app role gets
    data_dir: Path = Path("data")                # local pictures, and the cache of pictures fetched from S3
    blobs: str = "dir"                           # dir, or s3://bucket/prefix
    kms_key: str = ""                            # the customer's key, for S3
    public_url: str = "http://localhost:8000"    # links inside the Excel file
    seal_file: Path = Path("data/seals.jsonl")   # the last seal of every record, outside the database
    release_dir: Path = HERE.parent / "deploy" / "releases"
    samples: Path = HERE.parent / "samples"      # files anybody can open with one click
    results: Path = HERE.parent / "results" / "quality.json"   # what the tests of this release measured, written by results/build.py

    # who does what
    engine: str = ""                             # "fake", or "package.module:Class"
    role: Literal["all", "api", "worker"] = "all"  # api: screens and solving. worker: reading, on the GPU machine
    auth: Literal["demo", "token"] = "token"     # demo trusts the X-Person header, for a laptop only
    demo_people: list[str] = ["clerk@demo", "clerk2@demo", "engineer@demo"]      # demo only: who the screens offer to work as
    executor_id: str = Field(default_factory=socket.gethostname)
    jobs_version: str = ""                       # empty: a hash of the job code itself
    require_release: bool = False                # refuse to start when the running code is not a numbered release

    # how much at once
    prepare_bulk: int = max(2, (os.cpu_count() or 4) - 2)     # files straightened at the same time. This is processor work, not GPU work
    read_bulk: int = 36                          # pages read at the same time, all processes together
    read_urgent: int = 8                         # places kept free for urgent pages
    read_tries: int = 6
    retry_seconds: float = 2.0
    sweep_seconds: float = 15.0                  # how often jobs left by a dead process are picked up
    poll_seconds: float = 0.25
    max_file_mb: int = 200
    max_files: int = 100
    max_pages: int = 1000                        # in one file
    bin_days: int = Field(30, ge=1)              # a bill in the bin is deleted for good after so many days
    inbox: Path | None = None                    # a folder to watch: whatever a scanner puts there becomes a bill, see inbox.py
    inbox_name: str = ""                         # what the people of the office call that folder, when it has another path inside the container
    inbox_customer: str = ""                     # whose bills these are. May stay empty while there is only one office
    inbox_pack: str = "construction"             # which kind of bill comes in there, one of milaan/rules/packs.py
    db_pool: int = 16

    # money and trust. A customer can change the first two for itself (`milaan customer`)
    mode: Literal["shadow", "live"] = "shadow"   # shadow: only says what it would have paid
    auto_cap: Decimal = Decimal(0)               # most money one bill may pay without an engineer
    spot_rate: float = 0.10                      # share of pages from which one accepted line is checked by two people
    spot_limit: float = 0.005                    # share of wrong accepted lines we can live with
    spot_window: int = 400                       # the stop rule looks at the last so many checks
    spot_salt: str = "milaan"

    # watching
    model_urls: list[str] = []
    model_flags: str = ""                        # how the model servers were started; part of the release
    machine_cost_per_hour: float = 5.493         # g7e.2xlarge, Mumbai list price
    currency: str = "USD"

    @classmethod
    def from_env(cls, env: dict[str, str] | None = None) -> "Settings":
        env = dict(os.environ if env is None else env)
        got: dict = {}
        for name in cls.model_fields:
            raw = env.get("MILAAN_" + name.upper())
            if raw is not None and raw != "":
                got[name] = [x for x in raw.split(",") if x] if name in ("model_urls", "demo_people") else raw
        unknown = [k for k in env if k.startswith("MILAAN_") and k[7:].lower() not in cls.model_fields and k[7:].lower() not in ENGINE and not k.startswith("MILAAN_FAKE_")]
        if unknown:
            raise SystemExit(f"Unknown setting {', '.join(sorted(unknown))}. See milaan/settings.py for the names.")
        if "model_urls" not in got and env.get("MILAAN_PATRAM") and got.get("engine") != "fake":
            got["model_urls"] = [x.strip() for x in f"{env['MILAAN_PATRAM']},{env.get('MILAAN_PATRAM_2', '')}".split(",") if x.strip()]      # so /health looks at the servers in use
        return cls(**got)

    def load_engine(self):
        if not self.engine:
            raise SystemExit("MILAAN_ENGINE is not set. Use 'fake' to try the server, or 'package.module:Class' for the real one.")
        module, _, name = ("milaan.fake_engine:FakeEngine" if self.engine == "fake" else self.engine).partition(":")
        return getattr(importlib.import_module(module), name)()

    def answer_flags(self) -> dict:
        """The settings that can change an answer. They belong to the release."""
        return {"engine": self.engine, "model_flags": self.model_flags}


@lru_cache
def settings() -> Settings:
    return Settings.from_env()
