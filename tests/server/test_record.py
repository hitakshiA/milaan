"""The sealed record against somebody who owns the database."""
import json
import psycopg, pytest
from milaan.record import Outside, check_all, read_seals, seal_of
from milaan.store import Store

T = "0" * 32


@pytest.fixture
def book(pg, tmp_path):
    """A small record of its own, so it can be damaged."""
    import itertools, uuid
    from conftest import Server, people
    from milaan.record import Records
    admin, app = pg.database("milaan_r" + uuid.uuid4().hex[:8]); people(admin, "demo"); s = Server("", admin, app, tmp_path); store = Store(app, 2); out = Outside(tmp_path / "seals.jsonl"); r = Records(store, out)
    for i in range(12):
        with r.tx("demo") as b: b.write("prj_1", "clerk@demo", "answered", f"figure f{i}", "r0001", T, before=None if i % 2 else "", after=f"12.{i} m³ \n x")
    s.store, s.seals = store, tmp_path / "seals.jsonl"; yield s; store.close()


def cheat(s, q):
    with psycopg.connect(s.admin, options="-c search_path=milaan") as c: c.execute("set session_replication_role = replica"); c.execute(q)   # a superuser switches the guards off


def look(s, seals=True): return check_all(s.store, read_seals(s.seals) if seals else [])


def test_whole_record_passes_and_python_agrees_with_postgres(book):
    assert look(book) == [] and len(read_seals(book.seals)) == 12
    r = book.sql("select seal, seq, at, who, what, about, before, after, release, trace from record order by seq limit 1")[0]; assert r[0] == seal_of("start", "demo", "prj_1", "1", *r[2:])


def test_the_app_cannot_change_or_add_lines_itself(book):
    for q in ("update record set after = 'x'", "delete from record", "truncate record", "insert into record values ('demo','prj_1',99,'','','','',null,null,'','','')", "update step_run set output = ''", "delete from answer", "update decision set reason = 'x'"):
        with pytest.raises(psycopg.errors.InsufficientPrivilege): book.sql(q, url=book.app_url, customer="demo")
    for q in ("update record set after = 'x'", "delete from record", "truncate record"):   # not even the owner, unless the guards are switched off
        with pytest.raises(psycopg.errors.InsufficientPrivilege): book.sql(q)


REDO = "do $$ declare r record; p text := 'start'; begin for r in select * from milaan.record order by seq loop p := seal_of(p, r.customer_id, r.chain, r.seq::text, r.at, r.who, r.what, r.about, r.before, r.after, r.release, r.trace); update milaan.record set seal = p where seq = r.seq; end loop; end $$"


@pytest.mark.parametrize("name, sql, inside", [
    ("one word changed", "update record set after = '99' where seq = 5", True), ("who changed", "update record set who = 'x' where seq = 5", True), ("empty made nothing", "update record set before = null where before = '' and seq = 1", True),
    ("a line removed", "delete from record where seq = 5", True), ("two lines swapped", "update record set seq = case seq when 4 then 5 when 5 then 4 else seq end where seq in (4, 5)", None),
    ("the last lines cut off", "delete from record where seq > 9", False), ("everything removed", "delete from record", False), ("changed, and the whole chain made again", "update record set after = '99' where seq = 5;" + REDO, False)])
def test_every_edit_is_found(book, name, sql, inside):
    if inside is None:
        cheat(book, "alter table record drop constraint record_pkey"); inside = True
    cheat(book, sql); assert look(book), name
    assert bool(look(book, seals=False)) is inside, "found without the outside file?"   # shows what the outside file is for


def test_saved_readings_answers_and_decisions_are_covered(server, clerk, engineer):
    cu = server.customer(); c, e = server.as_(f"clerk@{cu}"), server.as_(f"engineer@{cu}"); pid = c.full(); q = c.get(f"/projects/{pid}/questions")[0]; c.post(f"/questions/{q['id']}/answer", {"text": "6905"}); e.post(f"/lines/{c.lines(pid)['5']['id']}/decision", {"decision": "pay", "reason": "ok"})
    store = Store(server.app_url, 2); seals = read_seals(server.folder / "seals.jsonl"); mine = lambda: [b for b in check_all(store, seals) if b.startswith(cu)]
    try:
        assert mine() == []
        for change, back in (("update answer set text = '6906' where customer_id = '%s'", "update answer set text = '6905' where customer_id = '%s'"), ("update decision set reason = 'x' where customer_id = '%s'", "update decision set reason = 'ok' where customer_id = '%s'"),
                             ("update step_run set output = output || ' ' where customer_id = '%s' and step = 'read'", "update step_run set output = rtrim(output) where customer_id = '%s' and step = 'read'")):
            cheat(server, change % cu); assert mine(), change; cheat(server, back % cu); assert mine() == []
    finally: store.close()


def test_command_line(book, monkeypatch, capsys):
    from milaan import record, settings
    monkeypatch.setenv("MILAAN_DB_URL", book.app_url); monkeypatch.setenv("MILAAN_SEAL_FILE", str(book.seals)); monkeypatch.delenv("MILAAN_FAKE_LOG", False); settings.settings.cache_clear()
    with pytest.raises(SystemExit) as x: record.main([])
    assert x.value.code == 0; cheat(book, "update record set after = '1' where seq = 3")
    with pytest.raises(SystemExit) as x: record.main([])
    assert x.value.code == 1 and "line 3 was changed" in capsys.readouterr().out; settings.settings.cache_clear()


def test_seal_file_catches_up_after_a_crash_but_never_forgets(book, tmp_path):
    from milaan.record import Records
    lines = book.seals.read_text().splitlines(); book.seals.write_text("\n".join(lines[:8]) + "\n" + lines[8][:30])   # died while writing
    Records(book.store, Outside(book.seals)).catch_up(); assert json.loads(book.seals.read_text().splitlines()[-1])["seq"] == 12 and look(book) == []
