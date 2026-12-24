import type { ClerkSlip, PaperKind, ProofKind, Result } from "../types";

export const PAPER: Record<PaperKind, string> = {
  agreement: "Agreement", measurement_book: "Measurement book", invoice: "Supplier invoices", test_report: "Test reports", last_bill: "Last bill",
  running_bill: "This bill", rate_contract: "Rate contract", lorry_receipt: "Lorry receipts", freight_bill: "Freight bill", other: "Other papers",
};
export const PAPER_SHORT: Record<PaperKind, string> = {
  agreement: "Agreement", measurement_book: "Book", invoice: "Invoice", test_report: "Test report", last_bill: "Last bill",
  running_bill: "This bill", rate_contract: "Contract", lorry_receipt: "Receipt", freight_bill: "Freight bill", other: "Paper",
};
export const RESULT: Record<Result, string> = { pass: "Pay", hold: "Hold", ask: "Ask", cannot_check: "Can't check", note: "Pay, with note" };
export const RESULT_HELP: Record<Result, string> = {
  pass: "Every paper agrees.", hold: "A proved difference between the papers.", ask: "A figure is still open and it matters.",
  cannot_check: "A paper is missing or a box is blank.", note: "Real, but too small to stop money.",
};
export const PROOF: Record<ProofKind, string> = {
  row_product: "Row multiplies out", page_sum: "Adds up", carry: "Carried forward", amount: "Quantity x rate", second_paper: "Second paper", pdf_text: "Computer text in the PDF", in_words: "Written out in words", alike: "Typed, read alike", person: "Seen by a person",
};
export const SLIP: Record<ClerkSlip, string> = {
  none: "", product_wrong: "Multiplied wrongly", factor_mismatch: "Another size was used", sum_wrong: "Added wrongly", carry_wrong: "Carried wrongly", copied_wrong: "Copied wrongly",
};
export const DECISION: Record<string, string> = { paid: "Paid", held: "Held", accepted_with_reason: "Accepted" };
export const STAGE: [string, string][] = [["prepare", "Straighten pages"], ["read", "Read"], ["solve", "Prove figures"], ["check", "Check papers"], ["done", "Ready"]];
const FIELD: Record<string, string> = {
  no: "Number", number: "No.", upto: "Up to date", up_to_date: "Up to date", previous: "Up to last bill", brought_forward: "Brought forward", carried_forward: "Carried forward",
  invoice_no: "Invoice no.", pipe_no: "Pipe no.", receipt_no: "Receipt no.", agreement_no: "Agreement no.", unit_weight: "Weight per m", cast_on: "Cast on", note: "Text",
  part_total: "Total of the part", book_rate: "Rate in the book", book_amount: "Amount in the book", basis: "Worked out on", welfare_fund: "Welfare fund", deductions_total: "All deductions",
  qty_agreement: "Quantity agreed", agreed_rate: "Rate agreed", agreed_amount: "Amount agreed", qty_last_bill: "Quantity up to last bill", previous_rate: "Rate up to last bill", previous_amount: "Amount up to last bill",
  qty_this_bill: "Quantity this bill", qty_upto_date: "Quantity up to date", upto_rate: "Rate up to date", upto_amount: "Amount up to date", grand_total: "Grand total", added: "Added", taken_off: "Taken off", limited: "Limited to",
};
export const fieldName = (f: string) => FIELD[f] ?? (f.charAt(0).toUpperCase() + f.slice(1)).replace(/_/g, " ");
export const SIZES = ["number", "length", "breadth", "depth", "unit_weight"];
