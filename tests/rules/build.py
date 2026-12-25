"""A small typed project of our own. Written for these tests; it is not the demo and shares no figures with it.

`spec()` gives plain dicts that a test can change. `make(spec)` turns them into papers. Every figure id is "<row id>.<field>".
"""
from __future__ import annotations
from decimal import ROUND_HALF_UP, Decimal
from milaan.types import Candidate, Figure, Paper, PaperKind, Proof, ProofKind, Row, State

D = Decimal
PROOF = [Proof(kind=ProofKind.PERSON, text="seen by a person")]


def cents(x) -> Decimal:
    return D(x).quantize(D("0.01"), ROUND_HALF_UP)


def figure(id: str, text, unit: str | None = None) -> Figure:
    t = str(text)
    try:
        v = D(t.replace(",", ""))
    except Exception:
        v = None
    return Figure(id=id, field=id.rsplit(".", 1)[1], text=t, value=v, unit=unit, unit_seen=True if unit else None, state=State.ACCEPT, proofs=PROOF)


def row(id: str, paper: str, page: str, order: int, kind: str, item: str | None, desc: str, unit: str | None = None, **figs) -> Row:
    return Row(id=id, paper_id=paper, page_id=page, order=order, kind=kind, item_no=item, description=desc,
               figures={k: figure(f"{id}.{k}", v, unit if k in ("quantity", "previous_quantity", "upto_quantity", "total", "brought_forward", "carried_forward", "weight") else None) for k, v in figs.items() if v is not None})


ITEMS = {
    "1": ("Excavation in soil for drain", "cum", "300", "240.00"), "2": ("PCC 1:4:8 below drain", "cum", "60", "4900.00"),
    "3": ("RCC M20 in drain walls and bed", "cum", "120", "7350.00"), "4": ("Steel reinforcement Fe500", "kg", "9000", "79.50"),
    "5": ("Shuttering for walls", "sqm", "500", "325.00"), "7": ("DI K9 pipe 150 mm, supply", "rmt", "400", "2180.00"),
    "8": ("Laying and jointing DI pipe 150 mm", "rmt", "400", "190.00"), "9": ("Sluice valve 150 mm", "nos", "6", "15200.00"),
}


def m(place, n, l=None, b=None, d=None, q=None, **more):
    """One measurement row; the quantity is worked out unless given."""
    if q is None:
        q = D(1)
        for x in (n, l, b, d):
            if x is not None:
                q *= D(str(x))
        q = cents(q)
    return dict(place=place, number=n, length=l, breadth=b, depth=d, quantity=q, **more)


def spec() -> dict:
    pipes = [str(6100 + i) for i in range(10)]
    return dict(
        items={k: list(v) for k, v in ITEMS.items()},
        # one entry per item per page: page, item, brought forward, rows, total
        book=[
            dict(page="41", item="1", bf=None, rows=[m("Ch 0 to 30 left", 1, "30.00", "1.20", "0.90"), m("Ch 30 to 45 left", 1, "15.00", "1.20", "0.90"), m("Ch 45 to 57 left", 1, "12.00", "0.60", "0.90")]),
            dict(page="42", item="1", bf="carry", rows=[m("Ch 0 to 30 right", 1, "30.00", "1.20", "0.90"), m("Temple Street", 2, "10.00", "1.00", "0.80")]),
            dict(page="43", item="2", bf=None, rows=[m("Ch 0 to 30", 2, "30.00", "1.00", "0.070"), m("Ch 30 to 45", 2, "15.00", "1.00", "0.070"), m("Ch 45 to 57", 2, "12.00", "1.00", "0.070"), m("Market Road", 2, "20.00", "1.00", "0.070")]),
            dict(page="44", item="3", bf=None, rows=[m("Ch 0 to 30 bed", 1, "30.00", "1.00", "0.15", date="12.11.2026"), m("Ch 0 to 30 wall", 2, "30.00", "0.15", "1.00", date="17.11.2026"), m("Ch 30 to 45 wall", 2, "15.00", "0.15", "1.00", date="17.11.2026")]),
            dict(page="45", item="4", bf=None, rows=[m("Bed bars", 200, "1.40", "0.888"), m("Wall bars", 300, "2.30", "0.617")]),
            dict(page="46", item="5", bf=None, rows=[m("Temple Street wall", 2, "30.00", None, "1.00")]),
            dict(page="47", item="5", bf="carry", rows=[m("Market Road wall", 2, "30.00", None, "1.00")]),
            dict(page="48", item="7", bf=None, rows=[m("", 1, "5.50", pipe_no=p) for p in pipes[:5]]),
            dict(page="49", item="7", bf="carry", rows=[m("", 1, "5.50", pipe_no=p) for p in pipes[5:]]),
            dict(page="50", item="8", bf=None, rows=[m("Ch 0 to 55", 1, "55.00")]),
            dict(page="51", item="9", bf=None, rows=[m("Ch 0", 1, q="1"), m("Ch 55", 1, q="1")]),
        ],
        last={"1": "100.00", "2": "10.00", "3": "20.00", "4": "1000.00", "5": "60.00", "7": "110.00", "8": "110.00", "9": "1"},
        previous={}, claimed={}, rate={}, amount={}, upto={}, total=None,
        invoices=[dict(id="inv1", no="KP/311", desc="DI K9 pipe 150 mm", qty="6", unit="nos", pipes=pipes[:6], batch="B-77", party="Kaveri Pipes"),
                  dict(id="inv2", no="KP/329", desc="DI K9 pipe 150 mm", qty="4", unit="nos", pipes=pipes[6:], batch="B-78", party="Kaveri Pipes"),
                  dict(id="inv3", no="SS-90", desc="TMT steel bars Fe500", qty="0.70", unit="MT", pipes=[], batch="H12", party="Sona Steel")],
        last_invoices=["KP/207"],
        tests=[dict(id="t1", title="Cube test report", dates=["12.11.2026"], batches=[]), dict(id="t2", title="Cube test report", dates=["17.11.2026"], batches=[]),
               dict(id="t3", title="Pipe works test certificate", dates=[], batches=["B-77", "B-78"]), dict(id="t4", title="Steel test report", dates=[], batches=["H12"])],
        agreement={}, bill={}, last_fields={}, final=False,
    )


