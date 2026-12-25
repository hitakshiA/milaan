"""Who may come in: names and passwords, sessions, keys for other programs, and the people of an office. Passwords and tokens are only ever stored as hashes."""
from __future__ import annotations
import hashlib, hmac, re, secrets, threading, time
from collections import defaultdict, deque
from datetime import datetime, timedelta, timezone
import psycopg
from .jobs.policy import Problem
from .record import Records
from .store import Store

HOURS, DAYS = 12, 30             # a session on a shared computer, and one where the person asked to stay signed in
TRIES, FROM, WINDOW = 6, 60, 900 # wrong passwords for one name, and from one address (a whole office may share one), within so many seconds
NO_TRACE = "0" * 31 + "1"
COST = {"n": 2 ** 15, "r": 8, "p": 1, "maxmem": 2 ** 26, "dklen": 32}
LOGIN = re.compile(r"[a-z0-9][a-z0-9._@+-]{1,79}")


def dated(rows: list[dict]) -> list[dict]: return [{k: v.isoformat() if isinstance(v, datetime) else v for k, v in r.items()} for r in rows]


def digest(token: str) -> bytes: return hashlib.sha256(token.encode()).digest()


def seal(password: str) -> str:
    salt = secrets.token_bytes(16); return f"scrypt${salt.hex()}${hashlib.scrypt(password.encode(), salt=salt, **COST).hex()}"


def fits(password: str, kept: str) -> bool:
    _, salt, want = kept.split("$"); return hmac.compare_digest(hashlib.scrypt(password.encode(), salt=bytes.fromhex(salt), **COST).hex(), want)


NOBODY = seal(secrets.token_hex(16))      # compared with when the name is unknown, so that a made-up name takes just as long


def good_login(text: str) -> str:
    login = text.strip().lower()
    if not LOGIN.fullmatch(login): raise Problem(422, "bad_login", "A sign-in name has 2 to 80 small letters, digits, dots, dashes or an @.")
    return login


def good_password(password: str, login: str) -> str:
    if len(password) < 10: raise Problem(422, "short_password", "Choose a password of at least 10 characters. A few words in a row are fine.")
    if len(password) > 200: raise Problem(422, "long_password", "This password is longer than 200 characters.")
    if len(set(password)) < 4 or password.lower() in (login, login[::-1], "1234567890", "password123", "0123456789"): raise Problem(422, "easy_password", "This password is too easy to guess. Choose another one.")
    return password


class Brake:
    """Slows down guessing. Kept in memory: a restart forgets it, a guesser does not get to restart us."""
    def __init__(self): self.seen: dict[str, deque] = defaultdict(deque); self.lock = threading.Lock()

    def check(self, *keys: str) -> None:
        now = time.monotonic()
        with self.lock:
            for k in keys:
                q = self.seen[k]
                while q and now - q[0] > WINDOW: q.popleft()
                if len(q) >= (FROM if k.startswith("from:") else TRIES): raise Problem(429, "too_many_tries", f"Too many wrong passwords. Try again in {max(1, round((WINDOW - now + q[0]) / 60))} minutes, or ask your administrator for a new one.")
            if len(self.seen) > 10000: self.seen.clear()

    def wrong(self, *keys: str) -> None:
        with self.lock:
            for k in keys: self.seen[k].append(time.monotonic())

    def right(self, *keys: str) -> None:
        with self.lock:
            for k in keys: self.seen.pop(k, None)


