"""The evaluation has to say who read, has to notice what changed or is missing, and a fresh run of the search test has to work (results/evaluate.py). No graphics card and no download: a small server plays Patram and the helpers."""
import base64, json, os, shutil, stat, subprocess, sys, threading, zipfile
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest

ROOT = Path(__file__).parents[2]; sys.path[:0] = [str(ROOT / "results"), str(ROOT / "results/city")]
import claims, evaluate as E

PUBLISHED = json.loads((ROOT / "results/numbers.json").read_text())
# the columns of OHR-Bench_v2.parquet at the version get.py fetches, read from the file on 26 December 2026
COLUMNS = ["domain", "doc_name", "page_idx", "gt_text", *(f"semantic_noise_{m}_{k}" for m in ("GOT", "MinerU", "Qwen2.5-VL") for k in ("mild", "moderate", "severe")), *(f"formatting_noise_{k}" for k in ("mild", "moderate", "severe"))]
WEIGHTS = {"patram": {"sha256": "a" * 64}, "finder": {"sha256": "f" * 64}}


@pytest.fixture
def models(monkeypatch, tmp_path):
    """Patram and the helpers, as far as the evaluation asks them. .asked holds the questions, .root what /v1/models says about the model."""
    class Answer(BaseHTTPRequestHandler):
        def log_message(self, *a): pass
        def say(self, d): b = json.dumps(d).encode(); self.send_response(200); self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)
        def do_GET(self): self.say({"data": [{"id": "patram", "root": S.root}]})
        def do_POST(self):
            import numpy as np
            d = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            if self.path == "/embed": V = np.array([[len(t) % 7 + 1, t.count("a"), t.count("e"), 1] for t in d["texts"]], np.float16); self.say({"vectors": base64.b64encode(V.tobytes()).decode(), "n": len(V), "size": 4})
            elif self.path == "/rerank": self.say({"scores": [len(t) % 5 for t in d["texts"]]})
            else: q = d["messages"][0]["content"][1]["text"]; S.asked.append(q); self.say({"choices": [{"message": {"content": f"A page about steel and cement.\u2028It was read for: {q}"}, "finish_reason": S.finish}], "usage": {"completion_tokens": 9}})
    S = ThreadingHTTPServer(("127.0.0.1", 0), Answer); S.root, S.asked, S.finish = "/model", [], "stop"; threading.Thread(target=S.serve_forever, daemon=True).start(); S.url = f"http://127.0.0.1:{S.server_port}"; (tmp_path / "weights.json").write_text(json.dumps(WEIGHTS | {"note": "full"}))
    for k, v in {"PATRAM": S.url, "HELPERS": S.url, "MILAAN_WEIGHTS": str(tmp_path / "weights.json"), "MILAAN_BENCH": str(tmp_path / "bench")}.items(): monkeypatch.setenv(k, v)
    for k in ("READER", "PATRAM_2", "ASK"): monkeypatch.delenv(k, raising=False)
    yield S
    S.shutdown(); S.server_close()


def note(tmp_path: Path, name: str, **more) -> None: (tmp_path / "weights.json").write_text(json.dumps(WEIGHTS | more | {"note": name}))


# ---------- who reads

def test_the_run_carries_the_name_of_the_reader(models, monkeypatch, tmp_path):
    seen = {}
    for size, name in (("full", "tuned"), ("published", "published"), ("fp8", "fp8"), ("4bit", "4bit")): note(tmp_path, size); monkeypatch.setenv("READER", size); r = E.Run(["gpu"]); assert r.name == r.first == name; seen[name] = r.out
    assert len(set(seen.values())) == 4 and all(o.parent == ROOT / "results/out" and o.name.startswith(n + "-") for n, o in seen.items())
    note(tmp_path, "full", patram={"sha256": "b" * 64}); monkeypatch.setenv("READER", "full"); assert E.Run(["gpu"]).out != seen["tuned"]      # the same name, other weights
    assert E.Run([]).out == ROOT / "results/out/latest"


@pytest.mark.parametrize("said,weights,root,why", [("published", "full", "/model", "not certain"), ("", "", "/model", "Nobody says"), ("full", "full", "bharatgenai/Patram1.5-7B", "not certain"), ("both", "both", "/model", "PATRAM_2 does not say")])
def test_a_reader_nobody_can_name_is_not_measured(models, monkeypatch, tmp_path, said, weights, root, why):
    note(tmp_path, weights); monkeypatch.setenv("READER", said); models.root = root
    with pytest.raises(SystemExit, match=why): E.Run(["gpu"])


