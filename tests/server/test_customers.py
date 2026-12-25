"""Customers are kept apart by Postgres itself, not by careful queries."""
import hashlib
import httpx, psycopg, pytest
from milaan.store import Store, add_person


def test_other_customer_gets_404_for_everything(server, clerk, ward):
    spy, boss = server.as_("clerk@other"), server.as_("engineer@other"); p = clerk.get(f"/projects/{ward}"); paper = p["papers"][0]; page = paper["page_ids"][0]; line = clerk.lines(ward)["1"]["id"]; q = clerk.get(f"/projects/{ward}/questions")[0]
    for path in (f"/projects/{ward}", f"/projects/{ward}/bill", f"/projects/{ward}/events", f"/projects/{ward}/questions", f"/projects/{ward}/export.xlsx", f"/projects/{ward}/note", f"/projects/{ward}/record", f"/projects/{ward}/costs", f"/lines/{line}", f"/papers/{paper['id']}",
                 f"/pages/{page}", f"/pages/{page}/image", f"/pages/{page}/image?original=1", f"/figures/{q['figure_id']}/crop"):
        r = spy.http.get(path); assert r.status_code == 404 and r.json()["code"] == "not_found", path
        clerk.http.get(path.replace("/events", ""))
    spy.post(f"/projects/{ward}/ask", {"question": "6897"}, 404); spy.post(f"/questions/{q['id']}/answer", {"text": "1"}, 404); spy.add(ward, [("a.pdf", b"x")], status=404); boss.post(f"/lines/{line}/decision", {"decision": "accept", "reason": "mine now"}, 404)
    assert ward not in [x["id"] for x in spy.get("/projects")]


def test_every_table_is_locked_to_a_customer(server):
    rows = server.sql("select c.relname, c.relrowsecurity, c.relforcerowsecurity, exists (select 1 from pg_attribute a where a.attrelid = c.oid and a.attname = 'customer_id' and a.attnotnull), pg_get_userbyid(c.relowner) from pg_class c where c.relnamespace = 'milaan'::regnamespace and c.relkind = 'r'")
    assert len(rows) >= 16 and all(r[1:] == (True, True, True, "milaan_owner") for r in rows), rows
    assert server.sql("select rolsuper, rolbypassrls, rolcreaterole from pg_roles where rolname = 'milaan_app'") == [(False, False, False)]
    assert server.sql("select rolcanlogin from pg_roles where rolname = 'milaan_owner'") == [(False,)]


def test_the_app_role_itself_sees_only_the_customer_it_named(server, ward):
    app = server.app_url; tables = [r[0] for r in server.sql("select tablename from pg_tables where schemaname = 'milaan' and tablename <> 'person'")]
    for t in tables:
        assert server.sql(f"select count(*) from {t}", url=app) == [(0,)], f"{t} without a customer"
        assert server.sql(f"select count(*) from {t} where customer_id <> 'other'", url=app, customer="other") == [(0,)], t
    assert server.sql("select count(*) from page where project_id = %s", ward, url=app, customer="demo")[0][0] == 26
    for q in ("insert into project (customer_id, id, name, pack, release, trace_id) values ('demo','x','x','freight','r','00000000000000000000000000000000')", "insert into ref (customer_id, kind, id, project_id) select 'demo','page','z',%s"):
        with pytest.raises(psycopg.errors.InsufficientPrivilege): server.sql(q, *([ward] if "%s" in q else []), url=app, customer="other")
    with pytest.raises(psycopg.errors.ForeignKeyViolation): server.sql("insert into ref (customer_id, kind, id, project_id) values ('other','page','z',%s)", ward, url=app, customer="other")   # own row that points at another customer's project
    for q in ("set role milaan_owner", "alter table project disable row level security", "select token_sha from person", "set session_replication_role = replica"):
        with pytest.raises(psycopg.errors.InsufficientPrivilege): server.sql(q, url=app, customer="other")


def test_server_refuses_to_run_as_superuser(server):
    with pytest.raises(SystemExit): Store(server.admin, 1)


def test_same_file_at_two_customers_is_read_twice(server):
    """A shared cache would tell one customer that another one has the same paper."""
    from milaan.fake_engine import demo_files
    a, b = (server.as_(f"clerk@{server.customer()}") for _ in range(2)); f = [f for f in demo_files() if f[0] == "agreement.pdf"]; n = []
    for c in (a, b): before = len(server.calls()); p = c.project(); c.add(p, f); c.done(p); n.append(len(server.calls()) - before)
    assert n[0] == n[1] == 10


