"""Shapes shared by every part of Milaan: reader, solver, rules, server and screens. One source of truth; web/src/types.ts is generated from it.

Three rules sit behind these shapes:
1. A figure keeps what the INK says apart from what the sums say it should be. Nothing here ever overwrites the written figure.
2. Every figure carries a named proof, or a named blocker. "The model was sure" is not a proof.
3. "Paper missing", "box blank" and "can't read" are three different things.
"""
from __future__ import annotations
from decimal import Decimal
from enum import StrEnum
from pydantic import BaseModel, Field


class Box(BaseModel):
    """Where it is on the upright page picture. Fractions of width and height, 0 to 1. Comes from our own cutting, never from a model."""
    page_id: str
    x0: float
    y0: float
    x1: float
    y1: float


class State(StrEnum):
    ACCEPT = "accept"                # proved by sums or a second paper, or seen by a person
    REVIEW = "review"                # likely readings, no proof yet
    CANNOT_READ = "cannot_read"      # no reading is likely enough
    BLANK = "blank"                  # the box is empty on the paper
    PAPER_MISSING = "paper_missing"  # the paper that should hold it is not in the file


class ProofKind(StrEnum):
    ROW_PRODUCT = "row_product"      # number x length x breadth x depth = quantity
    PAGE_SUM = "page_sum"            # rows add up to the written total
    CARRY = "carry"                  # carried forward = brought forward on the next page
    AMOUNT = "amount"                # quantity x rate = amount
    SECOND_PAPER = "second_paper"    # another paper says the same
    IN_WORDS = "in_words"            # the same paper writes the figure out in words
    PDF_TEXT = "pdf_text"            # the file holds the figure as computer text, nothing was read from a picture
    ALIKE = "alike"                  # typed, not handwritten, and every separate look read the same. A measured rule and no proof (links.proved): never used for handwriting, never enough for money
    PERSON = "person"                # a person looked at the ink


class Proof(BaseModel):
    kind: ProofKind
    text: str                        # one plain sentence: "2 x 28.00 x 1.35 = 75.60"
    figures: list[str] = []          # the other figures used


class Candidate(BaseModel):
    text: str                        # as it would be written, "12.60"
    p: float


class Figure(BaseModel):
    id: str
    field: str                       # number, length, breadth, depth, quantity, rate, amount, total, brought_forward, invoice_no ...
    text: str | None = None          # as written on the paper, including the clerk's own mistakes
    value: Decimal | None = None
    unit: str | None = None
    unit_seen: bool | None = None    # a look at this line alone says the same unit (True) or another one (False); None: no such look
    state: State = State.REVIEW
    proofs: list[Proof] = []
    blocker: str | None = None       # what is missing when it is not accepted: "page total can't be read"
    candidates: list[Candidate] = []
    box: Box | None = None
    read_by: str = "patram"          # patram, person, pdf


class ClerkSlip(StrEnum):
    """What the paper itself gets wrong. A finding, never repaired."""
    NONE = "none"
    PRODUCT_WRONG = "product_wrong"  # the row does not multiply out
    FACTOR_MISMATCH = "factor_mismatch"  # it multiplies out only with another size (depth 0.07 written, 0.10 used)
    SUM_WRONG = "sum_wrong"
    CARRY_WRONG = "carry_wrong"
    COPIED_WRONG = "copied_wrong"


class Row(BaseModel):
    id: str
    paper_id: str
    page_id: str
    order: int
    basis: str | None = None         # what a total of a book is: gross, deductions, net, limited ("Qty Ltd to"), other_book (measured in a book that is named here), direct (one figure, no sizes: "50.0 m @ 474.13")
    kind: str                        # measurement, total, part_total, book_rate, book_amount, brought_forward, carried_forward, rate_line, invoice_line, pipe_line, material_line, test_line, bill_line, heading, note, struck_out
    item_no: str | None = None       # item of the agreement it belongs to
    said_item: str | None = None     # the item of the agreement that a person named for a line of the bill
    description: str = ""
    figures: dict[str, Figure] = {}
    slip: ClerkSlip = ClerkSlip.NONE
    slip_text: str | None = None     # "12.00 x 0.60 x 0.90 is 6.48, the book says 8.48"
    should_be: Decimal | None = None


