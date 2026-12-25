"""The database, reached only as one customer at a time. Everything inside `Store.tx(customer)` sees that customer's rows and no others, because Postgres says so."""
from __future__ import annotations
import hashlib, json
from contextlib import contextmanager
from decimal import Decimal
from pathlib import Path
from typing import Any, Iterator
import psycopg
from psycopg import sql
from psycopg.rows import dict_row
from psycopg_pool import ConnectionPool
from pydantic import BaseModel

SCHEMA = Path(__file__).with_name("schema.sql")
BASE, VERSION = "3", "4"          # what schema.sql makes, and what this code needs. A new database takes the same steps as an old one
STEPS = {"1": "alter table answer add column kind text not null default 'answer' check (kind in ('answer','waits','differs'))",
         "2": "alter table page drop constraint page_status_check; alter table page add constraint page_status_check check (status in ('waiting','read','failed','aside'))",
         "3": SCHEMA.with_name("4.sql").read_text()}   # from this version to the next


def plain(x: Any) -> Any:
    """Data as JSON can carry it. A Decimal becomes the same digits in a string, never a float and never 1E+3."""
    if isinstance(x, BaseModel): return {k: plain(getattr(x, k)) for k in type(x).model_fields}
    if isinstance(x, Decimal): return format(x, "f")
    if isinstance(x, dict): return {str(k): plain(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)): return [plain(v) for v in x]
    return x


def dumps(x: Any) -> str:
    """One way to write a value down, so equal values have equal hashes."""
    return json.dumps(plain(x), ensure_ascii=True, sort_keys=True, separators=(",", ":"), allow_nan=False)


def sha(x: bytes | str) -> str:
    return hashlib.sha256(x.encode() if isinstance(x, str) else x).hexdigest()


def alchemy(url: str) -> str:
    return url.replace("postgresql://", "postgresql+psycopg://", 1)


class Store:
    def __init__(self, url: str, size: int = 16):
        if not url: raise SystemExit("MILAAN_DB_URL is not set.")
        self.url = url
        self.pool = ConnectionPool(url, min_size=1, max_size=size, open=True, timeout=20, kwargs={"row_factory": dict_row, "options": "-c search_path=milaan"})
        with self.pool.connection() as c:
            r = c.execute("select rolsuper or rolbypassrls bad, (select nspowner = r.oid from pg_namespace where nspname = 'milaan') owns, obj_description(to_regnamespace('milaan')::oid) v from pg_roles r where rolname = current_user").fetchone()
        if r["bad"] or r["owns"]:
            self.close(); raise SystemExit("The server must not run as a database superuser or as the owner of the tables: customers would not be kept apart. Use the role milaan_app.")
        if r["v"] != VERSION:
            self.close(); raise SystemExit("The database is not set up for this version. Run `milaan migrate`.")

    def close(self) -> None:
        self.pool.close()

    @contextmanager
    def tx(self, customer: str) -> Iterator[psycopg.Connection]:
        with self.pool.connection() as c, c.transaction():
            c.execute("select set_config('milaan.customer', %s, true)", (customer,))   # gone at the end of the transaction
            yield c

    # before the customer is known
    def whoami(self, login: str | None = None, token: str | None = None) -> dict | None:
        with self.pool.connection() as c:
            if token is not None: return c.execute("select * from whoami_token(%s)", (hashlib.sha256(token.encode()).digest(),)).fetchone()
            return c.execute("select * from whoami(%s)", (login,)).fetchone()

    def customers(self) -> list[str]:
        with self.pool.connection() as c: return [r["customer_ids"] for r in c.execute("select customer_ids()")]

    # engine steps
    def saved(self, customer: str, step: str, key: str, c: psycopg.Connection | None = None) -> str | None:
        if c is None:
            with self.tx(customer) as c: return self.saved(customer, step, key, c)
        r = c.execute("select output from step_run where step = %s and key = %s", (step, key)).fetchone()
        return r and r["output"]

    def save(self, customer: str, step: str, key: str, *, project: str | None, release: str, input: Any, output: str, seconds: float, tokens: int = 0, trace: str) -> str:
        """Keeps the first result. If two did the same work at once, both go on with the one that was saved."""
        with self.tx(customer) as c:
            c.execute("insert into step_run (customer_id, step, key, project_id, release, input, output, output_sha, seconds, tokens, trace_id) values (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s) on conflict do nothing",
                      (customer, step, key, project, release, dumps(input), output, sha(output), seconds, tokens, trace))
            return c.execute("select output from step_run where step = %s and key = %s", (step, key)).fetchone()["output"]


