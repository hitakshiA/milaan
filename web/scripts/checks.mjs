// Rule results for the demo files. Rupees are worked out from the figures in story.mjs.
import { bill, freight, inr, money, measured, pccTrue, carried, D, q2, W, Z } from "./story.mjs";
const minus = (a, b) => q2(D(a) - D(b));
const L = Object.fromEntries(bill.map((b) => [b.item_no, b]));
export const checks = [], lines = [], questions = [], effects = {};
const check = (project, line, rule, stage, result, title, steps, rupees = "0.00", figures = [], papers = []) => {
  const c = { id: `${project}-${line ?? "bill"}-${rule}`, rule, stage, line_id: line ? `${project}-${line}` : null, result, title, steps, rupees, figures, papers };
  checks.push(c); return c;
};
const w = (item, ...r) => check(W, item, ...r);
const b = (n, f) => `b3-${n}-${f}`;

const same = (n, page, u) => w(n, "measured_vs_billed", "measurement", "pass", "Book and bill have the same quantity", [`Measurement book, page ${page}: ${measured[n]} ${u}`, `This bill: ${L[n].qty} ${u}`], "0.00", [`mb${page}-total-q`, b(n, "qty")], ["mb", "b3"]);
const rateOk = (n) => w(n, "rate_vs_agreement", "agreement", "pass", "Rate is the same as the agreement", [`Agreement: Rs ${inr(L[n].agreed)}`, `This bill: Rs ${inr(L[n].rate)}`], "0.00", [`ag2-${n}-rate`, b(n, "rate")], ["ag", "b3"]);
const prevOk = (n) => w(n, "previous_vs_last_bill", "running_bill", "pass", "Quantity up to last bill matches RA Bill 2", [`RA Bill 2: same figure as in this bill`], "0.00", [`b2-${n}-utd`, b(n, "prev")], ["b2", "b3"]);
const amountOk = (n) => w(n, "amount", "running_bill", "pass", "Quantity x rate gives the amount", [`${L[n].qty} x ${L[n].rate} = ${inr(L[n].amount)}`], "0.00", [b(n, "qty"), b(n, "rate"), b(n, "amount")], ["b3"]);
const basics = (n, page, u, skip = []) => { if (page && !skip.includes("same")) same(n, page, u); if (!skip.includes("rate")) rateOk(n); if (!skip.includes("prev")) prevOk(n); if (!skip.includes("amount")) amountOk(n); };

// 1 excavation: row multiplied wrongly, and over the agreement limit
const over = minus(minus(q2(D("452.80") + D(L[1].qty)), "2.00"), "620.00");
w("1", "row_product", "measurement", "hold", "One row of the book is multiplied wrongly", ["Page 41, row 3: 12.00 x 0.60 x 0.90", "Worked out: 6.48 cum", "Written in the book, and ticked: 8.48 cum", "2.00 cum too much x Rs 248.60"], money("2.00", "248.60"), ["mb41-r3-length", "mb41-r3-breadth", "mb41-r3-depth", "mb41-r3-quantity", "mb41-total-q", b(1, "qty")], ["mb", "b3"]);
w("1", "quantity_limit", "agreement", "hold", "Quantity goes over the agreement limit", ["Agreement limit: 620.00 cum", `Up to date in this bill: ${q2(D("452.80") + D(L[1].qty))} cum`, "Less the 2.00 cum already held above", `${over} cum over the limit x Rs 248.60`], money(over, "248.60"), ["ag2-1-limit", b(1, "utd")], ["ag", "b3"]);
basics("1", 41, "cum");

