"""One real Postgres and one real server for all tests, reached over HTTP. No GPU, no network."""
from __future__ import annotations
import itertools, os, signal, socket, subprocess, sys, threading, time
from decimal import Decimal
from pathlib import Path
import httpx, psycopg, pytest, uvicorn
import pixeltable_pgserver as pgserver
from milaan.fake_engine import demo_files
from milaan.settings import Settings
from milaan.store import add_customer, add_person, migrate

N = itertools.count(1)


def free_port() -> int:
    with socket.socket() as s: s.bind(("127.0.0.1", 0)); return s.getsockname()[1]


def until(what, seconds: float = 90, every: float = 0.05):
    end = time.time() + seconds
    while time.time() < end:
        got = what()
        if got: return got
        time.sleep(every)
    raise AssertionError("waited too long")


class PG:
    def __init__(self, folder): self.server = pgserver.get_server(str(folder)); self.root = self.server.get_uri()

    def database(self, name: str) -> tuple[str, str]:
        with psycopg.connect(self.root, autocommit=True) as c: c.execute(f'create database "{name}"')
        admin = self.root.replace("/postgres?", f"/{name}?"); migrate(admin); return admin, admin.replace("postgres:@", "milaan_app:@")


@pytest.fixture(scope="session")
def pg(tmp_path_factory):
    # a unix socket path has to be short
    import tempfile; d = tempfile.TemporaryDirectory(prefix="mil", dir="/tmp"); x = PG(d.name); yield x; x.server.cleanup(); d.cleanup()


def people(admin: str, customer: str, mode="shadow", cap="0") -> None:
    add_customer(admin, customer, customer.title(), mode, Decimal(cap))
    for who, role in (("clerk", "clerk"), ("clerk2", "clerk"), ("engineer", "engineer")): add_person(admin, customer, f"{who}@{customer}", who.title(), role)


class Client:
    """A person at a screen."""
    def __init__(self, base: str, login: str): self.http = httpx.Client(base_url=base + "/api", headers={"X-Person": login}, timeout=60); self.login = login

    def get(self, path, status=200, **k): r = self.http.get(path, **k); assert r.status_code == status, (r.status_code, r.text[:400]); return r.json() if "json" in r.headers["content-type"] else r
    def post(self, path, body=None, status=200, **k): r = self.http.post(path, json=body, **k) if body is not None else self.http.post(path, **k); assert r.status_code == status or status is None and r.is_success, (r.status_code, r.text[:400]); return r.json()
    def project(self, pack="construction", name="Ward 12 drain") -> str: return self.post("/projects", {"name": name, "pack": pack}, 201)["id"]
    def add(self, pid, files, lane="bulk", status=202): return self.post(f"/projects/{pid}/files?lane={lane}", files=[("files", (n, d)) for n, d in files], status=status)
    def done(self, pid, seconds=40): return until(lambda: (p := self.get(f"/projects/{pid}"))["progress"]["stage"] == "done" and p["progress"]["total"] and p, seconds)

    def full(self, pack="construction", skip=(), **k) -> str:
        pid = self.project(pack, **k); self.add(pid, [f for f in demo_files(pack) if f[0] not in skip]); self.done(pid); return pid

    def lines(self, pid) -> dict: return {x["item_no"]: x for x in self.get(f"/projects/{pid}/bill")["lines"]}


class Server:
    def __init__(self, base, admin, app_url, folder, app=None): self.base, self.admin, self.app_url, self.folder, self.app = base, admin, app_url, folder, app

    def as_(self, login: str) -> Client: return Client(self.base, login)

    def customer(self, mode="shadow", cap="0") -> str: name = f"c{next(N)}"; people(self.admin, name, mode, cap); return name

    def sql(self, q: str, *a, customer: str | None = None, url: str | None = None):
        with psycopg.connect(url or self.admin, autocommit=False, options="-c search_path=milaan") as c:
            if customer: c.execute("select set_config('milaan.customer', %s, true)", (customer,))
            r = c.execute(q, a); return r.fetchall() if r.description else r.rowcount

    def calls(self) -> list[str]: p = self.folder / "calls.log"; return p.read_text().splitlines() if p.exists() else []


@pytest.fixture(scope="session")
def server(pg, tmp_path_factory):
    from milaan.api import create_app
    folder = tmp_path_factory.mktemp("server"); admin, app_url = pg.database("milaan_main"); os.environ["MILAAN_FAKE_LOG"] = str(folder / "calls.log"); os.environ["MILAAN_FAKE_SECONDS"] = "0.002"
    for c in ("demo", "other"): people(admin, c)
    port = free_port()
    s = Settings(db_url=app_url, engine="fake", auth="demo", data_dir=folder, seal_file=folder / "seals.jsonl", release_dir=folder / "releases", executor_id="test", retry_seconds=0.05, read_tries=2, poll_seconds=0.1, sweep_seconds=1, max_file_mb=5, public_url="https://milaan.example")
    app = create_app(s); u = uvicorn.Server(uvicorn.Config(app, port=port, log_level="error")); t = threading.Thread(target=u.run, daemon=True); t.start(); until(lambda: u.started)
    yield Server(f"http://127.0.0.1:{port}", admin, app_url, folder, app)
    u.should_exit = True; t.join(20)


@pytest.fixture(scope="session")
def clerk(server): return server.as_("clerk@demo")
@pytest.fixture(scope="session")
def clerk2(server): return server.as_("clerk2@demo")
@pytest.fixture(scope="session")
def engineer(server): return server.as_("engineer@demo")
@pytest.fixture(scope="session")
def ward(clerk): """The whole demo file, solved. Tests that change it make their own."""; return clerk.full()


class Proc(Server):
    """A server in its own process, so it can really be killed."""
    def __init__(self, admin, app_url, folder, **env):
        self.port = free_port(); super().__init__(f"http://127.0.0.1:{self.port}", admin, app_url, folder); self.env = env; self.p = None

    def start(self, **env):
        keep = {k: v for k, v in os.environ.items() if not k.startswith("MILAAN_")}; f = self.folder
        mine = {"DB_URL": self.app_url, "ENGINE": "fake", "AUTH": "demo", "DATA_DIR": f, "SEAL_FILE": f / "seals.jsonl", "EXECUTOR_ID": "one", "FAKE_LOG": f / "calls.log", "POLL_SECONDS": "0.1", "SWEEP_SECONDS": "1", **self.env, **env}
        code, source = mine.pop("code", None), mine.pop("source", None); out = open(f / "server.log", "a")
        cmd = [sys.executable, "-c", (code or "") + "\nfrom milaan.api import main; main()", "serve", "--port", str(self.port)]
        self.p = subprocess.Popen(cmd, env={**keep, **({"PYTHONPATH": str(source)} if source else {}), **{f"MILAAN_{k}": str(v) for k, v in mine.items()}}, stdout=out, stderr=out, cwd=source or None); until(self._up, 40); return self

    def _up(self):
        assert self.p.poll() is None, (self.folder / "server.log").read_text()[-3000:]
        try: return httpx.get(self.base + "/api/health", timeout=2).status_code == 200
        except httpx.HTTPError: return False

    def kill(self): self.p.send_signal(signal.SIGKILL); self.p.wait()


@pytest.fixture
def proc(pg, tmp_path):
    made = []
    def make(**env):
        admin, app_url = pg.database(f"milaan_p{next(N)}"); people(admin, "demo"); x = Proc(admin, app_url, tmp_path, **env); made.append(x); return x
    yield make
    for x in made:
        if x.p and x.p.poll() is None: x.p.terminate(); x.p.wait(20)
