// Written by scripts/gen_types.py from milaan/types.py. Do not edit by hand.
// Decimal values travel as strings.

/** Where it is on the upright page picture. Fractions of width and height, 0 to 1. Comes from our own cutting, never from a model. */
export interface Box {
  page_id: string;
  x0: number;
  y0: number;
  x1: number;
  y1: number;
}

export type State =
  | "accept" // proved by sums or a second paper, or seen by a person
  | "review" // likely readings, no proof yet
  | "cannot_read" // no reading is likely enough
  | "blank" // the box is empty on the paper
  | "paper_missing" // the paper that should hold it is not in the file
;

export type ProofKind =
  | "row_product" // number x length x breadth x depth = quantity
  | "page_sum" // rows add up to the written total
  | "carry" // carried forward = brought forward on the next page
  | "amount" // quantity x rate = amount
  | "second_paper" // another paper says the same
  | "in_words" // the same paper writes the figure out in words
  | "pdf_text" // the file holds the figure as computer text, nothing was read from a picture
  | "alike" // typed, not handwritten, and every separate look read the same. A measured rule and no proof (links.proved): never used for handwriting, never enough for money
  | "person" // a person looked at the ink
;

export interface Proof {
  kind: ProofKind;
  text: string; // one plain sentence: "2 x 28.00 x 1.35 = 75.60"
  figures: string[]; // the other figures used
}

export interface Candidate {
  text: string; // as it would be written, "12.60"
  p: number;
}

export interface Figure {
  id: string;
  field: string; // number, length, breadth, depth, quantity, rate, amount, total, brought_forward, invoice_no ...
  text: string | null; // as written on the paper, including the clerk's own mistakes
  value: string | null;
  unit: string | null;
  unit_seen: boolean | null; // a look at this line alone says the same unit (True) or another one (False); None: no such look
  state: State;
  proofs: Proof[];
  blocker: string | null; // what is missing when it is not accepted: "page total can't be read"
  candidates: Candidate[];
  box: Box | null;
  read_by: string; // patram, person, pdf
}

/** What the paper itself gets wrong. A finding, never repaired. */
export type ClerkSlip =
  | "none"
  | "product_wrong" // the row does not multiply out
  | "factor_mismatch" // it multiplies out only with another size (depth 0.07 written, 0.10 used)
  | "sum_wrong"
  | "carry_wrong"
  | "copied_wrong"
;

export interface Row {
  id: string;
  paper_id: string;
  page_id: string;
  order: number;
  basis: string | null; // what a total of a book is: gross, deductions, net, limited ("Qty Ltd to"), other_book (measured in a book that is named here), direct (one figure, no sizes: "50.0 m @ 474.13")
  kind: string; // measurement, total, part_total, book_rate, book_amount, brought_forward, carried_forward, rate_line, invoice_line, pipe_line, material_line, test_line, bill_line, heading, note, struck_out
  item_no: string | null; // item of the agreement it belongs to
  said_item: string | null; // the item of the agreement that a person named for a line of the bill
  description: string;
  figures: Record<string, Figure>;
  slip: ClerkSlip;
  slip_text: string | null; // "12.00 x 0.60 x 0.90 is 6.48, the book says 8.48"
  should_be: string | null;
}

export type PaperKind =
  | "agreement" // contract with items, units, rates, quantity limits
  | "measurement_book"
  | "invoice" // supplier's invoice for material
  | "test_report"
  | "last_bill"
  | "running_bill" // the bill being checked
  | "rate_contract" // freight
  | "lorry_receipt" // freight, usually handwritten
  | "freight_bill"
  | "other"
;

/** A row that Milaan left out, as a person typed it from the page. */
export interface TypedRow {
  id: string;
  kind: string; // bill_line, measurement, rate_line, invoice_line
  item_no: string | null;
  description: string;
  unit: string | null;
  figures: Record<string, string>; // field -> the figure as it is written
  box: number[] | null; // where it stands: left, top, right, bottom, as shares of the page
  who: string;
  at: string;
}

export interface Page {
  id: string;
  paper_id: string | null;
  number: number;
  image_url: string; // upright, flattened
  original_url: string; // exactly as uploaded
  width: number;
  height: number;
  quality: string; // ok, retake, private (a bank or identity paper: set aside, not read)
  quality_reason: string | null;
  file_name: string; // the name the file had when it was sent in
  marks: Record<string, unknown>[]; // {"kind": "stamp|signature|tick|struck_out", "box": Box}
  said_kind: PaperKind | null; // what a person said this paper is. It counts more than any word on it
  rows_missing: boolean; // a person said that Milaan left out a row of this page
  typed_rows: TypedRow[]; // rows that a person typed because Milaan left them out
  said_items: Record<string, string[]>; // row -> [item number, who said it]: a row whose number could not be read or matched
}

