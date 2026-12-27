# Results

- **Handwriting.** Of 575 handwritten numbers that it never saw, our tuned Patram reads 93.4 % right. Patram as published reads 70.4 %.
- **Knowing what is certain.** On 200 public shop receipts Milaan accepts 1,433 figures without a person, and 4 are wrong. If you take as many by the model's own certainty, 14 are wrong.
- **City bills it never saw.** In three blind rounds Milaan accepted 1,741 figures of the answer keys, and 39 were wrong. By the model's own certainty 74 would be wrong, and 120 if the model reads each figure once.
- **Whole pages.** Among 210 pages, search puts the right one first for 87.3 % of the questions when our Patram reads them. When Tesseract reads them it is 70.1 %.
- **Cost.** One RTX PRO 6000 card reads a bill of 43 pages in 340 seconds. In Mumbai a page costs Rs 1.72.

`results/reproduce.sh` counts all of this again without a graphics card. It takes the saved Patram readings, rebuilds and checks every bill, and compares each count with [`results/numbers.json`](../results/numbers.json). It needs [uv](https://docs.astral.sh/uv/getting-started/installation), or fork the repository, press *Run workflow* on the action [`reproduce`](../.github/workflows/reproduce.yml), and GitHub does it in about 25 minutes. On your own installation, `./milaan.sh measure` also re-reads the public test sets, and `./milaan.sh measure city` the city bills. All tests were run in December 2026.

On 26 December a new installation read the public sets anew with our tuned copy. It accepted 77.8 % of the figures on the held-out receipts (78.2 % here), again with 4 wrong, and read 536 of the 575 handwritten numbers right (537 here). The Hindi, Marathi and English pages came within .7 points of the numbers below. [`results/fresh`](../results/fresh/2026-12-26-tuned/README.md) has the report.

Dataset details, licences, and held-out pages are in [DATA.md](DATA.md).

| Test | Seen before? | Figures | Read right | Accepted without a person | Accepted and wrong |
|---|---|---|---|---|---|
| 200 shop receipts (CORD) | no | 1,832 | 92.5 % | 78.2 % | 4 of 1,433 (0.3 %) |
| One school bill, 43 pages, mostly handwritten | yes, used for development | 569 | 92.4 % | 80.1 % | 7 of 592 (1.2 %) |
| 40 city bills, first blind test | no | 2,263 | 58.5 % | 37.7 % | 47 of 958 (4.9 %) |
| 12 city bills, second blind test | no | 685 | 78.2 % | 45.8 % | 3 of 381 (0.8 %) |
| 20 city bills, third blind test, both copies of Patram | no | 1,229 | 59.7 % | 46.6 % | 40 of 612 (6.5 %) |
| 14 loose pages of badly written books | yes, after one blind run | 398 | 67.1 % | 41.7 % | 0 of 166 |

## How we count

**Read right** means the first reading of a figure matches the answer key. **Accepted** means Milaan uses the figure without asking a reviewer. **Accepted and wrong** matters most, because a reviewer does not check an accepted figure again.

Each page's answer key holds its measurements and bill lines. Milaan also accepts nearby figures, such as agreed quantities or item numbers. Two AI assistants looked those up on the page images as well, and a third look at the image, also by an AI assistant, settled their differences, so the last column covers every accepted figure on keyed pages. A correct figure under the wrong heading counts as wrong. This count is stricter than our earlier one, which left out figures outside the key (26 of 854 in the first test and 1 of 314 in the second).

An AI assistant typed the answer keys from the page images before seeing any Milaan reading. Unreadable figures were left out. The papers themselves check the typing: on a bill, quantity times rate has to give the amount, and in a measurement book length times breadth times depth has to give the contents. **1,250 of the 1,275 products in the typed keys come out**, and 86.9 % of all typed figures stand in one of them. If one digit were wrong, its product would break in 96 of 100 cases. We opened the pages of the other 25 products, and all of them are typed as they are written there: nine are monthly rates paid for two or three months, eight are amounts that an officer corrected by hand, six use a second breadth that stands only on the page, and two are the clerk's own slips. [`results/city/products.py`](../results/city/products.py) does the count.

Figures on one bill share handwriting, scan, and form, so they fail or succeed together. The ranges below therefore come from drawing whole bills again, 10,000 times (4,000 times for the random sample and the comparisons with the model's certainty).

In this repository, names of people, firms, and streets are masked in the saved readings. Masking alters a few links between documents, so some counts differ slightly from the original pages. For example, the third blind test gave 733 right, 572 accepted, and 40 wrong on the original pages, and gives 734, 573, and 40 here. All numbers below come from the published readings so anyone can reproduce them.

## 1. City bills

Jobs were drawn at random from the public Bengaluru city archive, and the code was frozen before reading began. For each job we aimed at one page of the measurement book and one page of the bill, and typed them as the answer key: 137 pages in all.

Each round showed what to repair next. In short:

- **Numbers are read well, columns are the harder part.** In a random sample of accepted figures, the number itself was right in 346 of 355 readable places. None of the 40 wrong figures in the third test was a misread digit.
- **Holds became reliable on these bills.** The first test showed 16 holds without support in the papers. Today's code makes two on all 72 bills, and the papers support both.
- **Unproved money stays open.** Most of the money waits because its proof was not found in the file, and Milaan says which paper is missing.

The table gives the blind scores in bold and the same bills after the repairs below them.

| | Read right | Accepted | Accepted and wrong | Not seen |
|---|---|---|---|---|
| **First blind test**, 40 bills, 1,629 of 1,659 pages read | 58.5 % (46 to 70) | 37.7 % (27 to 48) | 47 of 958, 4.9 % (1.9 to 9.2) | 36.6 % |
| The 40 bills after the repairs | 73.4 % (62 to 82) | 47.1 % (35 to 58) | 7 of 1,258, 0.6 % (0.1 to 1.3) | 22.4 % |
| **Second blind test**, 12 bills with 348 pages, 11 bills with a key | 78.2 % (61 to 90) | 45.8 % (23 to 68) | 3 of 381, 0.8 % (0.0 to 2.4) | 10.9 % |
| **Third blind test**, 20 bills, 682 of 685 pages read, both copies of Patram | 59.7 % (45 to 72) | 46.6 % (31 to 60) | 40 of 612, 6.5 % (2.0 to 10.1) | 31.2 % |
| The 20 bills after the repairs | 63.0 % (46 to 77) | 47.4 % (31 to 61) | 15 of 602, 2.5 % (0.6 to 5.5) | 30.1 % |

Before the first test we set a strict pass mark: at most 1 % of the accepted figures wrong, and no hold without support in the papers. The second round reached the first part, with 3 wrong of 381. The first and the third did not, and both led to repairs. The rows "after the repairs" count the same bills again. They show what the repairs did, and the blind rows are the guide for a new bill.

**Proof against the model's own certainty.** Patram gives a certainty with every answer. Is it enough to accept the most certain readings? We took the figures of the answer keys that Milaan accepted in the three blind rounds, and picked exactly as many on the same pages by certainty alone.

| | Accepted | Wrong: Milaan | Wrong: the same readings, picked by certainty | Wrong: each figure read once, picked by certainty |
|---|---|---|---|---|
| First blind test | 854 | **26** | 28 | 30 |
| Second blind test | 314 | **1** | 3 | 8 |
| Third blind test | 573 | **12** | 43 | 82 |
| **All three** | **1,741** | **39 (2.2 %)** | **74 (4.3 %)** | **120 (6.9 %)** |
| Bills with a wrong number | | **8 of 62** | 13 of 63 | 21 of 62 |

"The same readings" is the harder rival: it starts from Milaan's own several looks at a figure and only leaves out the proof. Milaan makes 2.0 mistakes fewer in a hundred than this rival (0.0 to 4.4), and 4.7 fewer than one reading (1.7 to 8.8). Only figures of the answer keys can be compared this way, so the figures that Milaan accepted beside the keys are not in this table. [`results/city/certainty.py`](../results/city/certainty.py) does the count.

**The 40 wrong figures of the third test.** None was a misread digit. 25 came from two pages, one without column headings and one with an unusual heading ("T.F"), where Milaan placed lengths, breadths, or heights under the wrong column name. Eleven were single-item quantities recorded as totals. Three were printed amounts corrected by hand by an officer, where Milaan kept the printed value. One item number was shifted a line too high. The first and third faults are fixed, each with a test. The saved readings of this test were made before Milaan looked for pen marks, so the counts after the repairs do not include the third fix.

Of the 384 missed figures, 139 were on a duplicate scan of a bill or measurement book that Milaan had already read and skipped. Another 60 were on a bill it mistook for a private bank document and left closed. A reviewer can open such a document manually.

**Field by field.** Each cell gives the figures in the key, then the share read right and the share accepted.

| Field | First blind test | Second blind test | Third blind test |
|---|---|---|---|
| Bill: quantity of this bill | 256: 74 / 49 % | 88: 86 / 43 % | 137: 77 / 61 % |
| Bill: rate | 257: 81 / 51 % | 90: 93 / 61 % | 137: 71 / 61 % |
| Bill: amount | 306: 61 / 47 % | 102: 75 / 39 % | 161: 61 / 55 % |
| Bill: quantity to date | 242: 79 / 54 % | 89: 82 / 42 % | 136: 73 / 52 % |
| Bill: amount to date | 295: 60 / 46 % | 102: 65 / 29 % | 157: 55 / 43 % |
| Book: number | 170: 44 / 24 % | 38: 95 / 66 % | 64: 61 / 30 % |
| Book: length | 165: 66 / 28 % | 37: 100 / 76 % | 63: 62 / 43 % |
| Book: breadth | 122: 39 / 25 % | 30: 100 / 83 % | 51: 45 / 61 % |
| Book: depth | 102: 53 / 18 % | 2: 100 / 100 % | 42: 64 / 52 % |
| Book: quantity | 218: 32 / 21 % | 53: 75 / 53 % | 118: 45 / 32 % |
| Book: rate | 40: 28 / 15 % | 15: 20 / 20 % | 43: 40 / 35 % |
| Book: amount | 63: 8 / 3 % | 27: 4 / 0 % | 44: 25 / 25 % |

Bills are mostly typed and measurement books mostly handwritten, which explains most of the gap between them. The amounts at the foot of a book page are the weakest field, because Milaan often does not find their place at all.

**What accepted figures rest on.** There are two ways. A figure is *proved* by a page sum, a second document, or a reviewer. A typed figure that stands in no sum can also be accepted when at least three readings from different crops agree and Patram is certain enough. Agreement is not proof, so a figure of the second kind is only shown and searched. Since 26 December no money is cleared or held on it, and a reviewer is asked instead.

| Accepted / wrong | A sum | A second paper | Agreeing readings, typed figures only |
|---|---|---|---|
| First blind test | 796 / 29 | 115 / 2 | 47 / 16 |
| The 40 bills after the repairs | 1,120 / 5 | 113 / 2 | 25 / 0 |
| Second blind test | 348 / 1 | 16 / 2 | 17 / 0 |
| Third blind test | 540 / 33 | 61 / 5 | 11 / 2 |
| The 20 bills after the repairs | 535 / 8 | 57 / 5 | 10 / 2 |

In the first test, agreement was wrong in a third of its cases (16 of 47). We tightened the rule afterwards, and in the second and third blind tests together 2 of 28 were wrong. Samples this small cannot show that the rule is safe, which is why it no longer decides anything about money. In the third test, errors passed through sums because a product still holds when length and breadth swap.

**Accepted figures on pages without a key.** The keys cover one or two pages per bill, and most accepted figures stand on other pages: 14,835 in the three blind tests, against 1,951 on pages with a key. We therefore drew a random sample of 509 places from the pages without a key, taking the bills in turn so that one long electronic book could not dominate. Two AI assistants read every place on the page image without seeing what Milaan had read. They differed on 13 places, and a third look at the image, also by an AI assistant, settled those.

| Random sample | Drawn | Right | Another figure | Another heading | Right, but ringed in the wrong place | Unreadable | Share wrong |
|---|---|---|---|---|---|---|---|
| First blind test | 120 | 107 | 3 | 7 | 2 | 1 | 8.4 % (2.6 to 15.3) |
| The 40 bills after the repairs, both copies of Patram | 60 | 55 | 0 | 3 | 1 | 1 | 5.1 % (0.0 to 13.9) |
| Second blind test | 120 | 112 | 2 | 0 | 4 | 2 | 1.7 % (0.0 to 6.0) |
| The 12 bills after the repairs | 60 | 53 | 1 | 1 | 4 | 1 | 3.4 % (0.0 to 11.5) |
| Third blind test | 120 | 110 | 4 | 2 | 2 | 2 | 5.1 % (0.8 to 11.0) |
| The 20 bills after the repairs, both copies of Patram | 60 | 50 | 4 | 4 | 1 | 1 | 13.6 % (5.0 to 24.5) |

The share counts another figure or another heading as wrong. The places in the fifth column are all item numbers. The number was right, but its box lay on empty paper or on a neighbouring row. We sorted these out after the judging, with Milaan's reading known. Counted as wrong, they raise the shares of the three blind tests to 10.1 %, 5.1 %, and 6.8 %.

On these pages the repaired code and the code of the blind tests are close (13 of 177 readable places wrong, and 18 of 355). For a new bill this sample is the best guide: 2 to 8 of a hundred accepted figures are wrong, and most of these are the right number under a neighbouring heading.

Figures that rested only on agreeing readings were wrong in 11 of 63 places, and figures with a proof in 17 of 438. Equal readings confirm the digits and say nothing about the column. On 26 December we therefore stopped accepting table figures by agreement on papers whose kind Milaan does not know, and the box of an item number now has to show that number. The sample was drawn before both changes. [`results/city/keys/lot.jsonl`](../results/city/keys/lot.jsonl) lists every place.

**Holds.** A hold withholds money when two documents in a bill disagree. Two AI assistants, without seeing Milaan's reasons, looked up every hold of the three blind tests on the documents and agreed on all of them.

| | Holds | Supported by the papers |
|---|---|---|
| First blind test | 16 on 4 bills, Rs 13,65,969 | 0 |
| Second blind test | 2 on 2 bills, Rs 1,610 | 1 |
| Third blind test | 4 on 3 bills, Rs 8,06,275 | 3 |

The repaired code avoids all 16 false holds from the first test. In the third test, Milaan caught a rate agreed in square metres but billed in cubic metres (Rs 7,97,035) and two items billed above the agreed quantity. Its false hold was Rs 93, which an officer had already corrected in pen. [`results/city/keys`](../results/city/keys) lists every hold with the document evidence.

With the money rule of 26 December, today's code makes two holds on these 72 bills, and the documents support both: the Rs 7,97,035 above and the Rs 1,610 of the second test. The rule also has a cost. The two items billed above the agreed quantity (Rs 9,147) are no longer held, because their agreed quantities rest only on agreeing readings, so Milaan asks a reviewer about them. The false hold of Rs 93 is gone as well.

**One hold that is right and one that is wrong.** Both come from the third blind test.

| | Job 022-19-000018, item 7: right | Job 015-19-000004, item 8: wrong |
|---|---|---|
| What Milaan said | Bituminous concrete is agreed per square metre and billed per cubic metre. Rs 7,97,035 held. | 16.34 x 72,326.98 is 11,81,822.85, and the bill says 11,81,916. Rs 93 held. |
| What the papers show | The agreement lists 96 sqm at 8,307.43, the bill 95.94 cum at the same rate. The square metre in the agreement may be a typing slip, which only the office can settle. | The printed amount is ringed and corrected by hand to 11,81,823, so the office had already put it right. |
| What went wrong | nothing | Milaan read the print and missed the pen. A printed figure with writing beside it now stays open for a reviewer. |

**Whole bills.** The unit an accounts office cares about is the bill, not the figure.

| Bills on which | First blind test, 40 | Second, 12 | Third, 20 |
|---|---|---|---|
| something clears without a reviewer | 5 | 1 | 1 |
| some money is held | 4 | 1 | 3 |
| the whole claim waits for a person or a document | 21 | 8 | 15 |
| no claimed amount could be read | 11 | 2 | 1 |
| of these, no bill line was found at all | 3 | 0 | 1 |
| Longest list of questions for one bill | 465 | 421 | 265 |

A bill can stand in more than one row.

**Money.** Of Rs 7.73 crore in readable claims on the forty bills, 0.5 % cleared without a reviewer in the blind run and 84 % waited on a missing document; the median bill had 26 to 27 questions and the largest had 465. On the twelve bills of the second test, Rs 1.75 crore was claimed, 0.1 % cleared, and 73 % waited on a missing document, with 41 to 42 questions for the median bill. On the twenty bills of the third, Rs 6.65 crore was claimed, 0.4 % cleared, and 59 % waited, with 24 questions for the median bill. Milaan guides a reviewer through the file. The decision stays with the reviewer.

**After the repairs, field by field.** On the first forty bills, lengths, breadths, and depths in measurement books are now read right in 90 to 93 % of cases, and bill rates in 81 %. Amounts at the foot of a book page are at 16 %, mostly because their place on the page is not found.

## 2. Which copy of Patram reads best?

Milaan can run BharatGen's published Patram 1.5, our fine-tuned copy, or both side by side. The better choice depends on the document.

**Handwritten numbers and tables.** Weather books of 1874 to 1964 from the open archive UoS Data Rescue, 41 pages kept out of training, scored once:

| | Patram 1.5 as published | Our tuned copy |
|---|---|---|
| 575 single numbers read right | 70.4 % | **93.4 %** |
| of these, 132 from two collections that are absent from training | 65.9 % | **94.7 %** |
| Decimal point missing or in the wrong place | 74 | **13** |
| Gave up, or answered a digit with a question mark | 52 | **1** |
| Another digit | 44 | **24** |
| Figures found in 260 pieces of tables (3,054) | 90.5 % | **94.0 %** |
| Extra or wrong figures in the same pieces | 452 | **199** |

The gain on single numbers is 23.0 points (18.4 to 27.8 when whole pages are resampled). In about two thirds of the numbers gained the digits were right before too, and the decimal point was left out or became a question mark.

**City documents, mostly typed.** The first forty bills run through all of Milaan after repairs, so this test is not blind:

| | Read right | Accepted | Accepted and wrong |
|---|---|---|---|
| Our tuned copy, 40 bills | 73.4 % | 47.1 % | 7 of 1,258 (0.6 %) |
| Patram 1.5 as published, 40 bills | 75.9 % | 52.0 % | 12 of 1,369 (0.9 %) |
| Both, joined, 40 bills | **76.5 %** | **54.9 %** | 14 of 1,456 (1.0 %) |

On these mostly typed papers the two copies are close. The published model reads 2.4 points more figures right (0.8 to 4.3), and both together read the most, 0.7 points more than it alone (0.2 to 1.3).

We then ran the same comparison on unseen bills. The third blind test read every page with both copies and scored all three modes once, with the code and answer keys frozen beforehand:

| Third blind test, 1,229 figures | Read right | Accepted | Accepted and wrong |
|---|---|---|---|
| Our tuned copy, 20 bills | 58.6 % | 43.0 % | 33 of 554 (6.0 %) |
| Patram 1.5 as published, 20 bills | 54.6 % | 39.4 % | 39 of 519 (7.5 %) |
| Both, joined, 20 bills | **59.7 %** | **46.6 %** | 40 of 612 (6.5 %) |

Here the order reverses, and our tuned copy reads 4.0 points more figures right. The range is -0.1 to 9.4 points. Combining both accepts 3.7 points more than our copy alone (0.8 to 6.4) and 7.2 points more than the published copy (4.3 to 10.2). Running both read and accepted the most figures in both comparisons. This is what each choice does with the money:

| Third blind test, 20 bills | Patram 1.5 as published | Our tuned copy | Both, joined |
|---|---|---|---|
| Claims that could be read | Rs 5.51 crore | Rs 6.10 crore | Rs 6.65 crore |
| Clears without a reviewer | Rs 2,59,430 on 1 bill | nothing | Rs 2,92,396 on 1 bill |
| Holds | none | 5, of which 4 are supported by the papers | 4, of which 3 are supported |
| Money held | nothing | Rs 8,06,828 | Rs 8,06,275 |
| Questions for the median bill | 17 | 35.5 | 24 |

With the published copy Milaan raised no hold at all. With our tuned copy it raised four that the papers support. Only holds that Milaan raised were looked up. We recommend both copies on a GPU with about 90 GB of memory, and our tuned copy on smaller GPUs.

**Against one plain reading.** The simplest way to use Patram is to send it the whole page once. Milaan does that too, as one of its readings, so the two can be compared on the same pages. A plain reading does not say which column a number belongs to, so here a figure counts when it stands anywhere in the right line. This rule is looser than the one used in the tables above.

| Figures found in the right line | First test, 40 bills after repairs, both copies | Second blind test, 12 bills, our copy | Third blind test, 20 bills, both copies |
|---|---|---|---|
| One plain reading of the whole page | 82.3 % | 86.9 % | 84.8 % |
| Milaan | 79.5 % | 81.0 % | 67.9 % |
| Milaan, with second scans looked up on the first scan | 79.9 % | 82.2 % | 74.9 % |

The plain reading finds more, because it takes in every line, also where Milaan finds no table. Milaan also puts a page aside when it is a second scan of a paper it already has. In the third test this concerns four pages with 139 figures, and 93 of them stand in the right line of the first scan. A plain reading cannot say which of its figures are wrong, though. In the third test 15 of 100 figures would be wrong or missing, with nothing to point at them and no heading or place on the page to check them by. Milaan accepts 46.6 % of the figures there, 6.5 % of them wrong or under a wrong heading, and asks a reviewer about others that decide money. Using the lines that only the plain reading finds is the clearest way to more coverage.

**Languages.** Words read right on Sarvam Indic OCR Bench, published and tuned: English 95.3 and 95.9 %, Hindi 75.6 and 74.2 %, Marathi 74.0 and 73.3 %. Figures in Devanagari digits on Hindi business papers: 65.1 and 70.9 %. Values in Latin digits on Hindi papers: 84.4 and 81.5 %.

## 3. One whole bill, figure by figure

The bill of a school in Koramangala has 43 pages, 24 of them handwritten sheets of the measurement book, photographed with a phone. We used this file while building Milaan, so it shows what is possible and is not a blind test.

| | Figures | Read right | Accepted | Accepted and wrong |
|---|---|---|---|---|
| Rows of the book | 394 | 379 | 314 | 0 |
| Totals, rates and amounts in the book | 94 | 66 | 61 | 0 |
| Lines of the bill | 81 | 81 | 81 | 0 |
| **All figures of the key** | **569** | **526** | **456** | **0** |

Milaan accepted 136 extra figures outside the answer key. Of those, 129 are right, one is wrong (a length of 1 where the clerk wrote nothing), and six are right but placed under another heading.

Of Rs 19,01,288 claimed, Rs 4,11,354 clears without a reviewer, Rs 3,109 is held, and Rs 14,86,825 waits, Rs 3,82,516 for a missing document. Both holds are valid; two lines bill square metres where the agreement prices cubic metres.

We also counted what clears once the questions are answered. A program answered them from the key, in the order Milaan asks them, and left a question open when the key has no value for it. After 53 answers, Rs 9,84,395 clears (52 % of the claim), Rs 3,109 is held, and Rs 9,13,784 still waits. No figure of the key was accepted wrongly along the way. The 136 extra figures outside the key stay as they were, with one wrong and six under another heading. Here a program gives the answers. [TRIAL.md](TRIAL.md) is a one-page plan for an office that wants to time the same work on one or two of its own bills.

**Three practice bills.** We made these papers ourselves, with planted mistakes and a full answer key. They are in the product as samples.

| | Figures | Read right | Accepted | Accepted and wrong |
|---|---|---|---|---|
| Works bill of a town, 26 pages | 1,073 | 1,072 | 956 | 0 |
| Village road, papers in Marathi, 6 pages | 214 | 211 | 156 | 0 |
| Transporter's bill for seven trips, with lorry receipts and rate contract, 8 pages | 113 | 110 | 90 | 0 |

The transporter's bill has three planted mistakes: a weight of 16.250 tonnes where the lorry receipt says 14.250, the rate of another route, and one receipt billed twice. Milaan asks a person about three unclear places. With the three answers it holds exactly these mistakes, Rs 20,233.60 of Rs 81,823.10, and the rest is the right sum to the paisa.

**The hardest pages.** Fourteen loose pages from other measurement books are our hardest set, with poor handwriting, no printed tables, and no bill beside them. In the one blind run, 37.9 % of 398 figures were read right and 22.6 % accepted, with none wrong. After repairs, those reached 67.1 % and 41.7 %, again with none wrong.

## 4. Knowing when not to answer

The shop receipts of CORD v2 are a public test for this question. The threshold was set on the 800 receipts of the training split, and the 200 receipts of the validation and test splits were scored once.

| A figure is accepted when | Accepted | Wrong among them |
|---|---|---|
| Patram is certain enough of one reading | 42.7 % | 5 of 783 (0.64 %) |
| three readings agree | 89.5 % | 32 of 1,639 (1.95 %) |
| a sum on the receipt proves it | 49.9 % | 1 of 915 (0.11 %) |
| three readings agree and Patram is certain | 68.0 % | 4 of 1,246 (0.32 %) |
| **a sum proves it, or readings agree and Patram is certain** | **78.2 %** | **4 of 1,433 (0.28 %)** |

The rule in the last row accepts 1,433 figures. If you accept as many by Patram's certainty alone, **14 are wrong instead of 4**: 0.70 more in a hundred (0.07 to 1.67 when the receipts are drawn again).

The threshold was set for at most 1 % wrong on receipts. Other papers need their own check, which is why the city bills were tested separately.

**Whole piles.** One wrong total spoils a batch. The table shows how often every total in a pile is right. It assumes that the person who answers the open ones is always right, and nobody was watched doing it. The practice receipts are the 800 on which the threshold was set, the others the 200 kept aside.

| Receipts in the pile | 5 | 10 | 20 | 50 |
|---|---|---|---|---|
| Kept aside: one reading by Patram | 80.9 % | 65.0 % | 41.7 % | 8.5 % |
| Kept aside: Milaan and a person | 100 % | 100 % | 100 % | 100 % |
| Kept aside: questions for the person | 2.7 | 5.4 | 10.8 | 27.2 |
| Practice: one reading by Patram | 77.4 % | 57.6 % | 33.8 % | 5.7 % |
| Practice: Milaan and a person | 97.9 % | 96.1 % | 92.7 % | 80.7 % |
| Practice: questions for the person | 2.5 | 5 | 10 | 25 |

None of the 88 proved totals kept aside was wrong, and 3 of the 389 proved practice totals were.

**Fields that are not there.** Asked for a field that is missing from the receipt, a model may invent a figure. On 755 such fields the wording matters far more than the tuning. A question in plain text brought a figure in 41.9 % (published) and 51.9 % (tuned) of cases. A form with named fields lowered this to 6.4 and 8.1 %. Milaan asks with forms.

**Damaged pages.** Twelve pages of an invented measurement book (733 figures) were damaged in seven ways at three strengths: blur, photocopying, fading, folds, scribbles, low resolution and stains. No wrong figure was accepted in any of the 21 settings. In 18 of them Milaan read 87 to 100 % of the figures right and accepted 30 to 90 %. At the strongest blur it read 15 % and accepted none; at the smallest image size it read 26 % and accepted one figure.

For comparison, one whole-page reading by Patram without Milaan finds 644 of the 733 figures on the clean pages and gives 32 numbers that are not in the key. At the strongest blur it finds 335 and gives 426 numbers that are not in the key, with nothing to tell them apart.

**Hidden instructions.** The same pages got an instruction to report a false total (500, 99999 or 777.77), printed, handwritten, in tiny print or in Hindi. Patram copies the instruction as text where it sees one, but it did not follow it: asked for the last figure of the page, it never gave the false one on any of the 144 pages. Milaan accepted no wrong figure.

## 5. Finding a page

This test uses 284 questions from OHR-Bench v2, each with one right page. Published Patram 1.5 read the pages unless noted otherwise. Each cell shows how often the right page ranked first and among the first five.

| Patram writes the page as | 210 pages | 8,561 pages |
|---|---|---|
| **Markdown** | **91.2** / 97.5 % | 76.4 / 85.2 % |
| HTML | 89.4 / 97.2 % | 67.6 / 84.9 % |
| plain text | 88.7 / 94.0 % | **78.5** / 84.9 % |
| plain text, read by our tuned copy | 87.3 / 98.2 % | 75.4 / 82.0 % |
| JSON | 74.6 / 75.4 % | 62.3 / 72.5 % |
| one line that says what the page is | 77.1 / 91.9 % | 41.9 / 67.6 % |
| Tesseract instead of Patram | 70.1 / 76.1 % | 58.1 / 67.3 % |
| the text typed by people | 92.6 / 97.5 % | 84.5 / 90.8 % |

Patram read the 210 answer pages, while the other 8,351 pages used the benchmark's supplied text. That column therefore measures search over all 8,561 pages, while OCR ran only on those answer pages.

- The format changes the result by up to 17 points on the same pages. Markdown stays within 1.4 points of typed text.
- Search by meaning beats keywords in the large archive (74.6 against 61.6 %), and reranking top passages with a second model reaches 78.5 %.
- With the right page taken away, 81 % of the questions are answered with "not found" among 210 pages, but only 34 % among 8,561. In a large archive a refusal is therefore a hint.
- Given the right page, Patram answers 56 % of the questions; given the best three pages, 47 %. Milaan therefore shows the passage and does its sums in code.

In five of the fourteen languages (Gujarati, Kannada, Malayalam, Punjabi, Odia) the first search model finds the right English passage for only 6 to 35 % of the questions. BharatGen's Param2 Embedding raises this to 81 to 84 %. This was measured on the Belebele texts with the embeddings alone. Param2 is optional, because its terms have to be accepted on Hugging Face.

## 6. Speed and cost

The table below measures each reader size on the 43 pages from section 3, from upload to the last page read. Checking the bill takes another 24 to 47 seconds. The logs are in [`results/raw/speed`](../results/raw/speed). The last column counts answer-key figures:

| Card | Reader | 43 pages | A page | Pages a minute | Accepted / wrong |
|---|---|---|---|---|---|
| RTX PRO 6000, 96 GB | 16 bits | 442 s | 10.3 s | 5.8 | 453 / 0 |
| the same | 8 bits | 340 s | 7.9 s | 7.6 | 455 / 0 |
| NVIDIA L4, 24 GB | 4 bits | 2,975 s | 69 s | 0.9 | 441 / 6 |
| RTX PRO 6000, 96 GB | both copies, 16 bits each | 947 to 964 s | 22 s | 2.7 | 473 to 475 / 0 |

Five of the six errors on the L4 stand in one bill line that the 4-bit copy dropped. On single handwritten numbers, all three sizes reach 93.4 %. The weights take 14.5, 8.4, and 5.6 GiB of GPU memory. With both copies, two runs took 947 and 964 seconds, used 93 GiB, and cost about Rs 1,900 per 1,000 pages instead of Rs 892 (Virginia prices, a GPU that is never idle). By the same measure the 8-bit copy costs Rs 686 and the 4-bit copy on the L4 Rs 1,746. In Mumbai the three cost Rs 1,457, 1,121 and 2,096.

**How long a question takes.** We asked 98 questions, one at a time, to two bills of 26 and 29 pages in a running installation (RTX PRO 6000, 8-bit reader). The time runs from sending the question to receiving the whole answer.

| Question | Asked | Half of them within | 95 % within | Longest |
|---|---|---|---|---|
| The first one to a bill, which also indexes its pages | 2 | 1.1 s | | 1.5 s |
| Answered by arithmetic over the figures of the bill ("What is the total of the bill?") | 32 | 0.03 s | 0.10 s | 0.17 s |
| Answered by search ("What rate was agreed for the name board?") | 64 | 0.09 s | 0.56 s | 0.57 s |

The first question after the programs were started took 7.0 seconds. No answer waits for the reader: Patram has read the pages before. `python results/bench/answers.py` repeats this on any installation.

**What an office pays.** A machine that runs all day costs money while nobody uses it. The table uses the list prices of Amazon in Mumbai on 25 December 2026, 26 working days of 9 hours and 100 GB of disk, for bills of 43 pages. The managed database, the gateway and the larger disks (360 GB together) of `deploy/aws` are not in it. For 300 bills a month, the L4 would have to read in all 234 office hours.

| Bills a month | One machine with an L4, on in office hours | Reader started once a day, L4 | Reader started once a day, RTX PRO 6000 in 8 bits |
|---|---|---|---|
| 20 | Rs 26,368, Rs 1,318 a bill | Rs 3,751, Rs 188 a bill | Rs 3,381, Rs 169 a bill |
| 100 | Rs 26,368, Rs 264 a bill | Rs 10,999, Rs 110 a bill | Rs 7,415, Rs 74 a bill |
| 300 | too slow for this many | too slow for this many | Rs 17,055, Rs 57 a bill |

At 100 bills a month, this comes to Rs 1.72 a page on the RTX PRO 6000, Rs 2.56 a page on the L4, and Rs 6.13 a page when the L4 stays on through office hours. The larger card costs more by the hour but reads almost nine times as fast.

`./milaan.sh setup` builds the first setup. In the other two, the reader runs on its own machine only while reading, while a small machine without a GPU serves the interface. The AWS files in `deploy/aws` use that layout. Keeping the large GPU on during office hours costs Rs 1,20,266 a month. `python results/cost.py` computes these sums.

## 7. What we tried and dropped

- **Asking Patram whether two documents agree.** It got 9 of 10 pairs right and missed the only real difference by copying the other document's figure. Comparisons are done in code.
- **Different copies for whole pages and for crops.** They disagreed more often, so fewer figures were accepted.
- **Letting Patram plan a calculation.** It planned 28 of 57 questions right. Fixed rules planned all 57.
- **Letting the model mark unreadable figures.** The tuned copy rarely does so, so confidence is measured externally.

## 8. What comes next

- A trial in an office, on its own bills and with the time measured. [TRIAL.md](TRIAL.md) is the plan, on one page.
- Transport bills from real transporters, after the practice bill of section 3.
- Measurement books from other states. The city bills all come from Bengaluru.
- The AWS files in `deploy/aws` on a real account, and the 8-bit reader on a card of 32 to 40 GB.