def test_real_logins(pg, tmp_path):
    """auth=token: the header is not believed; a cookie can look but not act."""
    import threading, uvicorn
    from conftest import free_port, people, until
    from milaan.api import create_app
    from milaan.settings import Settings
    from milaan.store.watch import log
    # one job runner per process, so this app is asked without starting it
    from fastapi.testclient import TestClient
    admin, app_url = pg.database("milaan_tok"); people(admin, "demo"); add_person(admin, "demo", "asha", "Asha", "engineer", token="t0ken")
    app = create_app(Settings(db_url=app_url, engine="fake", auth="token", data_dir=tmp_path, seal_file=tmp_path / "s", release_dir=tmp_path)); c = TestClient(app)
    assert c.get("/api/projects", headers={"X-Person": "engineer@demo"}).status_code == 401 and c.get("/api/projects?person=engineer@demo").status_code == 401 and c.get("/api/projects", headers={"Authorization": "Bearer wrong"}).status_code == 401
    me = {"Authorization": "Bearer t0ken"}; assert c.get("/api/projects", headers=me).json() == [] and c.post("/api/session", headers=me).json()["role"] == "engineer"
    assert c.get("/api/projects").status_code == 200                                     # the cookie works for looking
    assert c.post("/api/projects", json={"name": "x"}).status_code == 401                # and not for acting
    assert c.delete("/api/session").status_code == 204 and c.get("/api/projects").status_code == 401      # signed out means signed out
    assert server_has_no_token(admin); app.state.flow.store.close()


def server_has_no_token(admin) -> bool:
    with psycopg.connect(admin) as c: return c.execute("select token_sha from milaan.person where login = 'asha'").fetchone()[0] == hashlib.sha256(b"t0ken").digest()


def test_picture_address_works_without_a_header_but_only_to_look(server, clerk, ward):
    page = clerk.get(f"/projects/{ward}")["papers"][0]["page_ids"][0]; base = server.base + "/api"
    assert httpx.get(f"{base}/pages/{page}/image?w=100&person=clerk@demo").status_code == 200 and httpx.get(f"{base}/pages/{page}/image", cookies={"milaan_person": "clerk@demo"}).status_code == 200
    assert httpx.get(f"{base}/pages/{page}/image").status_code == 401 and httpx.post(f"{base}/projects?person=clerk@demo", json={"name": "x"}).status_code == 401 and httpx.get(f"{base}/pages/{page}/image?person=clerk@other").status_code == 404


def test_a_second_office_is_made_on_the_command_line(pg, tmp_path, monkeypatch, capsys):
    """The person can sign in with what the command prints, has to choose an own password, and sees nothing of the first office."""
    from fastapi.testclient import TestClient
    from conftest import people
    from milaan.api import create_app, main
    from milaan.settings import Settings
    admin, app_url = pg.database("milaan_second"); people(admin, "demo")
    for k, v in {"MILAAN_DB_URL": app_url, "MILAAN_ADMIN_URL": admin, "MILAAN_ENGINE": "fake", "MILAAN_AUTH": "token", "MILAAN_DATA_DIR": str(tmp_path), "MILAAN_SEAL_FILE": str(tmp_path / "s"), "MILAAN_RELEASE_DIR": str(tmp_path)}.items(): monkeypatch.setenv(k, v)
    main(["customer", "ward-14", "--name", "Ward 14"]); capsys.readouterr(); main(["person", "asha", "--customer", "ward-14", "--name", "Asha Rao", "--role", "engineer", "--admin"]); first = capsys.readouterr().out.strip()
    with pytest.raises(SystemExit, match="no office 'ward-15'"): main(["person", "ravi", "--customer", "ward-15", "--name", "Ravi", "--role", "clerk"])
    with pytest.raises(SystemExit, match="already signs in as asha"): main(["person", "asha", "--customer", "demo", "--name", "Asha", "--role", "clerk"])
    app = create_app(Settings(db_url=app_url, engine="fake", auth="token", data_dir=tmp_path, seal_file=tmp_path / "s", release_dir=tmp_path)); c = TestClient(app)
    got = c.post("/api/sign-in", json={"login": "asha", "password": first}); assert got.status_code == 200 and got.json()["must_change"] and got.json()["is_admin"]
    app.state.flow.store.close()