class PaperKind(StrEnum):
    AGREEMENT = "agreement"          # contract with items, units, rates, quantity limits
    MEASUREMENT_BOOK = "measurement_book"
    INVOICE = "invoice"              # supplier's invoice for material
    TEST_REPORT = "test_report"
    LAST_BILL = "last_bill"
    RUNNING_BILL = "running_bill"    # the bill being checked
    RATE_CONTRACT = "rate_contract"  # freight
    LORRY_RECEIPT = "lorry_receipt"  # freight, usually handwritten
    FREIGHT_BILL = "freight_bill"
    OTHER = "other"


class TypedRow(BaseModel):
    """A row that Milaan left out, as a person typed it from the page."""
    id: str
    kind: str                        # bill_line, measurement, rate_line, invoice_line
    item_no: str | None = None
    description: str = ""
    unit: str | None = None
    figures: dict[str, str] = {}     # field -> the figure as it is written
    box: list[float] | None = None   # where it stands: left, top, right, bottom, as shares of the page
    who: str = ""
    at: str = ""


class Page(BaseModel):
    id: str
    paper_id: str | None
    number: int
    image_url: str                   # upright, flattened
    original_url: str                # exactly as uploaded
    width: int
    height: int
    quality: str = "ok"              # ok, retake, private (a bank or identity paper: set aside, not read)
    quality_reason: str | None = None
    file_name: str = ""              # the name the file had when it was sent in
    marks: list[dict] = []           # {"kind": "stamp|signature|tick|struck_out", "box": Box}
    said_kind: PaperKind | None = None   # what a person said this paper is. It counts more than any word on it
    rows_missing: bool = False       # a person said that Milaan left out a row of this page
    typed_rows: list[TypedRow] = []  # rows that a person typed because Milaan left them out
    said_items: dict[str, list[str]] = {}    # row -> [item number, who said it]: a row whose number could not be read or matched


class Paper(BaseModel):
    id: str
    project_id: str
    kind: PaperKind
    title: str
    number: str | None = None        # "MB 225318", "RA Bill 3", invoice number
    date: str | None = None
    party: str | None = None
    page_ids: list[str] = []
    page_numbers: list[str | None] = []  # what is printed on each page, next to page_ids: "41", "42". None = no number on it
    fields: dict[str, Figure] = {}   # header and footer figures
    rows: list[Row] = []
    short_pages: list[str] = []      # pages on which a person missed a row: no difference is held against such a page
    cut_pages: list[str] = []        # pages whose picture also shows a part of another page, with rows on it that can't all be read: the same goes for them


class Result(StrEnum):
    PASS = "pass"
    HOLD = "hold"                    # a proved difference
    ASK = "ask"                      # a figure is still open and it matters
    CANNOT_CHECK = "cannot_check"    # a paper is missing or a box is blank
    NOTE = "note"                    # real, but too small to stop money


class Check(BaseModel):
    """One rule applied to one bill line (or to the whole bill when line_id is None)."""
    id: str
    rule: str                        # stable name: measured_vs_billed, rate_vs_agreement, previous_vs_last_bill ...
    stage: str                       # agreement, measurement, materials, running_bill, final_bill, freight
    line_id: str | None = None
    result: Result
    title: str                       # "The price is higher than agreed"
    steps: list[str]                 # short plain lines: what was read, what was worked out, what it should match
    rupees: Decimal = Decimal(0)     # money this check says should not be paid (0 if none)
    figures: list[str] = []          # every figure used, so the screen can box them
    papers: list[str] = []


class BillLine(BaseModel):
    id: str
    item_no: str
    description: str
    unit: str
    claimed_qty: Decimal | None
    measured_qty: Decimal | None
    claimed_rate: Decimal | None
    agreed_rate: Decimal | None
    claimed_amount: Decimal | None
    read_amount: Decimal | None = None   # the claimed amount as it was read, while no sum and no person has confirmed it
    payable_amount: Decimal | None   # the most the papers support so far: claimed less held. None when that isn't known yet
    waiting_amount: Decimal = Decimal(0)  # the part of it that still hangs on an open figure or a missing paper
    waits_for: str | None = None     # paper: something is not in the file, and no answer can replace it. person: every paper is there, a figure has to be read
    result: Result
    reason: str                      # one line
    check_ids: list[str] = []
    decided_by: str | None = None
    decision: str | None = None      # paid, held, accepted_with_reason
    decision_reason: str | None = None
    asks: bool = True                # the bill asks for money here, as far as anybody can tell. A row without an amount and without a quantity needs no decision
    link: bool = False               # nobody knows yet which item of the agreement this is: a person can say it
    link_hint: str | None = None     # the one item of the agreement with exactly the same rate
    where: str = ""                  # "row 3, page 2" of the bill: what a line without a number and without words is known by
    version: str = ""                 # changes whenever anything on this line changes. A decision names the version that was on the screen


