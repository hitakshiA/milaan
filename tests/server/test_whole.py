"""`milaan verify` after a restore or a bad disk, the inbox when several offices share a machine, and one version number everywhere."""
import json, os, re, subprocess, sys
from pathlib import Path
from milaan.inbox import Inbox

ROOT = Path(__file__).parents[2]


def verify(x) -> tuple[int, str]:
    keep = {k: v for k, v in os.environ.items() if not k.startswith("MILAAN_")}
    r = subprocess.run([sys.executable, "-m", "milaan.api", "verify"], env={**keep, "MILAAN_DB_URL": x.app_url, "MILAAN_ENGINE": "fake", "MILAAN_DATA_DIR": str(x.folder), "MILAAN_SEAL_FILE": str(x.folder / "seals.jsonl")}, capture_output=True, text=True, cwd=ROOT)
    return r.returncode, r.stdout + r.stderr


def test_verify_finds_a_changed_paper_a_lost_picture_and_a_changed_history(proc):
    x = proc().start(); x.as_("clerk@demo").full(); x.kill(); code, said = verify(x); assert code == 0 and "unchanged" in said and "The history is whole" in said, said
    blobs = [r[0] for r in x.sql("select blob from file order by id")]; f = x.folder / "blobs" / blobs[0]; data = f.read_bytes(); f.chmod(0o644); f.write_bytes(data + b" "); code, said = verify(x); assert code == 1 and "its content was changed" in said, said
    f.write_bytes(data); assert verify(x)[0] == 0
    g = x.folder / "blobs" / x.sql("select image_blob from page order by id limit 1")[0][0]; g.rename(g.with_suffix(".away")); code, said = verify(x); assert code == 1 and "is gone" in said, said; g.with_suffix(".away").rename(g)
    x.sql("alter table record disable trigger user"); x.sql("update record set who = 'somebody@demo' where seq = 1"); code, said = verify(x); assert code == 1 and "NOT whole" in said, said


def test_with_several_offices_the_inbox_takes_nothing_until_one_is_named(server, tmp_path):
    flow = server.app.state.flow; f = tmp_path / "in"; f.mkdir(); (f / "a.pdf").write_bytes(b"x"); box = Inbox(flow, f); assert len(flow.store.customers()) > 1
    for _ in range(2): box.look(); box.seen = {p: (a, b - 60) for p, (a, b) in box.seen.items()}
    assert (f / "a.pdf").exists() and box._whose() is None and Inbox(flow, f, "nobody")._whose() is None and Inbox(flow, f, "demo")._whose() == "demo"


def test_one_version_number():
    v = (ROOT / "VERSION").read_text().strip(); assert re.fullmatch(r"\d+\.\d+\.\d+", v)
    assert re.search(r'^version = "(.*)"', (ROOT / "pyproject.toml").read_text(), re.M)[1] == v == json.loads((ROOT / "web/package.json").read_text())["version"]


def test_a_folder_nobody_may_write_to_stops_nothing(server, tmp_path):
    """The folder of a scanner often belongs to somebody else. Milaan starts all the same, says why it takes nothing, and goes on by itself when that is put right."""
    from milaan.inbox import trouble
    flow = server.app.state.flow; f = tmp_path / "in"; f.mkdir(); (f / "a.pdf").write_bytes(b"no pdf"); f.chmod(0o500)
    try:
        if trouble(f) is None: return                                      # root may write everywhere
        box = Inbox(flow, f, "demo").start(); box.stop.set(); assert box.look() == 0 and "denied" in trouble(f).lower()
        f.chmod(0o700); (f / "a.pdf").chmod(0); (f / "b.pdf").write_bytes(b"no pdf either")
        for _ in range(2): box.look(); box.seen = {p: (a, b - 60) for p, (a, b) in box.seen.items()}
        assert (f / "a.pdf").exists() and (f / "refused" / "b.pdf").exists(), "a closed file does not hold up the others"
    finally: f.chmod(0o700)
