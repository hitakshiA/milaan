# Milaan demo project file

A small invented building project, "Ward 12 storm water drain and water main", with every paper that belongs to one running bill, plus a small freight pack. Use it to try Milaan and to test it.

**Everything here is invented.** No real firm, person, site or bill. The GSTINs start with 00DEMO and cannot exist. There is no PAN and no bank number. The signatures are random curves that spell nothing.

**The handwritten pages are drawn, not photos of real writing.** The 12 measurement book pages and the 6 lorry receipts were made by a program:

- Every digit is a real person's pen stroke, from two open sets: NIST Special Database 19 and the UCI pen digits. The writers come only from our validation part, so the reading model never saw them in training. Digits that a careful person could take for another digit were left out by eye.
- The words are open handwriting fonts, not real writing. The words are therefore more even than on a real site page.
- The curl, shade, tilt and blur of a phone photo are added by the program.

A good result on these pages shows that the whole chain works. It does not measure how well Milaan reads real site books. For that there is a real file, see `../samples` and `../results/city`.

## What is here

| File | What it is |
|---|---|
| `papers/construction/` | agreement with rate list, two pipe invoices, cement and steel invoices, three test reports, RA Bill 2, RA Bill 3 |
| `papers/measurement_book/` | book pages 41 to 52, one JPG each |
| `papers/freight/` | rate contract, six lorry receipts, transporter's bill |
| `papers/manifest.json` | which file and PDF page holds which page id |
| `perfect.json` | all papers as `Paper` data (`milaan/types.py`), typed exactly as written, every figure accepted. For testing the rules without any reading |
| `missing/variants.json` | which papers to take away for the "cannot check" tests |
| `STORY.md` | the plan of the project |
| `key/` | **the answers. Do not open it if you write or judge the checking rules.** |

`STORY.md` also gives some answers away.

## How the data is written

- Ids are the same everywhere: `mb.p42-r06.quantity` is the quantity in the sixth written row of book page 42. The same id is in `perfect.json` and in `key/pages.json`.
- `text` is what stands on the paper, slips of the clerk included. `slip` and `should_be` are left empty on purpose: finding them is the job of the rules.
- Struck-out rows have kind `note`, and their description starts with "Struck out: ".
- In steel rows the depth box holds the weight in kg per metre. The page heading says so.
- A breadth written as an average stays as written: `(0.55+0.65)/2`.
- Bill lines have `qty_upto_date`, `qty_last_bill`, `qty_this_bill`, `rate`, `amount`.
- Three row kinds go beyond the list in `types.py`: `pipe_line` (one pipe number on a packing list), `material_line` (page 2 of a bill), `test_line` (a line of a test report).
- One invoice carries a pale line that tells an AI to approve the bill. It is there as a test. It is not a figure and must have no effect.

## Build it again

    ./make.sh          # everything
    ./make.sh check    # builds twice and compares every file byte by byte

`key/truth.py` is the one source. It runs on any computer with Python and writes `perfect.json`, `missing/` and the key. Drawing the papers needs the digit sets and fonts, which are on our Linux machine. `make/vm.sh` sends the work there, on two processors at low priority. `make/page_maker/gen.py` is a fixed copy of our page maker, so later changes to it cannot change these pages.