def test_without_the_hashes_of_the_weights_nothing_is_measured(models, monkeypatch, tmp_path):
    (tmp_path / "weights.json").unlink(); monkeypatch.setenv("READER", "full")
    with pytest.raises(SystemExit, match="holds the hashes"): E.Run(["gpu"])


def test_two_readers_are_measured_as_the_product_uses_them(models, monkeypatch, tmp_path):
    note(tmp_path, "both", patram_2={"sha256": "c" * 64}); monkeypatch.setenv("PATRAM_2", models.url + "/second"); r = E.Run(["gpu", "city"], tmp_path / "out"); assert (r.name, r.first) == ("both", "published") and r.product["MILAAN_PATRAM_2"] == models.url + "/second"
    done = []; monkeypatch.setattr(E.Run, "do", lambda self, *a, env=None, **k: done.append((a, env)) or ""); monkeypatch.setattr("table.count", lambda s, run, folder=None: {"figures": 1}); r.log = open(os.devnull, "w"); N = E.city(r)
    read = [(a, env) for a, env in done if a[0].endswith("city/read.py")]; assert len(read) == 3 and all(env["MILAAN_PATRAM_2"].endswith("/second") for _, env in read)
    assert set(N["city"]["anew"]) == {"both"} and r.made["city.anew.both"] == (E.ANEW, "both") and all(str(a[-1]).startswith("both=") for a, _ in done if a[1:2] == ("make",))
    with pytest.raises(SystemExit, match="only measured as both"): note(tmp_path, "full"); E.Run(["gpu"])


@pytest.mark.parametrize("reader,second", [("both", "http://127.0.0.1:8000/second"), ("full", "")])
def test_measure_opens_the_second_copy(tmp_path, reader, second):
    """The function measure of milaan.sh, with stand-ins for docker, curl, uv and the evaluation."""
    shutil.copy(ROOT / "milaan.sh", tmp_path); (tmp_path / ".env").write_text(f"MILAAN_READER={reader}\nWEIGHTS=/w\n"); (tmp_path / "bin").mkdir(); (tmp_path / "results").mkdir()
    for f, t in {"bin/docker": "echo x", "bin/curl": "exit 0", "bin/uv": "exit 0", "results/reproduce.sh": 'echo "$PATRAM|$PATRAM_2|$HELPERS|$READER|$MILAAN_WEIGHTS|$*"'}.items(): (tmp_path / f).write_text(f"#!/bin/sh\n{t}\n"); (tmp_path / f).chmod(0o755)
    out = subprocess.run(["bash", str(tmp_path / "milaan.sh"), "measure", "city"], capture_output=True, text=True, env=os.environ | {"PATH": f"{tmp_path}/bin:{os.environ['PATH']}"}, timeout=60); assert f"http://127.0.0.1:8000|{second}|http://127.0.0.1:8100|{reader}|/w/weights.json|gpu city" in out.stdout, out.stdout + out.stderr
    assert "patram2:8000" in (ROOT / "deploy/measure.Caddyfile").read_text() and "/second/*" in (ROOT / "deploy/measure.Caddyfile").read_text()


def test_new_answers_stand_under_the_name_of_their_reader(models, monkeypatch, tmp_path):
    import gzip
    note(tmp_path, "4bit"); r = E.Run(["gpu"], tmp_path / "out"); A = json.loads(gzip.decompress((ROOT / "results/raw/weather/answers.json.gz").read_bytes())); (r.kept("weather", "results/bench/weather.py", "results/raw/weather/pieces.json.gz") / "weather.json").write_text(json.dumps(A["published"])); r.log = open(os.devnull, "w"); N = E.handwriting(r)["handwriting"]
    assert N["4bit"] == N["published"] != N["tuned"] and "now" not in N and r.made["handwriting.4bit"] == (E.ANEW, "4bit") and r.made["handwriting.tuned"] == (E.AGAIN, "tuned")
    assert r.named(E.ANEW, "4bit", {"receipts": {"held": 1}}) == {"receipts": {"4bit": {"held": 1}}} and r.named(E.ANEW, "tuned", {"receipts": {"held": 1}}) == {"receipts": {"held": 1}}


