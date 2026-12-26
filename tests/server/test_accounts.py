"""Signing in with a name and a password, sessions, keys, and the people of an office."""
import os, subprocess, sys
import httpx, pytest


class Tab:
    def __init__(self, base, token=None): self.http = httpx.Client(base_url=base + "/api", timeout=30, headers={"Authorization": f"Bearer {token}"} if token else {})
    def __call__(self, method, path, body=None, status=200):
        r = self.http.request(method, path, json=body); assert r.status_code == status, (path, r.status_code, r.text[:300]); return r.json() if r.content else None


GOOD = "river stones and tea"
FIRST = {"office": "Ward 12 works", "name": "Asha", "login": "Asha", "password": GOOD}


@pytest.fixture(scope="module")
def make(pg, tmp_path_factory):
    """Servers with real sign-in on an empty database, as after a fresh installation."""
    from conftest import N, Proc
    made = []
    def one():
        admin, app = pg.database(f"accounts_{next(N)}"); made.append(Proc(admin, app, tmp_path_factory.mktemp("accounts"), AUTH="token", ROLE="api").start()); return made[-1]
    yield one
    for p in made: p.kill()


@pytest.fixture(scope="module")
def web(make): p = make(); Tab(p.base)("POST", "/setup", FIRST, 201); return p


def test_from_an_empty_machine_to_a_working_office(make):
    web = make(); new = Tab(web.base); assert new("GET", "/start") == {"auth": "token", "setup": True, "saved": False}; new("GET", "/projects", status=401)
    first = FIRST
    assert new("POST", "/setup", {**first, "password": "short"}, 422)["code"] == "short_password" and new("POST", "/setup", {**first, "login": "a b"}, 422)["code"] == "bad_login"
    got = new("POST", "/setup", first, 201); assert got["login"] == "asha" and got["is_admin"] and got["role"] == "engineer"
    assert Tab(web.base)("GET", "/start")["setup"] is False and Tab(web.base)("POST", "/setup", {**first, "login": "thief"}, 409)["code"] == "already_set_up"
    a = Tab(web.base, got["token"]); assert a("GET", "/me")["name"] == "Asha" and a("GET", "/projects") == [] and a("GET", "/office")["name"] == "Ward 12 works"

    b = a("POST", "/office/people", {"login": "ravi", "name": "Ravi", "role": "clerk"}, 201); a("POST", "/office/people", {"login": "Ravi", "name": "Other", "role": "clerk"}, 409)
    r = Tab(web.base); in_ = r("POST", "/sign-in", {"login": "ravi", "password": b["first_password"]}); assert in_["must_change"]
    r = Tab(web.base, in_["token"]); assert r("GET", "/projects", status=403)["code"] == "choose_password"
    r("POST", "/me/password", {"old": "wrong", "new": GOOD}, 403); r("POST", "/me/password", {"old": b["first_password"], "new": GOOD}); assert r("GET", "/projects") == []
    r("GET", "/office/people", status=403); r("POST", "/office/people", {"login": "x1", "name": "X", "role": "clerk"}, 403)
    assert {p["login"]: (p["role"], p["is_admin"], p["active"]) for p in a("GET", "/office/people")} == {"asha": ("engineer", True, True), "ravi": ("clerk", False, True)}
    assert "password" not in str(a("GET", "/office/people")).replace("must_change", "") and "scrypt" not in str(a("GET", "/office/people"))

    a("POST", "/office/people/asha", {"active": False}, 409); a("POST", "/office/people/asha", {"is_admin": False}, 409)
    a("POST", "/office/people/ravi", {"active": False}); r("GET", "/me", status=401); assert Tab(web.base)("POST", "/sign-in", {"login": "ravi", "password": GOOD}, 401)["code"] == "wrong_password"
    a("POST", "/office/people/ravi", {"active": True}); r = Tab(web.base, Tab(web.base)("POST", "/sign-in", {"login": "ravi", "password": GOOD})["token"]); r("GET", "/me")
    n = a("POST", "/office/people/ravi", {"new_password": True})["first_password"]; r("GET", "/me", status=401); assert Tab(web.base)("POST", "/sign-in", {"login": "ravi", "password": n})["must_change"]


def test_sessions_and_keys(web):
    one, two = (Tab(web.base)("POST", "/sign-in", {"login": "asha", "password": GOOD, "keep": k})["token"] for k in (True, False)); a, b = Tab(web.base, one), Tab(web.base, two)
    a("DELETE", "/session", status=204); a("GET", "/me", status=401); b("GET", "/me")
    c = Tab(web.base, Tab(web.base)("POST", "/sign-in", {"login": "asha", "password": GOOD})["token"]); assert c("DELETE", "/me/sessions")["ended"] >= 1; b("GET", "/me", status=401); c("GET", "/me")
    k = c("POST", "/keys", {"name": "Accounts program"}, 201); prog = Tab(web.base, k["key"]); assert prog("GET", "/projects") == [] and k["key"].startswith("mil_")
    assert [x["name"] for x in c("GET", "/keys")] == ["Accounts program"] and k["key"] not in str(c("GET", "/keys")); c("DELETE", "/me/sessions"); prog("GET", "/me")
    c("DELETE", f"/keys/{k['id']}", status=204); prog("GET", "/me", status=401); c("DELETE", f"/keys/{k['id']}", status=404)


def test_guessing_is_slowed_down(web):
    t = Tab(web.base)
    for _ in range(6): t("POST", "/sign-in", {"login": "nobody-here", "password": "guess"}, 401)
    assert t("POST", "/sign-in", {"login": "nobody-here", "password": "guess"}, 429)["code"] == "too_many_tries"; t("POST", "/sign-in", {"login": "asha", "password": GOOD})


def test_a_picture_opens_with_the_cookie_and_nothing_else_does(web):
    h = httpx.Client(base_url=web.base + "/api", timeout=30); assert h.post("/sign-in", json={"login": "asha", "password": GOOD}).status_code == 200
    assert h.get("/projects").status_code == 200 and h.post("/projects", json={"name": "from another page"}).status_code == 401


def test_only_hashes_are_kept(web):
    import psycopg
    with psycopg.connect(web.admin) as c: text = str(c.execute("select * from milaan.person").fetchall()) + str(c.execute("select * from milaan.session").fetchall())
    assert GOOD not in text and "scrypt$" in text
