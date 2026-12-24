"""One trace from page to decision, and not one word of a page in logs, traces or job tables."""
import base64, json, re
import pytest
from opentelemetry.sdk.trace.export import SimpleSpanProcessor
from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter
from milaan.fake_engine import demo_files
from milaan.store.watch import log, provider, span
from test_upload import png


def opened(v) -> str:
    """DBOS keeps values pickled and base64-coded. Returns them readable, so a search in them means something."""
    s = str(v)
    try: return s + base64.b64decode(s, validate=True).decode("latin-1")
    except ValueError: return s


def test_trace_and_silence(server, capfd):
    keep = InMemorySpanExporter(); provider.add_span_processor(SimpleSpanProcessor(keep)); cu = server.customer(); c, e = server.as_(f"clerk@{cu}"), server.as_(f"engineer@{cu}")
    pid = c.project(); c.add(pid, demo_files() + [("break-read.png", png(17))]); c.done(pid); q = next(q for q in c.get(f"/projects/{pid}/questions") if q["figure_id"].endswith("pipe_no")); c.post(f"/questions/{q['id']}/answer", {"text": "6905"}); lid = c.lines(pid)["5"]["id"]; e.post(f"/lines/{lid}/decision", {"decision": "pay", "reason": "SECRETREASON"}); c.post(f"/projects/{pid}/ask", {"question": "SECRETQUESTION 6897"})
    trace = {x["trace"] for x in c.get(f"/projects/{pid}/record")["events"]}; assert len(trace) == 1
    mine = [s for s in keep.get_finished_spans() if format(s.context.trace_id, "032x") in trace]; assert {"upload", "prepare", "read", "snapshot", "assemble", "check", "questions", "answered", "decided"} <= {s.name for s in mine}
    one = next(s for s in mine if s.name == "read" and s.attributes.get("milaan.seconds")); assert {"milaan.page", "milaan.release", "milaan.seconds", "milaan.tokens"} <= set(one.attributes)
    out, err = capfd.readouterr(); assert '"event": "step_failed"' in err and "fake_engine.py" in err
    db = "".join(opened(v) for t in ("workflow_status", "operation_outputs") for r in server.sql(f"select * from dbos.{t}") for v in r); assert "prj_" in db and "StepFailed" in db   # the search can see inside
    for word in ("secret words", "73311", "SECRETREASON", "SECRETQUESTION", "School Lane", "30.00 | 1.20", "Shreeji", "break-read.png"):
        hit = (lambda t: re.search(rf"(?<![0-9A-Za-z]){word}(?![0-9A-Za-z])", t)) if word.isdigit() else (lambda t: word in t)      # five digits also turn up by chance inside a hash or a time
        assert not hit(err + out), word; assert not hit(db), word; assert not hit(json.dumps([[s.name, dict(s.attributes), [x.name for x in s.events], str(s.status.description)] for s in mine])), word


def test_only_known_names_may_be_logged():
    with pytest.raises(ValueError): log("x", text="12.60")
    with pytest.raises(ValueError), span("x", "1" * 32, text="12.60"): pass
