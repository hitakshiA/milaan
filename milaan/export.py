"""What goes out: an Excel file an auditor can recalculate, and a one-page letter to whoever sent the bill.

Excel: every word is stored as text, so nothing from a page can become a formula. Every total is a live formula.
Products are worked out in whole numbers (12.345 x 7.50 -> 12345 x 750), so Excel rounds exactly as we do.
A figure that is still open goes out as "open" with what is missing, never with our reading: the person who is asked about it may have this file on the desk.
"""
from __future__ import annotations
import html, io, ipaddress, re
from decimal import Decimal
from urllib.parse import quote, urlsplit
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter as L
from openpyxl.worksheet.hyperlink import Hyperlink
from .jobs.flow import View
from .jobs.policy import asks, by_person, money, totals
from .links import canon
from .types import Figure, PaperKind, Proof, Result, State

FOOT = "This checks the papers, not the goods or the work itself."
BAD = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\ufffe\uffff]")
HEAD = PatternFill("solid", fgColor="E8E4DA"); BLUE = Font(color="1F3FA0"); LINK = Font(color="1F3FA0", underline="single")
SAID = {"pass": "papers agree", "hold": "hold", "ask": "ask", "cannot_check": "cannot check", "note": "papers agree, with a remark"}      # what the papers say. Whether it is paid is for a person
STANDS = {State.ACCEPT: "accepted", State.REVIEW: "open", State.CANNOT_READ: "can't read", State.BLANK: "blank", State.PAPER_MISSING: "paper missing"}
OPEN = (State.REVIEW, State.CANNOT_READ); SEVERAL = "more than one reading is likely"
DID = {"paid": "approved", "held": "held", "accepted_with_reason": "approved with a reason"}
rupees = lambda x: f"Rs {indian(x)}"


def indian(x: Decimal) -> str:
    """12,34,567.80"""
    s = f"{abs(x):.2f}"; whole, cents = s.split("."); head, tail = whole[:-3], whole[-3:]
    while head: tail = head[-2:] + "," + tail; head = head[:-2]
    return ("-" if x < 0 else "") + tail + "." + cents


def words(ws, row: int, col: int, value, bold: bool = False):
    """Text, whatever it looks like. '=1+1' stays the four characters =1+1, also after somebody edits the cell."""
    c = ws.cell(row, col); s = BAD.sub(" ", "" if value is None else str(value))[:32000]
    c.value = "x"; c._value = s; c.data_type = "s"; c.quotePrefix = s[:1] in "=+-@\t\r" and s != ""; c.alignment = Alignment(wrap_text=True, vertical="top")
    if bold: c.font = Font(bold=True)
    return c


def number(ws, row: int, col: int, value: Decimal | None, money: bool = False):
    if value is None: return ws.cell(row, col)
    if len(value.normalize().as_tuple().digits) > 15: return words(ws, row, col, format(value, "f"))   # Excel keeps 15 digits; more would be changed without a word
    c = ws.cell(row, col, value); d = max(0, -value.as_tuple().exponent); c.number_format = "#,##0.00" if money else "0" + ("." + "0" * d if d else ""); c.font = BLUE; c.alignment = Alignment(vertical="top")
    return c


def formula(ws, row: int, col: int, text: str):
    c = ws.cell(row, col, "=" + text); c.number_format = "#,##0.00"; c.alignment = Alignment(vertical="top"); return c


def places(*xs: Decimal | None) -> int:
    return max([0, *(-x.as_tuple().exponent for x in xs if x is not None)])


def address(url: str) -> str:
    """Where links lead. Empty when only this machine knows the address (localhost, 127.x, ::1): on any other machine such a link opens nothing."""
    try: u = urlsplit(url.strip()); host = (u.hostname or "").rstrip(".")
    except ValueError: return ""
    try: ip = ipaddress.ip_address(host); ip = getattr(ip, "ipv4_mapped", None) or ip; own = ip.is_loopback or ip.is_unspecified
    except ValueError: own = host == "localhost" or host.endswith(".localhost") or host.startswith("127.")
    return "" if own or not host or u.scheme not in ("http", "https") else f"{u.scheme}://{u.netloc}{u.path.rstrip('/')}"