export interface Paper {
  id: string;
  project_id: string;
  kind: PaperKind;
  title: string;
  number: string | null; // "MB 225318", "RA Bill 3", invoice number
  date: string | null;
  party: string | null;
  page_ids: string[];
  page_numbers: (string | null)[]; // what is printed on each page, next to page_ids: "41", "42". None = no number on it
  fields: Record<string, Figure>; // header and footer figures
  rows: Row[];
  short_pages: string[]; // pages on which a person missed a row: no difference is held against such a page
}

export type Result =
  | "pass"
  | "hold" // a proved difference
  | "ask" // a figure is still open and it matters
  | "cannot_check" // a paper is missing or a box is blank
  | "note" // real, but too small to stop money
;

/** One rule applied to one bill line (or to the whole bill when line_id is None). */
export interface Check {
  id: string;
  rule: string; // stable name: measured_vs_billed, rate_vs_agreement, previous_vs_last_bill ...
  stage: string; // agreement, measurement, materials, running_bill, final_bill, freight
  line_id: string | null;
  result: Result;
  title: string; // "The price is higher than agreed"
  steps: string[]; // short plain lines: what was read, what was worked out, what it should match
  rupees: string; // money this check says should not be paid (0 if none)
  figures: string[]; // every figure used, so the screen can box them
  papers: string[];
}

export interface BillLine {
  id: string;
  item_no: string;
  description: string;
  unit: string;
  claimed_qty: string | null;
  measured_qty: string | null;
  claimed_rate: string | null;
  agreed_rate: string | null;
  claimed_amount: string | null;
  read_amount: string | null; // the claimed amount as it was read, while no sum and no person has confirmed it
  payable_amount: string | null; // the most the papers support so far: claimed less held. None when that isn't known yet
  waiting_amount: string; // the part of it that still hangs on an open figure or a missing paper
  waits_for: string | null; // paper: something is not in the file, and no answer can replace it. person: every paper is there, a figure has to be read
  result: Result;
  reason: string; // one line
  check_ids: string[];
  decided_by: string | null;
  decision: string | null; // paid, held, accepted_with_reason
  decision_reason: string | null;
  asks: boolean; // the bill asks for money here, as far as anybody can tell. A row without an amount and without a quantity needs no decision
  link: boolean; // nobody knows yet which item of the agreement this is: a person can say it
  link_hint: string | null; // the one item of the agreement with exactly the same rate
  where: string; // "row 3, page 2" of the bill: what a line without a number and without words is known by
  version: string; // changes whenever anything on this line changes. A decision names the version that was on the screen
}

export interface Question {
  id: string;
  figure_id: string;
  field: string; // which figure is asked for: quantity, rate, amount ... The screen names the column
  unit: string; // its unit, when the paper gives one
  crop_url: string; // the ink, cut out
  context_url: string; // the row around it
  text: string; // "What is written in the ring?" The screen never shows our guess first.
  rupees: string; // money that hangs on it
  settles: number; // how many figures an answer is expected to settle
  options: string[]; // only for page questions such as "is the depth 0.07 or 0.10?", and for "which item?"
  labels: string[]; // which item?: the words of each option. Then any other item of the bill can be typed as well
  applies_to: string[]; // a page question: every figure the one answer is stored for. Empty = figure_id only
  where: string; // a short place: "measurement book, page 42, row 5"
  second_person: boolean; // the first answer did not match the ink; somebody else must read it
  first_answer_by: string | null; // who gave it. Never what they wrote
  given_up_by: string | null; // this person looked and could not read it. Somebody else can look again
}

/** One search hit. */
export interface Found {
  page_id: string;
  paper_id: string;
  box: Box | null;
  quote: string; // what Patram reads there
  p: number;
  why: string; // "invoice number", "same words", "linked from RA Bill 3 line 4"
}

/** One step of a search, told to the person who asked. */
export interface Step {
  name: string;
  text: string;
}

/** One row that went into a worked-out answer. */
export interface WorkedRow {
  page_id: string;
  paper_id: string;
  figure_id: string | null;
  box: Box | null;
  label: string; // "Item 26, Pointing to stone wall"
  text: string; // the figure as it is written
  value: string | null;
  state: State;
}

/** An answer that stands on no page: a total, a count, a comparison. */
export interface Worked {
  status: string; // proven: every figure in it is. partly: some are still open
  value: string | null;
  unit: string;
  shown: string; // the answer as it is written here: "Rs 19,01,288.00"
  proven: number;
  open: number;
  rows: WorkedRow[];
  part: string; // why this is not the whole: a row is missing on a page it was worked out from
}

export interface Answer {
  question: string;
  found: Found[];
  not_found: boolean;
  text: string; // one or two sentences built from quotes only
  linked: string[]; // paper ids on the path
  steps: Step[]; // how it was searched, in order
  best: number | null; // how well the best piece answers, and how well it must
  needed: number | null;
  worked: Worked | null; // set when the answer was worked out and not found
}