class Question(BaseModel):
    id: str
    figure_id: str
    field: str = ""                  # which figure is asked for: quantity, rate, amount ... The screen names the column
    unit: str = ""                   # its unit, when the paper gives one
    crop_url: str                    # the ink, cut out
    context_url: str                 # the row around it
    text: str                        # "What is written in the ring?" The screen never shows our guess first.
    rupees: Decimal                  # money that hangs on it
    settles: int                     # how many figures an answer is expected to settle
    options: list[str] = []          # only for page questions such as "is the depth 0.07 or 0.10?", and for "which item?"
    labels: list[str] = []           # which item?: the words of each option. Then any other item of the bill can be typed as well
    applies_to: list[str] = []       # a page question: every figure the one answer is stored for. Empty = figure_id only
    where: str = ""                  # a short place: "measurement book, page 42, row 5"
    second_person: bool = False      # the first answer did not match the ink; somebody else must read it
    first_answer_by: str | None = None  # who gave it. Never what they wrote
    given_up_by: str | None = None   # this person looked and could not read it. Somebody else can look again


class Found(BaseModel):
    """One search hit."""
    page_id: str
    paper_id: str
    box: Box | None
    quote: str                       # what Patram reads there
    p: float
    why: str                         # "invoice number", "same words", "linked from RA Bill 3 line 4"


class Step(BaseModel):
    """One step of a search, told to the person who asked."""
    name: str
    text: str


class WorkedRow(BaseModel):
    """One row that went into a worked-out answer."""
    page_id: str
    paper_id: str
    figure_id: str | None = None
    box: Box | None = None
    label: str                       # "Item 26, Pointing to stone wall"
    text: str = ""                   # the figure as it is written
    value: Decimal | None = None
    state: State = State.ACCEPT


class Worked(BaseModel):
    """An answer that stands on no page: a total, a count, a comparison."""
    status: str                      # proven: every figure in it is. partly: some are still open
    value: Decimal | None = None
    unit: str = ""
    shown: str = ""                  # the answer as it is written here: "Rs 19,01,288.00"
    proven: int = 0
    open: int = 0
    rows: list[WorkedRow] = []
    part: str = ""                   # why this is not the whole: a row is missing on a page it was worked out from


class Answer(BaseModel):
    question: str
    found: list[Found] = []
    not_found: bool = False
    text: str = ""                   # one or two sentences built from quotes only
    linked: list[str] = []           # paper ids on the path
    steps: list[Step] = []           # how it was searched, in order
    best: float | None = None        # how well the best piece answers, and how well it must
    needed: float | None = None
    worked: Worked | None = None     # set when the answer was worked out and not found


class Gap(BaseModel):
    """Something that is still open on a bill, whatever has been decided about its lines. It is told on every screen and in every file that goes out."""
    kind: str                        # reading, no_bill, no_amounts, not_read, undecided, row_missing, amount_unread, questions, unreadable, page_note
    text: str                        # one or two plain sentences
    draft: bool = False              # with it, what goes out is a draft
    n: int = 0
    page_id: str | None = None
    line_id: str | None = None


class Checklist(BaseModel):
    kind: PaperKind
    needed_for: list[str]
    state: str                       # present, paper_missing
    paper_ids: list[str] = []


class Progress(BaseModel):
    stage: str                       # prepare, read, solve, check, done
    done: int
    total: int


