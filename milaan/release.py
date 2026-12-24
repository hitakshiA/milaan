"""The numbered release: one number for weights, prompts, rules, tables, server flags and code. Code that matches no numbered file runs as "dev-..." and says so."""
from __future__ import annotations
import argparse, json, os
from datetime import datetime, timezone
from pathlib import Path
from .settings import HERE, Settings, settings
from .store import dumps, plain, sha

KINDS = {".py", ".sql", ".json", ".yaml", ".yml", ".toml", ".txt"}


def hash_tree(root: Path) -> str | None:
    files = sorted(p for p in root.rglob("*") if p.is_file() and p.suffix in KINDS and "__pycache__" not in p.parts) if root.exists() else []
    return sha("\n".join(f"{p.relative_to(root)} {sha(p.read_bytes())}" for p in files)) if files else None


def measure(engine, s: Settings) -> dict:
    """What is running right now."""
    given = plain(engine.release())
    parts = {k: given.get(k) for k in ("weights", "prompts", "rules", "tables")}
    parts["rules"] = parts["rules"] or hash_tree(HERE / "rules")
    parts["server_flags"] = {**s.answer_flags(), **(given.get("server_flags") or {})}
    parts["code"] = {"package": hash_tree(HERE), "engine": given.get("code")}
    return {"hash": sha(dumps(parts)), "parts": parts, "tests": given.get("tests") or given.get("test_results"), "step_ids": given.get("step_ids") or {}}


def numbered(folder: Path) -> list[dict]:
    return sorted((json.loads(p.read_text()) for p in Path(folder).glob("[0-9]*.json")), key=lambda r: r["number"])


def current(engine, s: Settings) -> dict:
    now = measure(engine, s)
    hit = next((r for r in reversed(numbered(s.release_dir)) if r["hash"] == now["hash"]), None)
    if hit is None and s.require_release: raise SystemExit("The running code, rules or weights match no numbered release. Run `milaan release` after the tests pass.")
    rid = f"r{hit['number']:04d}" if hit else f"dev-{now['hash'][:10]}"
    steps = {k: str(now["step_ids"].get(k) or now["hash"])[:32] for k in ("prepare", "read")}
    return {"id": rid, "number": hit and hit["number"], "numbered": bool(hit), "made_at": hit and hit["made_at"], "hash": now["hash"], "parts": now["parts"],
            "tests": now["tests"] if now["tests"] is not None else hit and hit["tests"], "step_ids": steps}


def make(engine, s: Settings, note: str = "") -> Path:
    """Writes the next number. A release file is never changed; the same content gives the file that is already there."""
    now = measure(engine, s); have = numbered(s.release_dir); s.release_dir.mkdir(parents=True, exist_ok=True)
    for r in have:
        if r["hash"] == now["hash"]: return s.release_dir / f"{r['number']:04d}.json"
    n = have[-1]["number"] + 1 if have else 1; p = s.release_dir / f"{n:04d}.json"
    fd = os.open(p, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o644)
    with os.fdopen(fd, "w") as f: json.dump({"number": n, "made_at": datetime.now(timezone.utc).isoformat(timespec="seconds"), "note": note, **now}, f, indent=2, sort_keys=True)
    return p


def main(argv: list[str] | None = None) -> None:
    a = argparse.ArgumentParser(prog="milaan release", description="Gives the running code, rules and weights the next release number.")
    a.add_argument("--note", default=""); o = a.parse_args(argv); s = settings()
    print(make(s.load_engine(), s, o.note))