def link(ws, row: int, col: int, base: str, page_id: str, text: str):
    """The name of the paper and the sheet. With an address it opens the page in the app, where a person signs in and sees the marks: #/p/<bill>/page/<page>, see web/src/lib/router.ts."""
    c = words(ws, row, col, text)
    if base: at, _, place = base.partition("#"); c.hyperlink = Hyperlink(ref=c.coordinate, target=at, location=place + quote(page_id, safe="")); c.font = LINK      # Excel itself keeps what follows the # apart
    return c


def quiet(v: View):
    """Takes our readings out of a sentence. The reason why a figure is open can name them ("it may be 6.68 or 6.69"), and the checks repeat that reason."""
    told = sorted({f.blocker for f, _, _ in v.solved.figures.values() if f.state in OPEN and f.read_by != "person" and re.search(r"\d|it may be", f.blocker or "")}, key=len, reverse=True)

    def clean(text: str) -> str:
        for x in told: text = text.replace(x, SEVERAL)
        return text
    return clean


def proof(q: Proof, own: Figure, row) -> str:
    """The words of a proof. "8600.00 x 78.50 = 675100" can prove the rate while the quantity beside it is still open: then that one is not named."""
    if row is None or " x " not in q.text: return q.text
    ours = {t for g in row.figures.values() if g.state in OPEN for t in (g.text, g.value is not None and f"{g.value:f}") if t and t != own.text}
    return re.sub(r"(?<![\w.,])\d[\d.,]*(?<![.,])", lambda m: "(open)" if m[0] in ours else m[0], q.text)


def headings(v: View) -> dict[str, Figure]:
    """Row -> the item number it stands under, as a figure. While that figure is open, the item of the row is our reading too."""
    out = {}
    for p in v.solved.papers:
        head = None
        for r in p.rows:
            head = r.figures.get("item_no") or head
            if head is not None: out[r.id] = head
    return out


def head(ws, names: list[str], widths: list[int]) -> None:
    for i, (n, w) in enumerate(zip(names, widths), 1): c = words(ws, 1, i, n, True); c.fill = HEAD; ws.column_dimensions[L(i)].width = w
    ws.freeze_panes = "A2"