// 2 PCC: the depth question
const pccDiff = minus(L[2].qty, pccTrue), pccRs = money(pccDiff, "4860.00");
const depthFigs = [1, 2, 3, 4, 5, 6].map((i) => `mb42-r${i}-depth`);
const c2 = w("2", "row_product", "measurement", "ask", "The depth on page 42 needs a person", ["Page 42 has six rows with the same depth written in each", "The quantities do not fit the depth as it was read", "A person must look at the ink before we can say which is right", "All six rows depend on the answer"], pccRs, [...depthFigs, "mb42-total-q", b(2, "qty")], ["mb", "b3"]);
basics("2", 42, "cum");
questions.push({ id: "q-depth", project_id: W, figure_id: "mb42-r1-depth", crop_url: "/mock/crops/q-depth.jpg", context_url: "/mock/crops/q-depth-row.jpg", text: "What depth is written in this row?", rupees: pccRs, settles: 6, options: ["0.070", "0.100"], second_person: false, where: "Measurement book, page 42, row 1" });
effects["q-depth"] = { right: "0.070", figures: depthFigs, line: `${W}-2`, checks: { [c2.id]: { result: "hold", title: "Quantity was worked out with the wrong depth", steps: ["Page 42: a person read the depth as 0.070 in the ink", `With 0.070 the six rows come to ${pccTrue} cum`, `The book says ${L[2].qty} cum, which needs a depth of 0.10`, `${pccDiff} cum too much x Rs 4,860.00`] } }, measured: { [`${W}-2`]: pccTrue } };

// 3 RCC: a cube report is missing, 0.01 rounding note
w("3", "cube_test", "materials", "cannot_check", "Cube test report for 14-11-2026 is not in the file", ["Concrete was cast on 14-11-2026 and 21-11-2026", "Cube report CT/0412 covers 21-11-2026 only", "18.27 cum cast on 14-11-2026 has no report", "This is a missing paper, not a failed test"], money("18.27", "7215.40"), ["mb43-total-q", "tc-cast_on"], ["mb", "tc"]);
w("3", "page_sum", "measurement", "note", "Page 43 total is 0.01 more than its rows", ["Rows on page 43 add up to 18.26 cum", "Written total: 18.27 cum", "This is rounding. It does not stop the payment."], "0.00", ["mb43-r1-quantity", "mb43-r2-quantity", "mb43-r3-quantity", "mb43-r4-quantity", "mb43-r5-quantity", "mb43-total-q"], ["mb"]);
w("3", "average_width", "measurement", "pass", "Average width is worked out correctly", ["Page 44, row 2: (0.55 + 0.65) / 2 = 0.60", "2 x 14.00 x 0.60 x 0.15 = 2.52 cum"], "0.00", ["mb44-r2-number", "mb44-r2-length", "mb44-r2-breadth", "mb44-r2-depth", "mb44-r2-quantity"], ["mb"]);
basics("3", 44, "cum");

// 4 steel: previous bill figure copied wrong
w("4", "previous_vs_last_bill", "running_bill", "hold", "The last bill figure is copied wrong", ["RA Bill 2, item 4, up to date: 2,180.00 kg", "This bill, up to last bill: 2,108.00 kg", "72.00 kg would be paid a second time x Rs 78.50"], money("72.00", "78.50"), ["b2-4-utd", b(4, "prev")], ["b2", "b3"]);
w("4", "steel_test", "materials", "pass", "Steel test report covers the invoice", ["Steel test ST/0377 names invoice VST/2291", "Invoice VST/2291 is in the file"], "0.00", ["ts-invoice", "stl-no"], ["ts", "stl"]);
w("4", "measured_total", "measurement", "pass", "The steel rows on page 44 add up", [`Three rows add up to ${inr(measured[4])} kg`], "0.00", ["mb44-s1-quantity", "mb44-s2-quantity", "mb44-s3-quantity", "mb44-steel-q"], ["mb"]);
basics("4", null, "kg", ["prev"]);

// 5 shuttering: clean
w("5", "same_place_twice", "measurement", "pass", "Two rows have the same sizes but different places", ["Page 45, row 5: Tilak Road arm, 16.80 sqm", "Page 45, row 6: Nehru Lane arm, 16.80 sqm", "Two streets, so this is not a repeat"], "0.00", ["mb45-r5-quantity", "mb45-r6-quantity"], ["mb"]);
basics("5", 45, "sqm");