class Project(BaseModel):
    id: str
    name: str
    pack: str                        # construction, freight
    release: str                     # numbered release: weights + prompts + rules + tables + code
    checklist: list[Checklist] = []
    papers: list[Paper] = []
    done_at: str | None = None       # somebody marked the bill as finished
    gone_at: str | None = None       # it lies in the bin since
    progress: Progress = Progress(stage="done", done=0, total=0)
    claimed: Decimal = Decimal(0)
    payable: Decimal = Decimal(0)
    held: Decimal = Decimal(0)
    held_by_person: Decimal = Decimal(0)  # the part of it that no paper contradicts: an engineer holds it until it is checked
    waiting: Decimal = Decimal(0)    # money behind open questions and missing papers
    waiting_paper: Decimal = Decimal(0)  # the part of it that waits for a paper
    unsure: Decimal = Decimal(0)     # amounts that were read but not confirmed yet; they are in none of the sums above
    unsure_lines: int = 0            # lines of the bill whose amount is not confirmed yet
    gaps: list[Gap] = []             # what is still open, the most serious first
    draft: bool = False              # what goes out now would be a draft


class Event(BaseModel):
    """One line of the record. Each carries the seal of the one before, so an edit breaks the chain."""
    at: str
    who: str
    what: str                        # read, solved, answered, decided, exported, release_changed
    about: str
    before: str | None = None
    after: str | None = None
    release: str
    seal: str = Field(description="sha256 of the line before + this line")


class Look(BaseModel):
    """One look Patram took at one figure."""
    how: str                         # alone in its box, closer, with more around it
    text: str | None = None          # not given while the figure is open: nobody who still has to read the ink may be led
    first: str | None = None         # the first answer, when it was asked again
    sure: float | None = None        # the model's own opinion. Never a proof


class Stage(BaseModel):
    id: str                          # picture, layout, page, lines, boxes, strips, closer, proof
    title: str
    text: str
    looks: int = 0                   # how often Patram looked
    tokens: int = 0
    seconds: float = 0               # the longest single look
    boxes: list[list[float]] = []    # where it looked: left, top, right, bottom, as shares of the page


class PageStory(BaseModel):
    """How one page was read, from the picture to the proof."""
    page_id: str
    release: str
    seconds: float | None = None     # the whole page, start to end
    stages: list[Stage] = []
    tables: list[dict] = []          # {"x": [column edges], "rows": [[top, bottom]], "head": n}, as shares of the page
    marks: list[dict] = []
    looks: dict[str, list[Look]] = {}    # figure id -> what every look at it said


class Measure(BaseModel):
    value: str
    text: str
    note: str = ""
    step: str | None = None          # the step of the pipeline it was measured on; the first page shows it there


class RealFile(BaseModel):
    name: str
    about: str
    pages: int


class Curve(BaseModel):
    id: str                          # look, agree, proof
    name: str
    points: list[list[float]]        # [share accepted, share wrong among them], strict to loose


class Chosen(BaseModel):
    share: float
    error: float
    accepted: int
    wrong: int


class TradeOff(BaseModel):
    papers: int
    figures: int
    practice: int                    # papers the bar was chosen on, never the same ones
    promise: float                   # at most this share wrong
    curves: list[Curve]
    proof: Chosen                    # only what a sum or a second paper proves
    chosen: Chosen                   # proof, or all looks agree above the bar


class Part(BaseModel):
    name: str
    figures: int
    right: int
    accepted: int
    wrong: int                       # accepted, and not what stands on the paper


class Damage(BaseModel):
    name: str
    level: int
    right: float
    accepted: float
    wrong: int


class Spoken(BaseModel):
    name: str
    pictures: int
    plain: float                     # words right, before tuning
    tuned: float


class Unseen(BaseModel):
    """One blind test: papers nobody had looked at, read once with the code locked."""
    name: str
    bills: int
    pages: int                       # pages typed by eye
    figures: int                     # figures of these pages in the key
    right: int
    accepted: int                    # of the figures in the key
    all_accepted: int                # with the accepted ones that are not in the key. Those were looked up on the page
    wrong: int                       # among all accepted
    unseen: int


class Quality(BaseModel):
    measured: str
    reader: str
    trade: TradeOff
    real: list[Part]
    real_file: RealFile
    blind: list[Unseen]
    asked: int                       # figures of the real file a person is asked about
    unseen: int
    damage: list[Damage]
    damage_figures: int
    languages: list[Spoken]
    search: list[Measure]
    speed: list[Measure]
