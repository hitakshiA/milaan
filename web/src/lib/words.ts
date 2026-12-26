import type { ClerkSlip, PaperKind, ProofKind, Result } from "../types";

export const PAPER: Record<PaperKind, string> = {
  agreement: "Agreement", measurement_book: "Measurement book", invoice: "Supplier invoices", test_report: "Test reports", last_bill: "Last bill",
  running_bill: "The bill", rate_contract: "Rate contract", lorry_receipt: "Lorry receipts", freight_bill: "Freight bill", other: "Other papers",
};
/** What each kind of paper is, for somebody who has never seen one. */
export const PAPER_HELP: Record<PaperKind, string> = {
  agreement: "The price that was agreed for each kind of work.", measurement_book: "What the engineer measured on site, written by hand.", invoice: "What was bought, and for how much.", test_report: "What the laboratory found when it tested the material.", last_bill: "What was already paid before.",
  running_bill: "What the contractor asks to be paid, line by line.", rate_contract: "The price that was agreed for each route.", lorry_receipt: "What each lorry carried, signed when it was handed over.", freight_bill: "What the transporter asks to be paid.", other: "Papers of another kind, such as the certificate that the work is finished.",
};
export const PAPER_SHORT: Record<PaperKind, string> = {
  agreement: "Agreement", measurement_book: "Measurement book", invoice: "Invoice", test_report: "Test report", last_bill: "Last bill",
  running_bill: "Bill", rate_contract: "Contract", lorry_receipt: "Receipt", freight_bill: "Freight bill", other: "Paper",
};
export const RESULT: Record<Result, string> = { pass: "Papers agree", hold: "On hold", ask: "Needs a person", cannot_check: "No proof found", note: "Papers agree" };
export const RESULT_HELP: Record<Result, string> = {
  pass: "Every paper says the same.", hold: "The papers disagree.", ask: "Something on the papers is unclear, so a person has to look.",
  cannot_check: "No page with the proof was found. It may not be in the pile, or its row is not matched to this one yet.", note: "Every paper says the same. There is a small remark.",
};
export const PROOF: Record<ProofKind, string> = {
  row_product: "The multiplication works out", page_sum: "The sum adds up", carry: "Carried over correctly", amount: "Quantity times price fits", second_paper: "A second paper says the same", pdf_text: "Typed text inside the PDF", in_words: "Written out in words too", alike: "Typed, and read the same every time, which is not enough for money", person: "A person read it",
};
export const SLIP: Record<ClerkSlip, string> = {
  none: "", product_wrong: "Multiplied wrongly", factor_mismatch: "Another size was used", sum_wrong: "Added wrongly", carry_wrong: "Carried wrongly", copied_wrong: "Copied wrongly",
};
export const DECISION: Record<string, string> = { paid: "Approved", held: "Held", accepted_with_reason: "Approved with a reason" };
export const STAGE: [string, string][] = [["prepare", "Straighten the pages"], ["read", "Read every page with Patram"], ["solve", "Prove the numbers with sums"], ["check", "Compare the papers"], ["done", "Ready"]];
const FIELD: Record<string, string> = {
  no: "Number", number: "Number", upto: "Up to date", up_to_date: "Up to date", previous: "Up to last bill", brought_forward: "Brought forward", carried_forward: "Carried forward",
  invoice_no: "Invoice no.", pipe_no: "Pipe no.", receipt_no: "Receipt no.", agreement_no: "Agreement no.", unit_weight: "Weight per m", cast_on: "Cast on", note: "Text",
  part_total: "Total of the part", book_rate: "Rate in the book", book_amount: "Amount in the book", basis: "Worked out on", welfare_fund: "Welfare fund", deductions_total: "All deductions",
  breadth_1: "Width at one end", breadth_2: "Width at the other end",
  qty_agreement: "Quantity agreed", lr_no: "Receipt no.", agreed_rate: "Rate agreed", agreed_amount: "Amount agreed", qty_last_bill: "Quantity up to last bill", previous_rate: "Rate up to last bill", previous_amount: "Amount up to last bill",
  qty_this_bill: "Quantity this bill", qty_upto_date: "Quantity up to date", upto_rate: "Rate up to date", upto_amount: "Amount up to date", grand_total: "Grand total", added: "Added", taken_off: "Taken off", limited: "Limited to",
};
/** The other names come from the printed form itself: "3. Admin Apprl. No." arrives as 3_admin_apprl_no. The count in front goes, and a word cut short is written out. A name of 60 letters was cut by the server, mostly inside a word. */
const CUT: Record<string, string> = { m_b: "measurement book", no_date: "no. and date", no: "no.", apprl: "approval", admin: "administrative", tech: "technical", sanc: "sanction", tend: "tender", notn: "notification", agree: "agreement", dt: "date", est: "estimated" };
export const fieldName = (name: string) => { const f = name.replace(/^(?:\d{1,2}|[a-h])_(?=[a-z]{2})/, ""), t = f.replace(/(?<=^|_)(m_b|no_date|[a-z]+)(?=_|$)/g, (w) => CUT[w] ?? w).replace(/_/g, " "); return FIELD[f] ?? t.charAt(0).toUpperCase() + (name.length < 60 ? t : t.replace(/ \S*$/, " …")).slice(1); };
/** The words that tell one line of a bill from the next: city texts run to half a page, and all begin alike. */
const DOING = "(?:providing|supplying|constructing|fixing|laying|placing|hand packing|applying|removing|making)", OPEN = new RegExp(`^${DOING}(?:(?:, and|,| and| &) ${DOING})*\\s+`, "i"), IDLE = /^(?:(?:the|of|in position|to site|on wall surface|special make|size|in cement concrete [\d:]+|[\d.]+ ?kg ?\/ ?sqm)\s+)+/i, STOP = /\s(?:with|in|for|as per|using|including|having|side hung|approved|(?:of )?(?:design |approved )?mix|of approved)\b|[(:;]|(?<=\w)\/|\.\s|,\s/gi;
export const brief = (s: string) => {
  let t = s.replace(/\s+/g, " ").trim().replace(OPEN, "").replace(IDLE, ""); const end = [...t.matchAll(STOP)].find((m) => m.index >= 14)?.index ?? t.length;
  t = t.slice(0, end); if (t.length > 54) t = t.slice(0, 54).replace(/\s\S*$/, "");
  if (t.replace(/[^A-Z]/g, "").length > t.length * 0.6) t = t.toLowerCase();
  return t.replace(/[\s,./]+$/, "").replace(/^./, (c) => c.toUpperCase());
};
/** Units as people say them. */
const UNIT: Record<string, string> = { sqm: "sq m", cum: "cubic m", mtr: "m", rmt: "m", mt: "tonne" }; export const unit = (u: string) => UNIT[u.toLowerCase()] ?? u;
export const SIZES = ["number", "length", "breadth", "depth", "unit_weight"];

/** Money that an engineer holds although no paper contradicts it. */
export const KEPT = ["Held by an engineer", "No paper contradicts it. The engineer waits for something first."] as const;
/** The reason of a line without the counting behind it. */
export const why = (reason: string) => reason.replace(/\. Still open: .*$/, "").replace(/, and \d+ more$/, "");
/** Two papers that count in different units, as the check says it. */
export const clash = (c?: { rule: string; steps: string[] } | null): [agreed: string, billed: string] | null => { const m = c?.rule === "unit_vs_agreement" ? /price is per (.+?)\. The bill uses it per (.+?)\./.exec(c.steps[0] ?? "") : null; return m ? [m[1]!, m[2]!] : null; };