# ---------- the search test

def test_the_search_test_asks_the_set_only_for_its_own_columns(models, monkeypatch, tmp_path):
    """Without the public set: which commands does a fresh run give?"""
    monkeypatch.setenv("READER", "full"); r = E.Run(["gpu"], tmp_path / "out"); r.out.mkdir(); done = []
    def do(self, *a, **k):
        done.append(list(map(str, a)))
        if a[0].endswith("ohr_read.py"): Path(a[1]).write_text(json.dumps({"doc": "d", "page": 0, "text": a[5]}) + "\n")
        if a[0].endswith("ohr_search.py"): Path(a[2]).write_text("")
        return ""
    monkeypatch.setattr(E.Run, "do", do); r.log = open(os.devnull, "w"); E.search(r); read = [a for a in done if a[0].endswith("ohr_read.py")]; find = [a for a in done if a[0].endswith("ohr_search.py")]
    assert [a[5] for a in read] == ["text", "markdown", "html", "json", "label"] and len({a[1] for a in read}) == 5 and len(find) == 2 and "far=1" in find[0] and "far=1" not in find[1]
    for a in find:
        assert [x[4:] for x in a if x.startswith("col:")] == ["gt_text"] and {x[4:] for x in a if x.startswith("col:")} <= set(COLUMNS); forms = dict(x.split("=") for x in a[3:] if "=" in x and not x.startswith(("only=", "far=")))
        assert list(forms) == ["tuned", "tuned_markdown", "tuned_html", "tuned_json", "tuned_label", "tuned_text_label"] and all(Path(f).exists() for f in forms.values())
    assert json.loads(Path(forms["tuned_text_label"]).read_text())["text"] == "label\n\ntext"


def bench(to: Path) -> None:
    """Two documents of three empty pages, with the real column names, and a question for every page."""
    pa, pq = pytest.importorskip("pyarrow"), pytest.importorskip("pyarrow.parquet"); import pypdfium2 as pdfium
    (to / "ohr").mkdir(parents=True); P = [(k, f"{k}/paper", n) for k in ("finance", "law") for n in range(3)]; word = ["steel", "cement", "sand", "brick", "pipe", "road"]
    pq.write_table(pa.Table.from_pylist([{c: {"domain": k, "doc_name": d, "page_idx": n}.get(c, f"This page is about {word[i]}.") for c in COLUMNS} for i, (k, d, n) in enumerate(P)]), to / "ohr/OHR-Bench_v2.parquet")
    (to / "ohr/qas_v2.json").write_text(json.dumps([{"ID": str(i), "doc_name": d, "evidence_page_no": n, "questions": f"Which page is about {word[i]}?", "evidence_source": "text"} for i, (_, d, n) in enumerate(P)]))
    with zipfile.ZipFile(to / "ohr/pdfs.zip", "w") as z:
        for d in ("finance/paper", "law/paper"):
            x = pdfium.PdfDocument.new(); [x.new_page(200, 280) for _ in range(3)]; x.save(to / "one.pdf"); z.write(to / "one.pdf", d + ".pdf")


def no_download(monkeypatch) -> None: do = E.Run.do; monkeypatch.setattr(E.Run, "do", lambda self, *a, **k: "" if a[0].endswith("get.py") else do(self, *a, **k))


@pytest.mark.parametrize("reader", ["published", "full"])
def test_a_fresh_search_run_from_the_pages_to_the_numbers(models, monkeypatch, tmp_path, reader):
    """The whole path in processes of their own: pages drawn, asked in five forms, searched twice, counted. Needs pyarrow: uv run --with pyarrow --extra engine python -m pytest tests/results"""
    bench(tmp_path / "bench"); note(tmp_path, reader); no_download(monkeypatch); assert E.main(["gpu", "only=search", f"out={tmp_path / 'out'}"]) == 0
    N = json.loads((tmp_path / "out/numbers.json").read_text()); made = json.loads((tmp_path / "out/steps.json").read_text())["search"]["made"]; report = (tmp_path / "out/report.md").read_text(); fresh = {g for g, (how, _) in made.items() if how == E.ANEW}
    assert sorted(set(models.asked)) == sorted(["Extract all text from this page.", "Parse this document to Markdown.", "Parse this document to HTML.", "Parse this document to JSON.", "Write one line for a search index of this page: its title, what it is about, and the ten most important names, words and figures on it."]) and len(models.asked) == 5 * 6
    if reader == "published": assert set(N) == {k for k in PUBLISHED if k.startswith("search.")} and fresh == {f"search.{n}.{t}" for n in (210, 8561) for t in ("text", "markdown", "html", "json", "label", "text_label")} and made["search.210.tuned"] == [E.QUOTED, "tuned"]
    else: assert fresh == {f"search.{n}.tuned{t}" for n in (210, 8561) for t in ("", "_markdown", "_html", "_json", "_label", "_text_label")} and made["search.210.markdown"] == [E.QUOTED, "published"]
    assert f"| {'published' if reader == 'published' else 'tuned'} | read anew |" in report and "| the text of the set | counted again |" in report and all(json.loads(l)["pages"] == 6 for l in (tmp_path / "out/far.jsonl").read_text().splitlines() if "pages" in l)
    n = len(models.asked); assert E.main(["gpu", "only=search", f"out={tmp_path / 'out'}"]) == 0 and len(models.asked) == n


