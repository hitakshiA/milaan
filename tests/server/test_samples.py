"""The product without a graphics card: real engine, saved readings. Everything after Patram runs live."""
import json, os, re
from decimal import Decimal
from pathlib import Path
import pytest
from milaan.samples import listed

FOLDER = Path(__file__).parents[2] / "samples"
SAVED = {"ENGINE": "milaan.saved_engine:SavedEngine"}


def test_a_sample_opens_with_one_click_and_a_new_paper_is_refused(proc):
    c = proc(**SAVED).start().as_("clerk@demo"); S = {s["id"]: s for s in c.get("/samples")}; assert {"school", "town", "village", "freight"} <= set(S) and S["freight"]["ready"] and S["school"]["real"] and S["school"]["credit"]
    p = c.post("/samples/freight", status=201)["id"]; v = c.done(p, 120); assert v["progress"]["total"] == 8 and {x["kind"] for x in v["papers"]} >= {"freight_bill", "rate_contract", "lorry_receipt"}
    assert sum(Decimal(v[k]) for k in ("payable", "held", "waiting")) == Decimal(v["claimed"]) > 0 and c.get(f"/projects/{p}/bill")["lines"] and c.get(f"/projects/{p}/questions") is not None
    for s in ("freight", "town"):                                                                              # every question shows its picture
        q = c.post(f"/samples/{s}", status=201)["id"]; c.done(q, 120)
        for x in c.get(f"/projects/{q}/questions"):
            for k in ("crop_url", "context_url"): r = c.http.get(x[k].removeprefix("/api")); assert r.status_code == 200 and r.headers["content-type"].startswith("image/"), (s, x["id"], x[k])
    a = c.post(f"/projects/{p}/ask", {"question": "What is the bill number?"}); assert a["found"] or a["not_found"]
    for path in ("export.xlsx", "note", "site-plan", "record", "costs"): c.get(f"/projects/{p}/{path}")
    r = c.http.post(f"/projects/{p}/files", files=[("files", ("new.png", (Path(__file__).parents[2] / "README.md").read_bytes()))]); assert r.status_code == 415
    from test_upload import png
    r = c.http.post(f"/projects/{p}/files", files=[("files", ("new.png", png()))]); assert r.status_code == 422 and r.json()["code"] == "no_reader" and "./milaan.sh setup" in r.json()["error"]
    assert c.http.post("/samples/nothing").status_code == 404


def test_every_drawn_sample_has_its_readings():
    folder = Path(__file__).parents[2] / "samples"
    for s in listed(folder):
        for f in s["files"]:
            assert len(f["sha256"]) == 64 and (folder / "readings" / f"{f['sha256'][:32]}.json.gz").exists(), (s["id"], f["name"])
            assert s["real"] == ("url" in f)


@pytest.mark.skipif(not next(s for s in listed(FOLDER) if s["id"] == "school")["ready"], reason="the real papers are fetched from the city's server: python samples/fetch.py")
def test_the_real_school_file_against_the_key_typed_by_eye(proc):
    """No accepted figure of the key is wrong. Of the accepted figures the key says nothing about, one is known to be wrong: a length "1" on page 10, item 20, where the clerk wrote nothing (demo/real/school.beside.tsv)."""
    import collections, sys
    sys.path.insert(0, str(FOLDER.parent / "tests")); from score_real import score
    c = proc(**SAVED).start().as_("clerk@demo"); p = c.post("/samples/school", status=201)["id"]; v = c.done(p, 300); T = score(v["papers"]); n = sum((x for k, x in T.items() if k not in ("rows", "beside")), collections.Counter()); print(dict(n), dict(T["beside"]), {k: v[k] for k in ("claimed", "payable", "held", "waiting")})
    assert n["ACCEPTED WRONG"] == 0 and T["beside"]["ACCEPTED WRONG"] <= 1 and n["accepted"] >= 454 and Decimal(v["claimed"]) == Decimal("1901288") and v["progress"]["total"] == 43
    if hidden := os.environ.get("MILAAN_PRIVATE_NAMES"):                                   # the names we took out are never written down in this repository
        t = json.dumps(v, ensure_ascii=False); assert not any(re.search(x, t, re.I) for x in Path(hidden).expanduser().read_text().splitlines() if x)
