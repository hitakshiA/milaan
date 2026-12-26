/** The kinds of bill, as the screens name them. One entry for each Pack in milaan/rules/packs.py. */
import type { PaperKind } from "../types";

interface Pack {
  /** On the button for a new bill. */ label: string;
  /** What a line of the bill is called. */ line: string;
  /** Who asks for the money. */ who: string;
  /** The papers a page can be, the bill first. */ kinds: PaperKind[];
  /** The papers on the empty page of a new bill. */ pile: PaperKind[];
}
export const PACKS: Record<string, Pack> = {
  construction: { label: "Works bill", line: "Item", who: "contractor", kinds: ["running_bill", "measurement_book", "agreement", "last_bill", "test_report", "invoice", "other"], pile: ["measurement_book", "agreement", "running_bill", "invoice", "test_report"] },
  freight: { label: "Transport bill", line: "Line", who: "transporter", kinds: ["freight_bill", "lorry_receipt", "rate_contract", "other"], pile: ["lorry_receipt", "rate_contract", "freight_bill"] },
};
export const packOf = (name?: string): Pack => PACKS[name ?? ""] ?? PACKS.construction!;
/** The papers that ask for money. */
export const BILL: PaperKind[] = Object.values(PACKS).map((p) => p.kinds[0]!);