/** Something that is still open on a bill, whatever has been decided about its lines. It is told on every screen and in every file that goes out. */
export interface Gap {
  kind: string; // reading, no_bill, no_amounts, not_read, undecided, row_missing, amount_unread, questions, unreadable, page_note
  text: string; // one or two plain sentences
  draft: boolean; // with it, what goes out is a draft
  n: number;
  page_id: string | null;
  line_id: string | null;
}

export interface Checklist {
  kind: PaperKind;
  needed_for: string[];
  state: string; // present, paper_missing
  paper_ids: string[];
}

export interface Progress {
  stage: string; // prepare, read, solve, check, done
  done: number;
  total: number;
}

export interface Project {
  id: string;
  name: string;
  pack: string; // construction, freight
  release: string; // numbered release: weights + prompts + rules + tables + code
  checklist: Checklist[];
  papers: Paper[];
  done_at: string | null; // somebody marked the bill as finished
  gone_at: string | null; // it lies in the bin since
  progress: Progress;
  claimed: string;
  payable: string;
  held: string;
  held_by_person: string; // the part of it that no paper contradicts: an engineer holds it until it is checked
  waiting: string; // money behind open questions and missing papers
  waiting_paper: string; // the part of it that waits for a paper
  unsure: string; // amounts that were read but not confirmed yet; they are in none of the sums above
  unsure_lines: number; // lines of the bill whose amount is not confirmed yet
  gaps: Gap[]; // what is still open, the most serious first
  draft: boolean; // what goes out now would be a draft
}

/** One line of the record. Each carries the seal of the one before, so an edit breaks the chain. */
export interface Event {
  at: string;
  who: string;
  what: string; // read, solved, answered, decided, exported, release_changed
  about: string;
  before: string | null;
  after: string | null;
  release: string;
  seal: string;
}

/** One look Patram took at one figure. */
export interface Look {
  how: string; // alone in its box, closer, with more around it
  text: string | null; // not given while the figure is open: nobody who still has to read the ink may be led
  first: string | null; // the first answer, when it was asked again
  sure: number | null; // the model's own opinion. Never a proof
}

export interface Stage {
  id: string; // picture, layout, page, lines, boxes, strips, closer, proof
  title: string;
  text: string;
  looks: number; // how often Patram looked
  tokens: number;
  seconds: number; // the longest single look
  boxes: number[][]; // where it looked: left, top, right, bottom, as shares of the page
}

/** How one page was read, from the picture to the proof. */
export interface PageStory {
  page_id: string;
  release: string;
  seconds: number | null; // the whole page, start to end
  stages: Stage[];
  tables: Record<string, unknown>[]; // {"x": [column edges], "rows": [[top, bottom]], "head": n}, as shares of the page
  marks: Record<string, unknown>[];
  looks: Record<string, Look[]>; // figure id -> what every look at it said
}

export interface Measure {
  value: string;
  text: string;
  note: string;
  step: string | null; // the step of the pipeline it was measured on; the first page shows it there
}

export interface RealFile {
  name: string;
  about: string;
  pages: number;
}

export interface Curve {
  id: string; // look, agree, proof
  name: string;
  points: number[][]; // [share accepted, share wrong among them], strict to loose
}

export interface Chosen {
  share: number;
  error: number;
  accepted: number;
  wrong: number;
}

export interface TradeOff {
  papers: number;
  figures: number;
  practice: number; // papers the bar was chosen on, never the same ones
  promise: number; // at most this share wrong
  curves: Curve[];
  proof: Chosen; // only what a sum or a second paper proves
  chosen: Chosen; // proof, or all looks agree above the bar
}

export interface Part {
  name: string;
  figures: number;
  right: number;
  accepted: number;
  wrong: number; // accepted, and not what stands on the paper
}

export interface Damage {
  name: string;
  level: number;
  right: number;
  accepted: number;
  wrong: number;
}

export interface Spoken {
  name: string;
  pictures: number;
  plain: number; // words right, before tuning
  tuned: number;
}

/** One blind test: papers nobody had looked at, read once with the code locked. */
export interface Unseen {
  name: string;
  bills: number;
  pages: number; // pages typed by eye
  figures: number; // figures of these pages in the key
  right: number;
  accepted: number; // of the figures in the key
  all_accepted: number; // with the accepted ones that are not in the key. Those were looked up on the page
  wrong: number; // among all accepted
  unseen: number;
}

export interface Quality {
  measured: string;
  reader: string;
  trade: TradeOff;
  real: Part[];
  real_file: RealFile;
  blind: Unseen[];
  asked: number; // figures of the real file a person is asked about
  unseen: number;
  damage: Damage[];
  damage_figures: number;
  languages: Spoken[];
  search: Measure[];
  speed: Measure[];
}