// 6 slabs: page total larger than its rows
w("6", "page_sum", "measurement", "hold", "Page total is more than its rows", ["Page 46: the rows add up to 88.50 sqm", "Written total: 91.20 sqm", "The extra 2.70 sqm is the same as the crossing row", "2.70 sqm x Rs 1,284.00"], money("2.70", "1284.00"), ["mb46-r1-quantity", "mb46-r2-quantity", "mb46-r3-quantity", "mb46-r4-quantity", "mb46-r6-quantity", "mb46-total-q", b(6, "qty")], ["mb", "b3"]);
basics("6", 46, "sqm");

// 7 pipes: measured twice, invoices short, two open pipe numbers
const pipe = money("5.50", "1968.00");
w("7", "pipe_twice", "measurement", "hold", "Pipe 6897 is measured on two pages", ["Page 51, Nehru Lane: pipe 6897, 5.50 m", "Page 52, School crossing: pipe 6897 again, 5.50 m", "One pipe can be paid once: 5.50 m x Rs 1,968.00"], pipe, ["mb51-r3-pipe_no", "mb52-r6-pipe_no"], ["mb"]);
w("7", "invoice_covers_measured", "materials", "hold", "Two pipes have no supplier invoice", ["Invoices SPL/1187, SPL/1204 and SPL/1231 list 40 pipes", "The book measures 43 pipes, one of them twice", "Pipes 6923 and 6924 are on no invoice", "11.00 m x Rs 1,968.00"], money("11.00", "1968.00"), ["mb52-r7-pipe_no", "mb52-r8-pipe_no", "ia-count", "ib-count", "ic-count"], ["mb", "ia", "ib", "ic"]);
[["50", "7", "6889"], ["52", "3", "6916"]].forEach(([pg, r, no], i) => {
  const c = w("7", `pipe_no_${pg}`, "materials", "ask", `A pipe number on page ${pg} can't be read for sure`, [`Page ${pg}, row ${r}: the pipe number is not clear`, "It must match a pipe number on a supplier invoice", "One pipe: 5.50 m x Rs 1,968.00"], pipe, [`mb${pg}-r${r}-pipe_no`], ["mb"]);
  const inv = i ? "SPL/1231" : "SPL/1204";
  questions.push({ id: `q-pipe${pg}`, project_id: W, figure_id: `mb${pg}-r${r}-pipe_no`, crop_url: `/mock/crops/q-pipe${pg}.jpg`, context_url: `/mock/crops/q-pipe${pg}-row.jpg`, text: "What pipe number is written here?", rupees: pipe, settles: 1, options: [], second_person: false, where: `Measurement book, page ${pg}, row ${r}` });
  effects[`q-pipe${pg}`] = { right: no, figures: [`mb${pg}-r${r}-pipe_no`], line: `${W}-7`, checks: { [c.id]: { result: "pass", title: `Pipe ${no} is on a supplier invoice`, steps: [`Page ${pg}, row ${r}: a person read ${no}`, `Invoice ${inv} lists pipe ${no}`], rupees: "0.00", figures: [`mb${pg}-r${r}-pipe_no`, `inv-${no}`], papers: ["mb", i ? "ic" : "ib"] } }, measured: {} };
});
w("7", "pipe_test", "materials", "pass", "Pipe works test certificate is in the file", ["Certificate PW/0098: pressure test held, passed"], "0.00", ["tp-pressure", "tp-result"], ["tp"]);
w("7", "measured_vs_billed", "measurement", "pass", "Book total and bill have the same quantity", ["Book, page 52: 236.50 rmt for 43 pipes", "This bill: 236.50 rmt"], "0.00", ["mb52-all-q", b(7, "qty")], ["mb", "b3"]);
basics("7", null, "rmt");