def workbook(v: View, base: str) -> bytes:
    site = address(base); base = site and f"{site}/#/p/{quote(v.project['id'], safe='')}/page/"; clean = quiet(v); wb = Workbook(); S = wb.active; S.title = "Summary"; B = wb.create_sheet("Bill"); C = wb.create_sheet("Checks"); F = wb.create_sheet("Figures"); Q = wb.create_sheet("Open questions")
    pages = {}
    for p in v.solved.papers:
        for i, pid in enumerate(p.page_ids, 1): pages[pid] = f"{p.title}, sheet {i}"
    checks = {c.id: c for c in v.checks}; BILL, AGREED = (PaperKind.RUNNING_BILL, PaperKind.FREIGHT_BILL), (PaperKind.AGREEMENT, PaperKind.RATE_CONTRACT)

    def open_(x, kinds, name: str) -> str:
        """A figure of this line without a value: is it on paper and still open?"""
        got = (v.solved.figures[f] for i in x.check_ids if i in checks for f in checks[i].figures if f in v.solved.figures); return next((STANDS[f.state] for f, _, p in got if f.state in OPEN and p.kind in kinds and canon(f.field) == name), "")

    head(B, ["Item", "Description", "Unit", "Quantity billed", "Quantity measured", "Rate billed", "Rate agreed", "Amount billed", "Quantity x rate", "Most the papers allow", "What the papers say", "Why", "Decision", "Decided by", "Reason given", "Backed by the papers", "Held", "Waiting", "Proof", "Money still open"],
         [8, 34, 8, 12, 12, 11, 11, 14, 14, 14, 14, 36, 20, 18, 30, 14, 14, 14, 34, 14])
    for r, x in enumerate(v.lines, 2):
        words(B, r, 1, x.item_no); words(B, r, 2, x.description or (f"(no number and no words read: {x.where})" if not x.item_no and x.where else "")); words(B, r, 3, x.unit)
        measured = x.measured_qty if x.result != Result.ASK else None      # as on the screen: not shown while a figure behind it is open
        for col, val, says in ((4, x.claimed_qty, open_(x, BILL, "quantity")), (5, measured, "" if x.result in (Result.PASS, Result.NOTE) else "open"), (6, x.claimed_rate, open_(x, BILL, "rate")), (7, x.agreed_rate, open_(x, AGREED, "rate")), (8, x.claimed_amount, open_(x, BILL, "amount"))):
            if val is None and says: words(B, r, col, says)
            else: number(B, r, col, val, col == 8)
        number(B, r, 10, x.payable_amount, True); number(B, r, 20, x.waiting_amount, True); words(B, r, 11, SAID[x.result]); words(B, r, 12, clean(x.reason)); words(B, r, 13, DID.get(x.decision or "", "")); words(B, r, 14, x.decided_by); words(B, r, 15, x.decision_reason)
        if x.claimed_qty is not None and x.claimed_rate is not None:
            a, b = places(x.claimed_qty), places(x.claimed_rate); down = max(a + b - 2, 0); up = 10 ** max(2 - a - b, 0)   # whole numbers first, one rounding last
            formula(B, r, 9, f"ROUND(ROUND(D{r}*{10 ** a},0)*ROUND(F{r}*{10 ** b},0)*{up}/{10 ** down},0)/100")
        sup = f"IF(H{r}<0,H{r},MAX(0,MIN(H{r},IF(ISNUMBER(J{r}),J{r},H{r}))))"   # the same rule as jobs/policy.py money()
        wait = f"MAX(0,MIN(T{r},{sup}))"; bare = f'AND(NOT(ISNUMBER(J{r})),OR(K{r}="ask",K{r}="cannot check"))'; net = f"ROUND({sup}-{wait},2)"
        sums = (lambda t: t) if x.claimed_amount is not None else (lambda t: f"IF(ISNUMBER(H{r}),{t},0)")      # nothing to share out before the amount is known
        formula(B, r, 16, sums(f'IF(M{r}="{DID["accepted_with_reason"]}",H{r},IF(M{r}="{DID["held"]}",IF(AND(K{r}="hold",ISNUMBER(J{r})),{net},0),IF(OR({bare},AND(K{r}="hold",NOT(ISNUMBER(J{r})))),0,{net})))'))
        formula(B, r, 18, sums(f'IF(OR(M{r}="{DID["accepted_with_reason"]}",M{r}="{DID["held"]}",AND(K{r}="hold",NOT(ISNUMBER(J{r})))),0,IF({bare},H{r},{wait}))'))
        formula(B, r, 17, sums(f"ROUND(H{r}-P{r}-R{r},2)"))
        fig = next((f for i in x.check_ids if i in checks and checks[i].result not in (Result.PASS, Result.NOTE) for f in checks[i].figures if f in v.solved.figures), None) or next((f for i in x.check_ids if i in checks for f in checks[i].figures if f in v.solved.figures), None)
        box = fig and v.solved.figures[fig][0].box
        if box: link(B, r, 19, base, box.page_id, pages.get(box.page_id, "page"))
    end = max(len(v.lines) + 1, 2)

    head(C, ["Item", "Check", "Result", "What we found", "Steps", "Money", "Page"], [8, 34, 14, 40, 70, 14, 34]); of = {x.id: x.item_no or x.where or "no number" for x in v.lines}
    for r, x in enumerate(v.checks, 2):
        words(C, r, 1, of.get(x.line_id or "", "whole bill")); words(C, r, 2, x.rule.replace("_", " ")); words(C, r, 3, SAID[x.result] if x.result != Result.PASS else "agrees"); words(C, r, 4, clean(x.title)); words(C, r, 5, clean("\n".join(x.steps))); number(C, r, 6, x.rupees, True)
        box = next((v.solved.figures[f][0].box for f in x.figures if f in v.solved.figures and v.solved.figures[f][0].box), None)
        if box: link(C, r, 7, base, box.page_id, pages.get(box.page_id, "page"))
    cend = max(len(v.checks) + 1, 2)

    head(F, ["Paper", "Row", "Item", "Figure", "Written", "Value", "State", "Proof, or what is missing", "Read by", "Page"], [34, 7, 8, 16, 16, 14, 14, 60, 12, 34]); r = 2; over = headings(v)
    for f, row, p in v.solved.figures.values():
        shut = f.state in OPEN; h = over.get(row.id) if row else None; item = "open" if h and h.state in OPEN and row.item_no == h.text else row.item_no if row else ""
        words(F, r, 1, p.title); words(F, r, 2, row.order + 1 if row else ""); words(F, r, 3, item); words(F, r, 4, f.field.replace("_", " ")); words(F, r, 5, STANDS[f.state] if shut else f.text); number(F, r, 6, None if shut else f.value)
        words(F, r, 7, STANDS[f.state]); words(F, r, 8, clean(f.blocker or "") if shut else "; ".join(proof(q, f, row) for q in f.proofs) or f.blocker); words(F, r, 9, f.read_by)
        if f.box: link(F, r, 10, base, f.box.page_id, pages.get(f.box.page_id, "page"))
        r += 1

    head(Q, ["Question", "Money behind it", "Page"], [60, 16, 40])
    for r, q in enumerate(v.questions(), 2):
        f = v.solved.figures.get(q.figure_id); words(Q, r, 1, f"{q.settles} rows have the same doubt. What {f[0].field.replace('_', ' ')} do they show?" if q.options and not q.labels and f else q.text); number(Q, r, 2, q.rupees, True)      # such a question names the likely readings
        if f and f[0].box: link(Q, r, 3, base, f[0].box.page_id, pages.get(f[0].box.page_id, "page"))

    S.column_dimensions["A"].width = 34; S.column_dimensions["B"].width = 60; words(S, 1, 1, v.project["name"], True).font = Font(bold=True, size=14)
    whole = f'SUMIFS(Checks!F2:F{cend},Checks!A2:A{cend},"whole bill",Checks!C2:C{cend},"hold")'; cut = f"MIN(MAX(SUM(Bill!P2:P{end}),0),{whole})"
    for r, (name, f) in enumerate((("Billed", f"ROUND(SUM(Bill!H2:H{end}),2)"), ("Backed by the papers", f"ROUND(SUM(Bill!P2:P{end})-{cut},2)"), ("Held", f"ROUND(SUM(Bill!Q2:Q{end})+{cut},2)"), ("Waiting for an answer or a paper", f"ROUND(SUM(Bill!R2:R{end}),2)")), 3):
        words(S, r, 1, name, True); formula(S, r, 2, f).alignment = Alignment(horizontal="left")
    words(S, 2, 1, state_of(v), True); words(S, 7, 1, "Of this, approved by an engineer", True); formula(S, 7, 2, f'ROUND(SUMIFS(Bill!P2:P{end},Bill!M2:M{end},"approved*"),2)').alignment = Alignment(horizontal="left")
    for r, (a, b) in enumerate((("Release", v.project["release"]), ("Result number", v.project["state_no"]), ("Not in this file", "answers and decisions that came after this result. Milaan writes a new file each time."), ("Trace", v.project["trace_id"]), ("Papers missing", ", ".join(x.kind.replace("_", " ") for x in v.solved.out.checklist if x.state == "paper_missing") or "none"),
                                ("Pages not read", "; ".join(v.failed) or "none"), ("Still open", " ".join(g.text for g in v.gaps()) or "nothing"), ("Blue numbers", "read from the papers; everything black is worked out by a formula in this file"),
                                ("Figures marked open", "no sum and no person has confirmed them yet. What Milaan reads there is left out, so that it does not lead the person who is asked."), ("Page names", f"open the page in Milaan at {site}, with its marks." if site else "are names only, because this copy of Milaan has no address that another machine can open."), ("", FOOT)), 8): words(S, r, 1, a); words(S, r, 2, b)
    wb.calculation.fullCalcOnLoad = True; out = io.BytesIO(); wb.save(out); return out.getvalue()


