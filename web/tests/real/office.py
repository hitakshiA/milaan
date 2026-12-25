"""A freshly installed Milaan with nobody in it, for office.spec.ts: a new database, sign-in with passwords, the stand-in reader in place of a graphics card.
    python web/tests/real/office.py FOLDER PORT       (FOLDER is emptied first and has to end in "-office-test")"""
import os, shutil, sys
from pathlib import Path
import pixeltable_pgserver as pg
from milaan.api import migrate, serve
from milaan.settings import Settings

folder, port = Path(sys.argv[1]).resolve(), int(sys.argv[2])
if not folder.name.endswith("-office-test"): raise SystemExit("The folder has to end in -office-test, because it is emptied first.")
shutil.rmtree(folder, ignore_errors=True); folder.mkdir(parents=True)
admin = pg.get_server(str(folder / "pg")).get_uri(); migrate(admin)
given = {k: v for k, v in os.environ.items() if k.startswith("MILAAN_")}
s = Settings.from_env({"MILAAN_DB_URL": admin.replace("postgres:@", "milaan_app:@"), "MILAAN_ENGINE": "fake", "MILAAN_AUTH": "token", "MILAAN_EXECUTOR_ID": "office", "MILAAN_DATA_DIR": str(folder), "MILAAN_SEAL_FILE": str(folder / "seals.jsonl"), "MILAAN_PUBLIC_URL": f"http://localhost:{port}", **given})
serve(s, "127.0.0.1", port, Path(__file__).resolve().parents[2] / "dist")