def notice(c: psycopg.Connection, customer: str, project: str, kind: str, body: Any) -> None:
    """One line for the screens. Numbered under the project's row lock, so a reader that has seen line 7 never misses line 6."""
    n = c.execute("update project set notice_seq = notice_seq + 1 where id = %s returning notice_seq", (project,)).fetchone()["notice_seq"]
    c.execute("insert into notice (customer_id, project_id, seq, kind, body) values (%s,%s,%s,%s,%s)", (customer, project, n, kind, dumps(body)))
    c.execute("select pg_notify('milaan', %s)", (f"{customer}/{project}",))


def migrate(admin_url: str, app_password: str = "") -> None:
    """Makes the roles, the tables and the job tables. Safe to run again."""
    if not admin_url: raise SystemExit("MILAAN_ADMIN_URL is not set.")
    with psycopg.connect(admin_url) as c:
        c.execute("select pg_advisory_xact_lock(720101)")
        have = {r[0] for r in c.execute("select rolname from pg_roles where rolname in ('milaan_owner','milaan_app')")}
        if "milaan_owner" not in have:
            c.execute("create role milaan_owner nologin"); c.execute("grant milaan_owner to current_user")
        if "milaan_app" not in have: c.execute("create role milaan_app login")
        if app_password:   # sent already hashed, so the password never lands in the database log
            h = c.pgconn.encrypt_password(app_password.encode(), b"milaan_app", b"scram-sha-256").decode()
            c.execute(sql.SQL("alter role milaan_app password {}").format(sql.Literal(h)))
        now = c.execute("select obj_description(to_regnamespace('milaan')::oid)").fetchone()[0]
        if now is None: c.execute("create schema milaan authorization milaan_owner")
        c.execute("set local role milaan_owner"); c.execute("set local search_path = milaan")
        if now is None: c.execute(SCHEMA.read_text()); now = BASE
        while now != VERSION:
            if now not in STEPS: raise SystemExit(f"The database is at version {now}, this code needs {VERSION}, and there is no step between them.")
            c.execute(STEPS[now]); now = str(int(now) + 1)
        c.execute(sql.SQL("comment on schema milaan is {}").format(sql.Literal(VERSION))); c.execute("reset role")
    from dbos import DBOS
    DBOS.migrate(alchemy(admin_url), schema="dbos", application_role="milaan_app")


def add_customer(admin_url: str, customer: str, name: str, mode: str, auto_cap: Decimal) -> None:
    with psycopg.connect(admin_url, options="-c search_path=milaan") as c:
        c.execute("select set_config('milaan.customer', %s, true)", (customer,))
        if c.execute("insert into customer (customer_id, name) values (%s,%s) on conflict do nothing", (customer, name)).rowcount:
            c.execute("insert into customer_setting (customer_id, mode, auto_cap, auto_accept, why, who) values (%s,%s,%s,true,'first settings','milaan')", (customer, mode, auto_cap))


def add_person(admin_url: str, customer: str, login: str, name: str, role: str, token: str | None = None, admin: bool | None = None, password: str | None = None) -> None:
    with psycopg.connect(admin_url, options="-c search_path=milaan") as c:
        c.execute("select set_config('milaan.customer', %s, true)", (customer,))
        c.execute("insert into person (customer_id, login, name, role, token_sha, is_admin, password) values (%(c)s,%(l)s,%(n)s,%(r)s,%(t)s,coalesce(%(a)s, %(r)s = 'engineer'),%(p)s) on conflict (login) do update set name = excluded.name, role = excluded.role, token_sha = coalesce(excluded.token_sha, person.token_sha), "
                  "is_admin = coalesce(%(a)s, person.is_admin), password = coalesce(excluded.password, person.password), active = true where person.customer_id = excluded.customer_id",
                  {"c": customer, "l": login, "n": name, "r": role, "t": token and hashlib.sha256(token.encode()).digest(), "a": admin, "p": password})