def state_of(v: View) -> str:
    """Draft or decided. Stands at the top of everything that goes out, with what keeps it a draft."""
    if why := [g.text for g in v.gaps() if g.draft]: return "DRAFT. " + " ".join(why)
    n = sum(map(asks, v.lines)); more = "".join(" " + g.text for g in v.gaps() if g.kind in ("questions", "unreadable"))
    if not n: return "Checked. No line of this bill asks for money." + more
    return (f"Decided. An engineer has decided all {n} lines{'' if n == len(v.lines) else ' that ask for money'}." if n != 1 else "Decided. An engineer has decided the line that asks for money.") + more


def called(x) -> str:
    """What a line is known by outside Milaan: its number and words, or its place on the bill when neither could be read."""
    words_ = x.description.strip()
    return f"Item {x.item_no}, {words_}" if x.item_no and words_ else f"Item {x.item_no}" if x.item_no else words_ or (f"The line in {x.where} of the bill" if x.where else "A line of the bill without a number")


def say(c) -> str:
    """A check as plain sentences, with one full stop each."""
    return " ".join(s.strip().rstrip(".") + "." for s in (c.title, *c.steps) if s.strip())


def note(v: View) -> dict[str, str]:
    """One page to whoever sent the bill: each held line and why. Built from checked facts only; page text is escaped."""
    by = {c.id: c for c in v.checks}; rows = []; clean = quiet(v)
    for x in v.lines:
        _, held, _ = money(x)
        if held <= 0: continue
        why = [by[i] for i in x.check_ids if i in by and by[i].result == Result.HOLD]; open_ = [by[i] for i in x.check_ids if i in by and by[i].result in (Result.ASK, Result.CANNOT_CHECK)]
        facts = [clean(say(c)) for c in why] or (["No paper contradicts this line. The office holds it until this is settled:"] + [clean(say(c)) for c in open_] if open_ else ["No paper contradicts this line. The office holds it."] if by_person(x) else [clean(x.reason) + "."])
        if x.decision == "held" and x.decision_reason: facts.append(f"The office says: {x.decision_reason}")
        rows.append((called(x), held, facts))
    for c in v.checks:
        if c.line_id is None and c.result == Result.HOLD: rows.append(("Whole bill", c.rupees, [clean(say(c))]))
    t = totals(v.lines, v.checks); waiting = sum(1 for x in v.lines if money(x)[2] > 0); title = f"Note on the bill: {v.project['name']}"
    top = [f"Billed {rupees(t['claimed'])}. Backed by the papers {rupees(t['payable'])}. Held {rupees(t['held'])}." + (f" Still being checked {rupees(t['waiting'])} ({waiting} line{'s' if waiting != 1 else ''})" + (f", of which {rupees(t['waiting_paper'])} waits for proof that was not found in the file." if t["waiting_paper"] else ".") if waiting else "")]
    gaps = v.gaps()
    if any(g.draft for g in gaps): top.insert(0, state_of(v))
    elif more := [g.text for g in gaps]: top.append("Still open on the papers: " + " ".join(more) + " The sums can change when that is settled.")
    if not rows: top.append("No line is held.")
    ask = "Please send a corrected bill, or the paper that shows the figure is right, for each line above." if rows else ""
    text = "\n".join([title, "", *top, "", *(line for i, (n, h, f) in enumerate(rows, 1) for line in (f"{i}. {n}: {rupees(h)} held", *("   " + x for x in f), "")), *([ask, ""] if ask else []), FOOT])
    e = html.escape
    page = (f"<!doctype html><html lang=\"en\"><meta charset=\"utf-8\"><title>{e(title)}</title><style>body{{font:15px/1.45 Georgia,serif;max-width:46em;margin:2.5em auto;padding:0 16px;color:#1c1c1c}}h1{{font-size:21px}}li{{margin:0 0 .8em}}b.m{{white-space:nowrap}}"
            f"small{{color:#555}}@media print{{body{{margin:0;font-size:12px}}}}</style><h1>{e(title)}</h1>" + "".join(f"<p>{e(x)}</p>" for x in top) + ("<ol>" + "".join(f"<li><b>{e(n)}</b>: <b class=\"m\">{e(rupees(h))}</b> held<br>" + "<br>".join(e(x) for x in f) + "</li>" for n, h, f in rows) + "</ol>" if rows else "")
            + (f"<p>{e(ask)}</p>" if ask else "") + f"<p><small>{e(FOOT)}</small></p></html>")
    return {"html": page, "text": text}