def test_a_page_without_an_answer_ends_the_step(models, monkeypatch, tmp_path):
    bench(tmp_path / "bench"); no_download(monkeypatch); models.finish = "error"; assert E.main(["gpu", "only=search", f"out={tmp_path / 'out'}"]) == 1 and "6 pages got no answer" in (tmp_path / "out/logs/search.txt").read_text()


def test_a_column_the_set_does_not_have_is_said(models, tmp_path):
    bench(tmp_path / "bench"); p = subprocess.run([sys.executable, str(ROOT / "results/bench/ohr_search.py"), models.url, str(tmp_path / "o.jsonl"), "col:markdown"], capture_output=True, text=True); assert p.returncode == 1 and "has no column markdown" in p.stderr


# ---------- what an earlier run may be used for

def small(monkeypatch, tmp_path: Path) -> tuple[Path, list[str]]:
    """A repository of a few files with two steps, each with its own input."""
    T = tmp_path / "repo"; ran: list[str] = []
    for f in ("milaan/reader/prompts.py", "results/evaluate.py", "results/bench/lang.py", "results/raw/lang/a.jsonl", "results/raw/cord/a.jsonl"): (T / f).parent.mkdir(parents=True, exist_ok=True); (T / f).write_text("1")
    (T / "deploy").mkdir(); shutil.copy(ROOT / "deploy/weights.lock", T / "deploy"); step = lambda n: (lambda r: ran.append(n) or r.by(E.AGAIN, "tuned", n) or {n: {"right": 1}}, n, (f"results/raw/{n}",))
    monkeypatch.setattr(E, "ROOT", T); monkeypatch.setattr(E, "STEPS", {n: step(n) for n in ("lang", "cord")}); return T, ran


@pytest.mark.parametrize("change,again", [("", []), ("results/raw/lang/a.jsonl", ["lang"]), ("milaan/reader/prompts.py", ["lang", "cord"]), ("results/bench/lang.py", ["lang", "cord"])])
def test_a_step_is_only_taken_over_when_nothing_it_rests_on_changed(monkeypatch, tmp_path, change, again):
    T, ran = small(monkeypatch, tmp_path); run = lambda *w: E.main([f"out={tmp_path / 'out'}", "only=lang,cord", *w]); run(); assert ran == ["lang", "cord"]; ran.clear()
    if change: (T / change).write_text("2")
    run(); assert ran == again


def test_another_mode_or_other_weights_run_every_step_again(models, monkeypatch, tmp_path):
    _, ran = small(monkeypatch, tmp_path); monkeypatch.setattr(E.Run, "do", lambda self, *a, **k: ""); run = lambda *w: E.main([f"out={tmp_path / 'out'}", "only=lang,cord", *w]); steps = lambda: (ran.copy(), ran.clear())[0]
    run(); assert steps() == ["lang", "cord"]; run("gpu"); assert steps() == ["lang", "cord"]; run("gpu"); assert steps() == []
    note(tmp_path, "full", patram={"sha256": "b" * 64}); run("gpu"); assert steps() == ["lang", "cord"]


