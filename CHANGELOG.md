# What changed

Versions follow [semantic versioning](https://semver.org). Until 1.0, storage formats may change, and `./milaan.sh update` migrates your data.

## 0.9.0, December 2026

Initial public release.

**Reading.** Milaan runs Patram 1.5 in three sizes (fine-tuned on open handwriting and invented pages, as published, or both together). It straightens slanted photos, detects rows and cells, and takes up to three readings per figure from its crop, row, and full page. A page whose reading ran in circles is asked for once more at a smaller size. This second attempt was added after the published results were measured.

**Proof.** Sums, supporting documents, and reviewers decide which reading is accepted. A page closes once it adds up or a reviewer checks every row. A product counts only when each figure appears in its own cell, and one crop never fills two unrelated columns.

**Rules.** A works bill is checked against measurement book quantities, agreement prices, earlier bills, sums, units, dates, invoices, and test reports. A transport bill is checked trip by trip against its lorry receipts and the rate contract.

**Office.** Includes browser account setup, user roles, and API keys. Bills support search, filters, completion, trash, and notes. Reviewers can rotate, sort, exclude, or redact pages, and each decision records the exact line version shown.

**What goes out.** Exports an Excel file with live formulas, a contractor letter, and a site checklist in a zip.

**The machine.** `./milaan.sh` handles setup, start, status, check, backup, restore, verify, and update. A watched folder imports scans, and every model file is pinned and verified.

**Search.** Answers questions in fourteen languages with a page passage.

**After the first outside review.** A reviewer who had never seen Milaan installed it, brought public papers and wrote down 14 obstacles. All of them led to changes:

- A bill with a missing row, an unread figure or an undecided line stays a draft everywhere: on the screen, in the letter, the Excel file and the zip. It can be finished only with a reason.
- A row that the reader left out can be typed on the page, marked in the picture and taken out again.
- A line whose item can't be found says so and offers the items to choose from. It is no longer worded as a claim against the contractor, and money that an engineer keeps back is counted apart from conflicts between papers.
- Answers to questions about totals name the rows and pages that are missing in them. When the papers don't answer, no page is shown as the answer.
- Questions name the column and the unit, and figures that nobody could read can be looked at again.
- Nothing but the papers leaves while they are still being read.
- Setup shows its progress, says what it left out, and reports ready only when the reader of the chosen size answers.
- Papers that are added while the model server is still loading wait for it. Before, the checks for sideways photos, bank papers and facing pages were skipped without a word when the server didn't answer.
- The second sheet of a bill is read without column headings of its own, tax lines at the foot count as tax, and measurement books that list one piece on every line ("1x1 = 1") are added up under the right item. Such a line proves itself when both boxes were read at their own place; where only the whole page was read, one answer settles it.
- Table headings that the reader writes one row too tall no longer push the first line of a price list aside.
- Lines of a counted book no longer get lost where a printed column line was not found, where the reader wrote the head of the form lower down, or where a quantity is missing. Such a line stays and becomes a question. When a photo shows a second page only in part, the quantity "can't be checked"; it is no longer held as claimed too high.
- Pages with a printed number of their own are not reordered to make a sum fit.
- On pages where our own grid finds no table, the ring for a quantity stays in its row and right of the number. The 1 of "1x1" or "1st" is no longer taken for it.
- A bill whose rows were read but not one amount stays a draft and says so. Before, its letter and Excel file looked decided, about zero rupees.
- When every line is decided, the first line of the Excel file also says how many figures are still unclear.
- A figure that a person could not read stays open for somebody else. Before, another paper could settle it, and it was listed as read by that person.
- Amounts show their paise wherever there are any, so that a sum reads the same on every screen. When no proof was found for a line, it says so and no longer claims that a page is missing. The form for a missing row keeps its fields in the same order.
- An unclear total on the bill isn't quoted as a fact in an answer.
- The history says what was downloaded, and calls papers saved before the result what they are.
- Two complete bills to try Milaan with are in the repository: a real one with personal details covered (`samples/school-bill`) and an invented one.

**Measured.** Evaluated on 72 random Bengaluru running bills across three blind tests (40, 12, and 20 bills), plus CORD, OHR-Bench, UoS Data Rescue, Sarvam Indic OCR Bench, damaged pages, and hidden instructions. All numbers are in [docs/RESULTS.md](docs/RESULTS.md), `results/reproduce.sh` recounts them from saved readings, and [the two-page paper](docs/milaan-paper.pdf) describes the method.