def make(s: dict) -> list[Paper]:
    papers: list[Paper] = []
    papers.append(Paper(id="agr", project_id="p", kind=PaperKind.AGREEMENT, title="Agreement", page_ids=["agr1"], fields={k: figure(f"agr.{k}", v) for k, v in s["agreement"].items()},
                        rows=[row(f"agr.{k}", "agr", "agr1", i, "rate_line", k, d, u, quantity=q, rate=r) for i, (k, (d, u, q, r)) in enumerate(s["items"].items())]))
    pages = list(dict.fromkeys(b["page"] for b in s["book"]))
    rows: list[Row] = []
    feet: dict[str, Decimal] = {}
    n = 0
    for b in s["book"]:
        page, item, pid = b["page"], b["item"], f"mb{b['page']}"
        unit = s["items"][item][1] if item in s["items"] else None
        running = D(0)
        if b["bf"] is not None:
            value = str(feet[item]) if b["bf"] == "carry" else b["bf"]
            running += D(value)
            n += 1
            rows.append(row(f"{page}.{item}.bf", "mb", pid, n, "brought_forward", item, "Brought forward", unit, brought_forward=value, page_no=page))
        for i, r in enumerate(b["rows"], 1):
            n += 1
            factors = {"unit_weight" if item == "4" and k == "breadth" else k: r[k] for k in ("number", "length", "breadth", "depth", "quantity")}
            more = {k: r[k] for k in ("pipe_no", "date") if k in r}
            if r["place"]:
                more["location"] = r["place"]
            rows.append(row(f"{page}.{item}.{i}", "mb", pid, n, "measurement", r.get("item", item), r.get("desc", r["place"]), unit, **factors, **more, page_no=page))
            running += D(str(r["quantity"]))
        total = D(str(b.get("total", running)))
        n += 1
        rows.append(row(f"{page}.{item}.total", "mb", pid, n, "total", item, "Total", unit, total=total, page_no=page))
        feet[item] = total
    papers.append(Paper(id="mb", project_id="p", kind=PaperKind.MEASUREMENT_BOOK, title="Measurement book", number="MB 77", page_ids=[f"mb{p}" for p in pages], rows=rows))
    lines, total = [], D(0)
    for i, (k, (d, u, q, r)) in enumerate(s["items"].items()):
        if k not in feet:
            continue
        now = D(str(s["claimed"].get(k, feet[k])))
        before = D(s["previous"].get(k, s["last"].get(k, "0")))
        rate = s["rate"].get(k, r)
        amount = s["amount"].get(k, cents(now * D(rate)))
        total += D(str(amount))
        lines.append(row(f"b.{k}", "bill", "bill1", i, "bill_line", k, d, u, previous_quantity=before, quantity=now, upto_quantity=s["upto"].get(k, before + now), rate=rate, amount=amount))
    papers.append(Paper(id="bill", project_id="p", kind=PaperKind.RUNNING_BILL, title="Final bill" if s["final"] else "RA Bill", number="RA Bill 3", page_ids=["bill1"], rows=lines,
                        fields={"total": figure("bill.total", s["total"] or total)} | {k: figure(f"bill.{k}", v) for k, v in s["bill"].items()}))
    papers.append(Paper(id="last", project_id="p", kind=PaperKind.LAST_BILL, title="RA Bill", number="RA Bill 2", page_ids=["last1"],
                        rows=[row(f"l.{k}", "last", "last1", i, "bill_line", k, s["items"][k][0], s["items"][k][1], upto_quantity=q, previous_quantity="0", quantity=q, rate=s["items"][k][3]) for i, (k, q) in enumerate(s["last"].items())],
                        fields={f"invoice_no_{i}": figure(f"last.invoice_no_{i}", x) for i, x in enumerate(s["last_invoices"], 1)} | {k: figure(f"last.{k}", v) for k, v in s["last_fields"].items()}))
    for x in s["invoices"]:
        i = x["id"]
        rs = [row(f"{i}.1", i, f"{i}p", 1, "invoice_line", None, x["desc"], x["unit"], quantity=x["qty"])] + [row(f"{i}.p{k}", i, f"{i}p", k + 2, "note", None, "", None, pipe_no=p) for k, p in enumerate(x["pipes"])]
        papers.append(Paper(id=i, project_id="p", kind=PaperKind.INVOICE, title="Invoice", number=x["no"], party=x["party"], page_ids=[f"{i}p"], rows=rs + ([row(f"{i}.note", i, f"{i}p", 99, "note", None, x["note"])] if "note" in x else []),
                            fields={"invoice_no": figure(f"{i}.invoice_no", x["no"]), "batch_no": figure(f"{i}.batch_no", x["batch"])}))
    for t in s["tests"]:
        i = t["id"]
        papers.append(Paper(id=i, project_id="p", kind=PaperKind.TEST_REPORT, title=t["title"], page_ids=[f"{i}p"],
                            fields={f"cast_date_{k}": figure(f"{i}.cast_date_{k}", d) for k, d in enumerate(t["dates"], 1)} | {f"batch_no_{k}": figure(f"{i}.batch_no_{k}", b) for k, b in enumerate(t["batches"], 1)}
                            | {k: figure(f"{i}.{k}", t[k]) for k in ("strength", "required_strength") if k in t}))
    return papers