def test_an_old_step_does_not_slip_into_a_run_of_other_steps(monkeypatch, tmp_path):
    T, ran = small(monkeypatch, tmp_path); E.main([f"out={tmp_path / 'out'}", "only=lang,cord"]); (T / "results/raw/lang/a.jsonl").write_text("2"); E.main([f"out={tmp_path / 'out'}", "only=cord"]); assert set(json.loads((tmp_path / "out/numbers.json").read_text())) == {"cord.right"}


def test_new_readings_of_other_code_get_a_folder_of_their_own(models, monkeypatch, tmp_path):
    T, _ = small(monkeypatch, tmp_path); r = E.Run(["gpu"]); a = r.kept("lang", "results/bench/lang.py"); assert a == r.kept("lang", "results/bench/lang.py") and a.parent.name == r.who; (T / "results/bench/lang.py").write_text("2"); assert r.kept("lang", "results/bench/lang.py") != a


def test_the_fingerprint_takes_seconds():
    import time
    t = time.time(); r = E.Run([]); [r.mark(s) for s in E.STEPS]; assert time.time() - t < 5
    for s, (_, _, files) in E.STEPS.items(): assert all(E.here(f) for f in files), f"{s}: an input is not there: {files}"


# ---------- a number that is missing

def complete(monkeypatch, tmp_path: Path) -> Path:
    """A run whose one step gives all published numbers, and one sentence that rests on one of them."""
    (t := tmp_path / "text.md").write_text(f"The first test has {PUBLISHED['city.first.blind.right']:,} right figures.\n"); monkeypatch.setattr(claims, "patterns", lambda *a: [(t, "has {city.first.blind.right:n} right figures")])
    monkeypatch.setattr(E, "STEPS", {"all": (lambda r: r.by(E.AGAIN, "tuned", *{k.split(".")[0] for k in PUBLISHED}) or dict(PUBLISHED), "Everything", ())}); return tmp_path / "out"


def test_a_number_taken_out_of_a_finished_run_ends_the_next_one_with_1(monkeypatch, tmp_path):
    out = complete(monkeypatch, tmp_path); assert E.main([f"out={out}"]) == 0; S = json.loads((out / "steps.json").read_text()); del S["all"]["numbers"]["city.first.blind.right"]; (out / "steps.json").write_text(json.dumps(S))
    assert E.main([f"out={out}"]) == 1; t = (out / "report.md").read_text(); assert "1 of the published ones not in this run" in t and "- city.first.blind.right" in t and "no number is called 'city.first.blind.right'" in t


@pytest.mark.parametrize("how,name,more,ends", [(E.AGAIN, "city.first.blind.right", 5, 0), (E.AGAIN, "city.first.blind.right", 6, 1), (E.AGAIN, "city.blind_by_certainty.same.error", .009, 0), (E.AGAIN, "city.blind_by_certainty.same.error", .011, 1), (E.AGAIN, "city.third.both.money.questions_median", .5, 0), (E.QUOTED, "city.first.blind.right", 1, 1)])
def test_another_kind_of_processor_may_move_a_few_figures(monkeypatch, tmp_path, how, name, more, ends):
    """Every difference is listed all the same. What is only quoted was not counted on this processor, so it has to be the published number."""
    out = complete(monkeypatch, tmp_path); fn, *rest = E.STEPS["all"]; monkeypatch.setitem(E.STEPS, "all", (lambda r: fn(r) | {name: PUBLISHED[name] + more} | (r.by(how, "tuned", "city") or {}), *rest))
    assert E.main([f"out={out}"]) == ends; t = (out / "report.md").read_text(); assert f"| {name} |" in t and ("numbers are confirmed" in t) == (not ends) and ("explains" in t) == bool(ends)


def test_a_number_nobody_published_ends_the_run_with_1(monkeypatch, tmp_path):
    out = complete(monkeypatch, tmp_path); fn, *rest = E.STEPS["all"]; monkeypatch.setitem(E.STEPS, "all", (lambda r: fn(r) | {"city.first.blind.rihgt": 1}, *rest)); assert E.main([f"out={out}"]) == 1 and "- city.first.blind.rihgt" in (out / "report.md").read_text()


def test_the_sentences_are_never_checked_against_the_published_numbers_instead(tmp_path):
    (t := tmp_path / "text.md").write_text("1,324 right"); P = [(t, "{city.first.blind.right:n} right")]; assert not claims.check(P=P) and "no number is called" in claims.check(N={}, P=P)[0]


