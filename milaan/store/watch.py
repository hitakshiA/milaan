"""Traces and logs. One trace id per project, from the first page to the decision. Only the names below may be logged: ids, counts and times, never words from a page."""
from __future__ import annotations
import json, os, sys, time, traceback
from contextlib import contextmanager
from opentelemetry import trace as ot
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider

ALLOWED = {"customer", "project", "page", "file", "job", "line", "question", "release", "step", "key", "lane", "seconds", "tokens", "pages", "count", "tries", "status", "route", "method", "saved",
           "error", "where", "who", "role", "version", "lines_auto", "no", "seq", "engine", "executor", "adopted", "recovered", "port"}
provider = TracerProvider(resource=Resource.create({"service.name": "milaan"}))
if os.environ.get("OTEL_EXPORTER_OTLP_ENDPOINT"):
    from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
    from opentelemetry.sdk.trace.export import BatchSpanProcessor
    provider.add_span_processor(BatchSpanProcessor(OTLPSpanExporter()))
tracer = provider.get_tracer("milaan")


def _check(names) -> None:
    bad = set(names) - ALLOWED
    if bad: raise ValueError(f"not allowed in logs: {sorted(bad)}")


def fault(e: BaseException) -> dict:
    """What went wrong without the message: messages can quote the page."""
    at = traceback.extract_tb(e.__traceback__)
    return {"error": type(e).__name__, "where": f"{os.path.basename(at[-1].filename)}:{at[-1].lineno}" if at else "?"}


def log(event: str, **ids) -> None:
    _check(ids)
    print(json.dumps({"at": round(time.time(), 3), "event": event, **ids}, default=str), file=sys.stderr, flush=True)


@contextmanager
def span(name: str, trace_id: str, **ids):
    _check(ids)
    here = ot.get_current_span().get_span_context()
    if here.is_valid and format(here.trace_id, "032x") == trace_id: ctx = None
    else: ctx = ot.set_span_in_context(ot.NonRecordingSpan(ot.SpanContext(int(trace_id, 16), int(trace_id[:16], 16) or 1, True, ot.TraceFlags(1))))
    with tracer.start_as_current_span(name, context=ctx, attributes={f"milaan.{k}": v for k, v in ids.items() if v is not None}, record_exception=False, set_status_on_exception=False) as s:
        try: yield s
        except BaseException as e:
            for k, v in fault(e).items(): s.set_attribute(f"milaan.{k}", v)
            s.set_status(ot.StatusCode.ERROR); raise