class Accounts:
    def __init__(self, store: Store, records: Records, release: str): self.store, self.records, self.rid, self.brake = store, records, release, Brake()

    def _say(self, b, who: str, what: str, about: str, after: str | None = None, before: str | None = None) -> None: b.write("customer", who, what, about, self.rid, NO_TRACE, before=before, after=after)

    # ---- the first person

    def nobody_yet(self) -> bool:
        with self.store.pool.connection() as c: return c.execute("select nobody_yet() n").fetchone()["n"]

    def setup(self, office: str, name: str, login: str, password: str) -> dict:
        login = good_login(login); good_password(password, login); customer = re.sub(r"[^a-z0-9]+", "-", office.lower()).strip("-")[:40].strip("-") or "office"
        try:
            with self.store.pool.connection() as c: c.execute("select first_person(%s,%s,%s,%s,%s)", (customer, office.strip(), login, name.strip(), seal(password)))
        except psycopg.errors.UniqueViolation: raise Problem(409, "already_set_up", "Milaan is already set up. Please sign in.")
        with self.records.tx(customer) as b: self._say(b, login, "set_up", f"office {customer}", after=office.strip())
        return self.enter(customer, login, False)

    # ---- in and out

    def sign_in(self, login: str, password: str, keep: bool, where: str) -> dict:
        login = login.strip().lower(); keys = (f"name:{login}", f"from:{where}"); self.brake.check(*keys)
        with self.store.pool.connection() as c: p = c.execute("select * from password_of(%s)", (login,)).fetchone()
        if not fits(password, p["password"] if p else NOBODY) or p is None: self.brake.wrong(*keys); raise Problem(401, "wrong_password", "This name and password don't belong together.")
        self.brake.right(*keys); return self.enter(p["customer_id"], login, keep)

    def enter(self, customer: str, login: str, keep: bool) -> dict:
        token = secrets.token_urlsafe(32); ends = datetime.now(timezone.utc) + (timedelta(days=DAYS) if keep else timedelta(hours=HOURS))
        with self.store.tx(customer) as c: c.execute("insert into session (customer_id, id, login, kind, name, token_sha, ends_at, seen_at) values (%s,%s,%s,'screen','',%s,%s,now())", (customer, "ses_" + secrets.token_hex(8), login, digest(token), ends))
        return {"token": token, "ends_at": ends.isoformat(), **self.me(self.store.whoami(token=token))}

    @staticmethod
    def me(who: dict) -> dict: return {k: who[k] for k in ("login", "name", "role", "is_admin", "must_change")}

    def leave(self, who: dict, others: bool = False) -> int:
        """Ends this session, or every other one of this person."""
        with self.store.tx(who["customer_id"]) as c:
            if others: return c.execute("update session set gone_at = now() where login = %s and kind = 'screen' and gone_at is null and id <> coalesce(%s, '')", (who["login"], who["session"])).rowcount
            return c.execute("update session set gone_at = now() where id = %s and kind = 'screen' and gone_at is null", (who["session"],)).rowcount

    def change_password(self, who: dict, old: str, new: str) -> None:
        key = f"name:{who['login']}"; self.brake.check(key)
        with self.store.pool.connection() as c: p = c.execute("select * from password_of(%s)", (who["login"],)).fetchone()
        if p and not fits(old, p["password"]): self.brake.wrong(key); raise Problem(403, "wrong_password", "The password you use now is not right.")
        good_password(new, who["login"])
        if p and old == new: raise Problem(422, "same_password", "This is the password you have now. Choose another one.")
        with self.records.tx(who["customer_id"]) as b:
            b.c.execute("update person set password = %s, must_change = false where login = %s", (seal(new), who["login"])); self._say(b, who["login"], "password", f"person {who['login']}")
        self.leave(who, others=True)

    # ---- the people of the office

    def people(self, customer: str) -> list[dict]:
        with self.store.tx(customer) as c:
            return dated(c.execute("select p.login, p.name, p.role, p.is_admin, p.active, p.must_change, p.at, (select max(s.seen_at) from session s where s.login = p.login) seen_at from person p order by p.active desc, p.name").fetchall())

    def _admins(self, c, but: str) -> int: return c.execute("select count(*) n from person where is_admin and active and login <> %s", (but,)).fetchone()["n"]

    def add(self, who: dict, login: str, name: str, role: str, admin: bool) -> dict:
        """A new person with a first password, shown once. The person has to choose an own one at the first sign-in."""
        login = good_login(login); first = "-".join(secrets.token_hex(2) for _ in range(4))
        try:
            with self.records.tx(who["customer_id"]) as b:
                b.c.execute("insert into person (customer_id, login, name, role, is_admin, password, must_change) values (%s,%s,%s,%s,%s,%s,true)", (who["customer_id"], login, name.strip(), role, admin, seal(first)))
                self._say(b, who["login"], "person_added", f"person {login}", after=f"{name.strip()}, {role}{', administrator' if admin else ''}")
        except psycopg.errors.UniqueViolation: raise Problem(409, "name_taken", f"Somebody already signs in as {login}. Choose another name.")
        return {"login": login, "first_password": first}

    def change(self, who: dict, login: str, *, name: str | None = None, role: str | None = None, admin: bool | None = None, active: bool | None = None, new_password: bool = False) -> dict:
        cu = who["customer_id"]; first = "-".join(secrets.token_hex(2) for _ in range(4)) if new_password else None
        with self.records.tx(cu) as b:
            c = b.c; c.execute("select pg_advisory_xact_lock(hashtextextended(%s, 0))", ("people/" + cu,)); p = c.execute("select login, name, role, is_admin, active from person where login = %s", (login,)).fetchone()
            if p is None: raise Problem(404, "not_found", "There is no such person in this office.")
            new = {"name": (name or p["name"]).strip(), "role": role or p["role"], "is_admin": p["is_admin"] if admin is None else admin, "active": p["active"] if active is None else active}
            if p["is_admin"] and p["active"] and not (new["is_admin"] and new["active"]) and not self._admins(c, login): raise Problem(409, "last_admin", "This is the only administrator. Make somebody else one first.")
            c.execute("update person set name = %(name)s, role = %(role)s, is_admin = %(is_admin)s, active = %(active)s where login = %(l)s", {**new, "l": login})
            if first: c.execute("update person set password = %s, must_change = true, token_sha = null where login = %s", (seal(first), login))
            if first or not new["active"]: c.execute("update session set gone_at = now() where login = %s and gone_at is null and (kind = 'screen' or not %s)", (login, new["active"]))
            show = lambda x: f"{x['name']}, {x['role']}{', administrator' if x['is_admin'] else ''}{'' if x['active'] else ', shut out'}"
            self._say(b, who["login"], "person_changed", f"person {login}", before=show(p), after=show(new) + (", new first password" if first else ""))
        return {"login": login, "first_password": first}

    # ---- keys for other programs

    def keys(self, who: dict) -> list[dict]:
        with self.store.tx(who["customer_id"]) as c: return dated(c.execute("select id, login, name, at, seen_at from session where kind = 'key' and gone_at is null and (login = %s or %s) order by at desc", (who["login"], who["is_admin"])).fetchall())

    def new_key(self, who: dict, name: str) -> dict:
        """A key may do what its owner may do. It is shown once."""
        token, kid = "mil_" + secrets.token_urlsafe(32), "key_" + secrets.token_hex(8)
        with self.records.tx(who["customer_id"]) as b:
            b.c.execute("insert into session (customer_id, id, login, kind, name, token_sha) values (%s,%s,%s,'key',%s,%s)", (who["customer_id"], kid, who["login"], name.strip(), digest(token))); self._say(b, who["login"], "key_made", f"key {kid}", after=name.strip())
        return {"id": kid, "name": name.strip(), "key": token}

    def drop_key(self, who: dict, kid: str) -> None:
        with self.records.tx(who["customer_id"]) as b:
            if not b.c.execute("update session set gone_at = now() where id = %s and kind = 'key' and gone_at is null and (login = %s or %s)", (kid, who["login"], who["is_admin"])).rowcount: raise Problem(404, "not_found", "There is no such key.")
            self._say(b, who["login"], "key_taken_back", f"key {kid}")