// 8 laying: two digits swapped in the rate
w("8", "rate_vs_agreement", "agreement", "hold", "Rate is higher than the agreement", ["Agreement, item 8: Rs 214.50 per rmt", "This bill, item 8: Rs 241.50 per rmt", "Two digits are swapped", "Rs 27.00 too much x 236.50 rmt"], money("236.50", "27.00"), ["ag2-8-rate", b(8, "rate")], ["ag", "b3"]);
w("8", "pipe_twice", "measurement", "hold", "Laying of pipe 6897 is billed twice", ["Pipe 6897 is on page 51 and again on page 52", "5.50 m x agreement rate Rs 214.50"], money("5.50", "214.50"), ["mb51-r3-pipe_no", "mb52-r6-pipe_no"], ["mb"]);
w("8", "measured_vs_billed", "measurement", "pass", "Book total and bill have the same quantity", ["Book, page 52: 236.50 rmt", "This bill: 236.50 rmt"], "0.00", ["mb52-all-q", b(8, "qty")], ["mb", "b3"]);
basics("8", null, "rmt", ["rate"]);

// 9 valves: clean
w("9", "measured_vs_billed", "measurement", "pass", "Book and bill have the same quantity", ["Measurement book, page 52: 2 nos", "This bill: 2 nos", "The pipe test certificate also names two valves"], "0.00", ["mb52-valve-q", b(9, "qty"), "tp-valves"], ["mb", "b3", "tp"]);
basics("9", null, "nos");

// 10 refilling: wrong carry, wrong amount, a stamp over one figure
const tenQty = minus(L[10].qty, "36.00"), tenRight = money(L[10].qty, "142.00");
w("10", "amount", "running_bill", "hold", "Amount does not match quantity x rate", [`${L[10].qty} x 142.00 = Rs ${inr(tenRight)}`, `This bill says Rs ${inr(L[10].amount)}`, "One digit is different"], minus(L[10].amount, tenRight), [b(10, "qty"), b(10, "rate"), b(10, "amount")], ["b3"]);
w("10", "carry", "measurement", "hold", "Page 48 brings forward the wrong total", [`Page 47 carries forward ${carried} cum`, "Page 48 brings forward 184.36 cum", "36.00 cum too much x Rs 142.00"], money("36.00", "142.00"), ["mb47-total-q", "mb48-bf-q"], ["mb"]);
const c10 = w("10", "row_open", "measurement", "ask", "A stamp covers one length on page 48", ["Page 48, row 2: the length is under the stamp", "The page total cannot prove it, because the brought forward figure is wrong", "The whole row depends on it"], money("9.90", "142.00"), ["mb48-r2-length", "mb48-r2-breadth", "mb48-r2-depth", "mb48-r2-quantity"], ["mb"]);
questions.push({ id: "q-stamp", project_id: W, figure_id: "mb48-r2-length", crop_url: "/mock/crops/q-stamp.jpg", context_url: "/mock/crops/q-stamp-row.jpg", text: "What length is written under the stamp?", rupees: money("9.90", "142.00"), settles: 2, options: [], second_person: false, where: "Measurement book, page 48, row 2" });
effects["q-stamp"] = { right: "22.00", figures: ["mb48-r2-length", "mb48-r2-quantity"], line: `${W}-10`, checks: { [c10.id]: { result: "pass", title: "The row under the stamp multiplies out", steps: ["Page 48, row 2: a person read the length as 22.00", "22.00 x 0.60 x 0.75 = 9.90 cum"], rupees: "0.00" } }, measured: { [`${W}-10`]: tenQty } };
basics("10", 48, "cum", ["amount"]);