def test_a_number_without_a_reader_fails_its_step(monkeypatch, tmp_path):
    monkeypatch.setattr(E, "STEPS", {"all": (lambda r: {"a": {"right": 1}}, "Everything", ())}); assert E.main([f"out={tmp_path}", "only=all"]) == 1 and "nobody says who read" in (tmp_path / "logs/all.txt").read_text()


# ---------- the city bills

def built(monkeypatch, tmp_path: Path, right: int, fault: str = "") -> int | str | None:
    import rebuild
    monkeypatch.setattr(rebuild, "lay", lambda packs, out, to: (to / "job1").mkdir(parents=True) or 1); monkeypatch.setattr(rebuild, "one", lambda a: (0., fault)); monkeypatch.setattr("table.make", lambda *a: None); monkeypatch.setattr("table.count", lambda s, r, folder=None: {"right": right if folder else 5})
    with pytest.raises(SystemExit) as e: rebuild.main(tmp_path / "out", ["loose"])
    return e.value.code


def test_other_counts_and_a_failure_end_differently(monkeypatch, tmp_path):
    from rebuild import OTHER
    assert built(monkeypatch, tmp_path / "a", 5) == 0 and built(monkeypatch, tmp_path / "b", 6) == OTHER and OTHER not in (0, 1, 2); code = built(monkeypatch, tmp_path / "c", 5, "job1 failed"); assert isinstance(code, str) and "Not every bill could be built" in code      # Python ends with 1 when it is given words


def test_several_computers_share_the_bills(monkeypatch, tmp_path):
    """Every bill is built by exactly one part, the last computer only counts them, and it stops when one is missing."""
    import rebuild
    jobs = [f"job{n}" for n in range(7)]; monkeypatch.setattr(rebuild, "lay", lambda packs, out, to: [(to / j).mkdir(parents=True) for j in jobs] and 7); monkeypatch.setattr(rebuild, "one", lambda a: ((a[1] / a[2] / "build.json").write_text(a[2]) and 0., "")); monkeypatch.setattr("table.make", lambda *a: None); monkeypatch.setattr("table.count", lambda s, r, folder=None: {"right": 5})
    for n in (1, 2, 3): rebuild.main(tmp_path / f"part{n}", ["loose", f"part={n}/3"])
    made = [f for n in (1, 2, 3) for f in (tmp_path / f"part{n}").glob("*/*/*/build.json")]; assert sorted(f.read_text() for f in made) == jobs
    for f in made: to = tmp_path / "all" / Path(*f.parts[-4:]); to.parent.mkdir(parents=True); to.write_text(f.read_text())
    monkeypatch.setenv("MILAAN_BUILT", str(tmp_path / "all")); monkeypatch.setattr(rebuild, "one", lambda a: 1 / 0)
    with pytest.raises(SystemExit) as e: rebuild.main(tmp_path / "count", ["loose"])
    assert e.value.code == 0; to.unlink()
    with pytest.raises(SystemExit, match="is missing"): rebuild.main(tmp_path / "again", ["loose"])


def test_only_other_counts_let_the_step_go_on(monkeypatch, tmp_path):
    from rebuild import OTHER
    r = E.Run([], tmp_path); r.log = open(os.devnull, "w"); (tmp_path / "end.py").write_text("import sys; print('why'); sys.exit(int(sys.argv[1]))"); assert r.do(tmp_path / "end.py", OTHER, ok=(0, OTHER)) == "why\n"
    with pytest.raises(RuntimeError, match="why"): r.do(tmp_path / "end.py", 1, ok=(0, OTHER))
    asked = {}; monkeypatch.setattr(E.Run, "do", lambda self, *a, ok=(0,), **k: asked.setdefault(Path(a[0]).name, ok) and ""); E.city(r); assert asked["rebuild.py"] == (0, OTHER)


def test_a_bill_that_fails_leaves_no_old_one_behind(tmp_path):
    import importlib.util
    s = importlib.util.spec_from_file_location("city_read", ROOT / "results/city/read.py"); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); (tmp_path / "job1").mkdir(); (tmp_path / "job1/build.json").write_text("{}"); (tmp_path / "job1/page.000.json").write_text("not a page")
    assert "FAILED" in m.build((tmp_path, "job1"))[1] and not (tmp_path / "job1/build.json").exists()


def test_the_command_can_be_run():
    assert (ROOT / "results/reproduce.sh").stat().st_mode & stat.S_IXUSR