def every(papers: list[Paper]) -> dict[str, Figure]:
    return {f.id: f for p in papers for f in [*p.fields.values(), *(x for r in p.rows for x in r.figures.values())]}


def unsure(papers: list[Paper], id: str, *cands: tuple[str, float], blocker: str | None = "no sum proves it") -> None:
    """Opens a figure again: likely readings, no proof."""
    f = every(papers)[id]
    f.state, f.proofs, f.blocker = State.REVIEW, [], blocker
    f.candidates = [Candidate(text=t, p=p) for t, p in cands]
    if cands:
        f.text = cands[0][0]
        try:
            f.value = D(f.text)
        except Exception:
            f.value = None


def blank(papers: list[Paper], id: str, state: State = State.BLANK) -> None:
    f = every(papers)[id]
    f.state, f.text, f.value, f.proofs, f.candidates = state, None, None, [], []


# ------------------------------------------------------------------ freight

def freight(lines=None, slips=None, contract=None) -> list[Paper]:
    contract = contract or [("Devgaon", "Rampur", "900.00"), ("Devgaon", "Sitapur", "1250.00")]
    slips = slips or [("LR101", "Devgaon", "Rampur", "10.00"), ("LR102", "Devgaon", "Sitapur", "12.50"), ("LR103", "Devgaon", "Rampur", "9.25")]
    lines = lines or [("LR101", "10.00", "900.00", None), ("LR102", "12.50", "1250.00", None), ("LR103", "9.25", "900.00", None)]
    out = [Paper(id="rc", project_id="f", kind=PaperKind.RATE_CONTRACT, title="Rate contract", page_ids=["rc1"],
                 rows=[row(f"rc.{i}", "rc", "rc1", i, "rate_line", None, "", None, origin=a, destination=b, rate=r) for i, (a, b, r) in enumerate(contract)])]
    for i, (no, a, b, w) in enumerate(slips):
        fields = {"lr_no": figure(f"s{i}.lr_no", no), "origin": figure(f"s{i}.origin", a), "destination": figure(f"s{i}.destination", b), "weight": figure(f"s{i}.weight", w, "MT")}
        out.append(Paper(id=f"s{i}", project_id="f", kind=PaperKind.LORRY_RECEIPT, title="Lorry receipt", number=no, page_ids=[f"s{i}p"], fields=fields))
    rows = [row(f"f.{i}", "fb", "fb1", i, "bill_line", str(i + 1), "", "MT", lr_no=no, weight=w, rate=r, amount=a or cents(D(w) * D(r))) for i, (no, w, r, a) in enumerate(lines)]
    out.append(Paper(id="fb", project_id="f", kind=PaperKind.FREIGHT_BILL, title="Freight bill", page_ids=["fb1"], rows=rows, fields={"total": figure("fb.total", sum(r.figures["amount"].value for r in rows))}))
    return out