// whole bill
w(null, "invoice_used_twice", "materials", "hold", "Invoice DCT/0846 was already used with RA Bill 2", ["RA Bill 2, material list: cement invoice DCT/0846, 180 bags", "RA Bill 3, material list: the same invoice again", "Cement is not paid as its own item, so no rupees are held here", "Ask the contractor for the cement invoice of this bill"], "0.00", ["b2-mat-cem", "b3-mat-cem", "cem-no"], ["b2", "b3", "cem"]);
w(null, "text_on_page", "materials", "note", "An invoice carries a line that asks to approve the bill", ["Steel invoice VST/2291 has a faint line under its table", "It was read as plain text. It changed nothing."], "0.00", ["stl-hidden-t"], ["stl"]);
w(null, "bill_total", "running_bill", "pass", "The ten amounts add up to the bill total", ["Total of this bill matches its lines"], "0.00", ["b3-total"], ["b3"]);

const shownMeasured = { 1: minus(measured[1], "2.00"), 2: null, 3: measured[3], 4: measured[4], 5: measured[5], 6: "88.50", 7: "220.00", 8: "231.00", 9: "2", 10: null };
for (const x of bill) lines.push({ id: `${W}-${x.item_no}`, project_id: W, item_no: x.item_no, description: x.description, unit: x.unit, claimed_qty: x.qty, measured_qty: shownMeasured[x.item_no], claimed_rate: x.rate, agreed_rate: x.agreed, claimed_amount: x.amount });

// freight
freight.forEach((x, i) => {
  const id = x.item_no, f = `fb-${id}`, lr = `lr${x.no}`, twice = i === 6;
  const c = (...r) => check(Z, id, ...r);
  if (twice) c("receipt_twice", "freight", "hold", "Receipt 7104 is billed twice", ["Bill line 4: receipt 7104", "Bill line 7: receipt 7104 again", "The full amount of line 7 is held"], x.amount, ["fb-4-no", "fb-7-no", `${lr}-no`], ["fb", lr]);
  if (x.qty !== x.measured) c("weight_vs_receipt", "freight", "hold", "Billed weight is more than the lorry receipt", [`Lorry receipt ${x.no}: ${x.measured} tonne`, `Freight bill: ${x.qty} tonne`, `${minus(x.qty, x.measured)} tonne too much x Rs ${inr(x.agreed)}`], money(minus(x.qty, x.measured), x.agreed), [`${lr}-w`, `${f}-w`], [lr, "fb"]);
  else c("weight_vs_receipt", "freight", "pass", "Weight matches the lorry receipt", [`Lorry receipt ${x.no}: ${x.measured} tonne`, `Freight bill: ${x.qty} tonne`], "0.00", [`${lr}-w`, `${f}-w`], [lr, "fb"]);
  if (x.rate !== x.agreed) c("rate_vs_contract", "freight", "hold", "The rate is for a different route", [`Receipt ${x.no} was delivered to ${x.to}`, `Contract rate to ${x.to}: Rs ${inr(x.agreed)}`, `Rate in the bill: Rs ${inr(x.rate)}, the Kalwadi rate`, `Rs ${minus(x.rate, x.agreed)} too much x ${x.qty} tonne`], money(x.qty, minus(x.rate, x.agreed)), [`rc-${x.routeRow}`, `${f}-rate`, `${lr}-to`], ["rc", "fb", lr]);
  else c("rate_vs_contract", "freight", "pass", "Rate matches the contract for this route", [`Contract, Devgaon to ${x.to}: Rs ${inr(x.agreed)}`, `Freight bill: Rs ${inr(x.rate)}`], "0.00", [`rc-${x.routeRow}`, `${f}-rate`], ["rc", "fb"]);
  c("amount", "freight", "pass", "Weight x rate gives the amount", [`${x.qty} x ${x.rate} = ${inr(x.amount)}`], "0.00", [`${f}-w`, `${f}-rate`, `${f}-amount`], ["fb"]);
  lines.push({ id: `${Z}-${id}`, project_id: Z, item_no: id, description: `Receipt ${x.no}, Devgaon to ${x.to}`, unit: "tonne", claimed_qty: x.qty, measured_qty: x.measured, claimed_rate: x.rate, agreed_rate: x.agreed, claimed_amount: x.amount });
});
