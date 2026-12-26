# What changed

Versions follow [semantic versioning](https://semver.org). Until 1.0, storage formats may change, and `./milaan.sh update` migrates your data.

## 0.9.0, December 2026

Initial public release.

**Reading.** Milaan runs Patram 1.5 in three sizes (fine-tuned on open handwriting and invented pages, as published, or both together). It straightens slanted photos, detects rows and cells, and takes up to three readings per figure from its crop, row, and full page.

**Proof.** Sums, supporting documents, and reviewers decide which reading is accepted. A page closes once it adds up or a reviewer checks every row. A product counts only when each figure appears in its own cell, and one crop never fills two unrelated columns.

**Rules.** Checks measurement book quantities, agreement prices, earlier bills, sums, units, dates, invoices, and test reports, plus experimental freight rules.

**Office.** Includes browser account setup, user roles, and API keys. Bills support search, filters, completion, trash, and notes. Reviewers can rotate, sort, exclude, or redact pages, and each decision records the exact line version shown.

**What goes out.** Exports an Excel file with live formulas, a contractor letter, and a site checklist in a zip.

**The machine.** `./milaan.sh` handles setup, start, status, check, backup, restore, verify, and update. A watched folder imports scans, and every model file is pinned and verified.

**Search.** Answers questions in fourteen languages with a page passage.

**Measured.** Evaluated on 72 random Bengaluru running bills across three blind tests (40, 12, and 20 bills), plus CORD, OHR-Bench, UoS Data Rescue, Sarvam Indic OCR Bench, damaged pages, and hidden instructions. All numbers are in [docs/RESULTS.md](docs/RESULTS.md), `results/reproduce.sh` recounts them from saved readings, and [the two-page paper](docs/milaan-paper.pdf) describes the method.
