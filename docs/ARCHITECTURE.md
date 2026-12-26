# How Milaan works

A bill asks for money, and other papers have to back it. Behind a works bill stand a handwritten measurement book, the agreement with its rates, invoices, and lab reports. Behind a transport bill stand the lorry receipts and the rate contract. Milaan reads all of them, marks each bill line **supported**, **hold**, or **ask**, and shows the source crop behind the result. Milaan never pays anyone; a reviewer makes every payment decision.

Three rules apply across the code:

1. **A figure is accepted only with independent confirmation** from a page sum, a second document, or a reviewer. Model confidence alone never counts. Typed figures have one additional route, which is marked separately and described under [Proving a figure](#proving-a-figure).
2. **Written figures are never corrected.** If a clerk multiplied wrongly, Milaan records a finding and keeps the written figure as is.
3. **"Not there", "left blank", and "can't be read" are three distinct answers.**

## The whole way of a file

```mermaid
flowchart LR
  U[Scans, photos, PDFs] --> P[Prepare<br/>turn, flatten, trim]
  P --> L[Layout<br/>lines, boxes, marks]
  L --> R[Read<br/>Patram, cropped readings]
  R --> A[Assemble<br/>pages to papers and rows]
  A --> S[Prove<br/>sums and second papers]
  S --> C[Check<br/>rules of the trade]
  C --> D{Every line<br/>of the bill}
  D -->|all figures proved,<br/>rules pass| Pay[Supported]
  D -->|papers disagree| Hold
  D -->|a figure is open| Ask[Ask a reviewer<br/>most useful question first]
  Ask -->|answer| S
  S --> I[Search index]
  I --> Q[Ask the file]
  Pay & Hold & Ask --> E[Excel with live sums,<br/>letter to the sender,<br/>sealed record]
```

Every stage is a plain function (`milaan/engine.py`) where the same input gives the same output. The server stores inputs and outputs so a stage can re-run after a change without repeating readings.

## Reading a page

Patram 1.5 reads printed whole pages well, but on photos of handwritten tables it can skip rows and returns no coordinates for individual figures. The whole-page reading therefore supplies words, headings, and order as a first pass, after which each figure is located on the page and read again in its own crop.

```mermaid
flowchart TB
  subgraph pre[Before reading]
    A1[PDF or photo] --> A2{Real text or<br/>a scan?}
    A2 -->|scan: OCR text in the PDF is not trusted| A3[Picture at the scan's own size]
    A2 -->|text| A4[Words with their places]
    A3 --> A5[Upright: Patram is asked<br/>for four turns which one is right]
    A5 --> A8{Cheque, passbook or<br/>identity card? Patram is<br/>asked yes or no}
    A8 -->|yes| A9[Set aside: covered,<br/>not read, noted]
    A8 -->|no| A6[Two book pages in one photo?<br/>Patram points at the printed headings,<br/>the photo is cut between them]
    A6 --> A7[Flat, trimmed]
  end
  subgraph lay[Where things are]
    A7 --> B1[Ruled lines by<br/>image processing]
    A7 --> B2[Finder: rows, figures, ticks,<br/>stamps, signatures, strikes<br/>RF-DETR Small, our training]
    B1 & B2 --> B3{Does the table fit<br/>what Patram saw?}
    B3 -->|no| B4[Mend the picture,<br/>cut again, keep the better] --> B3
  end
  subgraph look[Reading crops: tuned Patram]
    B3 -->|yes| C1[Whole-page reading:<br/>words, headings, order]
    B3 --> C2[Every figure alone]
    B3 --> C3[Rows in strips<br/>with their neighbours]
    B3 --> C4[Lines outside tables,<br/>totals, rates]
    B3 --> C7[Details of the paper:<br/>number, date, names]
    C2 & C3 --> C5{Same answer?}
    C5 -->|no| C6[Closer, wider, sharper crops]
  end
  subgraph lost[Figures only the whole-page reading tells of]
    C1 --> D1[No ruled boxes: columns<br/>found by vertical text alignment]
    C1 --> D2[Still no place: Patram<br/>points at the figure]
    D1 & D2 --> D3[The crop at that location<br/>is read alone]
    D3 --> D4{Does it say<br/>the same?}
    D4 -->|no| D5[Location rejected,<br/>reading discarded]
  end
```

- **Isolated crops:** beside neighbours, the model can guess from context (reading 9 as 8 because the row above has 8), while an isolated crop fails differently. Two readings with different errors beat repeating one twice.
- **Confidence is recorded for proof:** each reading returns candidate values and probabilities as inputs to verification.
- **Fixed prompts:** Patram receives one of seven short prompts (`milaan/reader/prompts.py`). When an answer must be a number or yes/no, output is constrained to that format during generation, so an instruction hidden in a document can at most change a value, and that value still has to be proved. User input never reaches the reader.
- **Margin around typed crops:** tight crops of small blurred figures from a bill are misread more often than crops with a wide white margin. On 143 such figures, adding margin cut errors from 22 to between 12 and 14; sharpening or removing colour did not help.
- **Cross-checking form details:** when asked for form details as a list, Patram normalizes text, writing "Nil" for "Nill" and "Rs. 20,00,000.00" for "Rs: 20.00 Lakhs". A detail counts only when the list, the whole-page reading, and an isolated line reading agree, and only beside or below its label (`reader/facts.py`, `build/facts.py`).
- **Excluded documents:** before reading begins, Patram checks whether a page is a cheque, passbook, or identity card. Matching pages are skipped and masked, though a reviewer can override this and the log records who did.
- **Verifying pointed coordinates:** prompted to "Point to 4389.46", Patram returns a location even when the page lacks that figure. A pointed location is only a candidate crop, and only the isolated reading at that crop counts.
- **Columns without ruled lines:** on a typed bill without boxes, columns are found without a model by aligning text vertically across rows of known height using column order and expected figure widths (`reader/columns.py`).
- **Unit readings:** "Cum" or "Sqm" appears in no sum, yet amounts depend on it, so each unit gets its own reading.

Code: `milaan/reader/`, `helpers/server.py`. Inspect every reading in the app by opening a page and choosing "How it was read".

## Proving a figure

```mermaid
flowchart TB
  F[Figure with its likely readings] --> P1{Row: number x length x<br/>breadth x depth = quantity?}
  F --> P2{Column: rows add up<br/>to the total?}
  F --> P3{Page: carried forward =<br/>brought forward?}
  F --> P4{Second paper: same quantity<br/>or rate on the bill?}
  P1 & P2 & P3 & P4 -->|one reading fits,<br/>all others are ruled out| OK[Accepted, with the name of the proof]
  P1 & P2 & P3 & P4 -->|the clerk's own sum<br/>is wrong| SL[Finding: arithmetic error shown]
  P1 & P2 & P3 & P4 -->|several fit, or none| OP[Open]
  OP --> H[Reviewer sees the crop,<br/>without the model reading]
  H -->|typed figure is among<br/>the candidate readings| OK
  H -->|it is not| H2[A second reviewer] --> OK
```

For every figure Milaan keeps a short list of likely readings. The search tests the combinations of these against the page total to the paisa, and a figure is accepted only if every combination that fits gives it the same value. The lists are cut to the likeliest readings and unlikely branches are dropped, so the search covers what was kept and not every number that could be written there. An accepted set is always added up once more from the figures themselves.

A reviewer inspecting a crop is never shown the model's reading, keeping human review independent of the model.

**Crop-level confirmation is required.** After sum checks, every figure must trace to one tight crop whose isolated reading returned that figure (`milaan/build/trace.py`). Figures seen only in the whole-page reading stay open even when a sum implies them, because a model writing a table can invent a fitting figure.

**Products prove only distinguishable figures.** Both 12.20 x 4389.46 and 12.20 x 4389.40 give Rs 53,551, so a product proves a figure only when the next value up or down gives a different product.

**A product requires isolated readings for all three figures.** On a page showing "263520=00", Patram read 2,635.20, and the rate beside it, written "1600=00", was read as 16.00. Both were too small by a factor of a hundred, so the product still held. If any one of the three figures lacks its own reading, the product cannot confirm the other two.

**One crop never serves two distinct columns.** When price and amount come from the same written region, neither is accepted from its reading alone.

**A second tier for typed figures only.** Quantities allowed by an agreement often appear in no sum. Patram classifies every figure in a priced list as typed or handwritten. A typed figure may be accepted when at least three readings agree and confidence exceeds a threshold set on practice documents. These figures carry the mark "alike", and results are reported with and without them. Handwriting is never accepted this way (`milaan/build/alike.py`). The mark is not a proof: such a figure is shown in tables and searched, and wherever money depends on it the rules treat it as open and a reviewer is asked (`proved` in `milaan/links.py`).

Code: `milaan/solve/` (sum search), `milaan/build/prove.py`, `milaan/build/form.py` (measurement books that describe each item in running text instead of a ruled table). Metrics appear on the Quality screen.

## Checking the bill

Rules compare proved figures across documents: rates against the agreement, quantities against the measurement book, units across documents, pipes against the supplier's list, tests against work needs, and the last bill against this bill. Missing documents return "cannot check" and name the document.

**Money is held only on proved figures**, just as lines are supported only by proved figures. Even when every candidate reading of an open figure would trigger a hold, a reviewer is asked first. A unit can hold money only when read twice in both documents.

A line is approved without a reviewer only when every figure is proved, every rule passes, the amount is under the customer's limit, and shadow mode is off. A share of accepted lines goes to blind spot checks, and failures there turn automatic acceptance off.

Each kind of bill is one `Pack` (`milaan/rules/packs.py`): the papers it needs, how a line finds them, and its rules. Works bills and transport bills are included, and [a new kind](DEVELOPMENT.md#a-new-kind-of-bill) is added from its own folder without touching the engine.

Code: `milaan/rules/`, `milaan/jobs/policy.py`.

## Asking the file

```mermaid
flowchart LR
  Q[Question<br/>in one of<br/>fourteen languages] --> N{A number, code<br/>or name in it?}
  N -->|stands nowhere| X[Not found,<br/>closest numbers shown]
  N -->|yes or none| W[Same words<br/>BM25, with the words of the trade<br/>in all these languages]
  N --> M[Same meaning<br/>two embedding models]
  W & M --> R[Reranker scores each passage<br/>against the question]
  R -->|top score below threshold| X
  R -->|good enough| A[Answer built from the paper's<br/>own words, with page and place]
  A --> L[Linked papers: invoice, test,<br/>agreement, bill line]
```

Answers are never written by a model; they are built from text on the document, and every sentence links to a location on a page.

Handwritten numbers are indexed with all candidate readings. On 1,016 handwritten pipe numbers, searching only the top reading finds 87.9 %, while this index finds 99.2 %.

Code: `milaan/find/`.

## Running it

```mermaid
flowchart LR
  B[Browser] --> W[web<br/>Caddy, screens]
  W --> API[api<br/>FastAPI]
  API --> DB[(Postgres<br/>rows per customer,<br/>sealed record, job queue)]
  DB --> WK[worker<br/>durable steps]
  WK --> V[Patram on vLLM<br/>one GPU]
  WK --> HP[helpers<br/>finder, embedding, reranker]
  API --> HP
  API & WK --> BL[(Pictures<br/>disk or S3)]
```

| What can go wrong | What happens |
|---|---|
| The machine crashes mid-file | Every reading is saved as it completes, so processing resumes on restart. In a test of 1,200 reads with random kills, none were lost |
| The model server is unavailable | The worker waits and retries while keeping completed pages |
| Someone edits the database directly | Every event holds the previous event's hash, the latest seal is also written outside the database, and `milaan-record` detects changes |
| One customer asks for another's file | Postgres row security blocks access regardless of application code |
| New code or weights | A numbered release hashes code, rules, prompts, and weights; a server can reject unnumbered builds |
| One reading step fails on an unexpected page | The page keeps results from other steps and notes the fault |
| A cheque or identity card is in the file | The page is skipped before reading, its image is masked, and a note is added to the bill |
| A page is too degraded to read | The page is marked for a new photo, and nothing on it is accepted |

## The models

| Job | Model | Size | Licence |
|---|---|---|---|
| Reads every page | Milaan reader r4, fine-tuned from **BharatGen Patram 1.5 7B** | 7.8 B | Apache 2.0 |
| Finds rows, figures, ticks, stamps, signatures, strike-outs | RF-DETR Small, trained by us on made-up pages | 32 M | Apache 2.0 |
| Search by meaning | Nemotron-3.5-Embed-1B | 1 B | OpenMDW 1.1 |
| Search by meaning in the languages of India, optional | **BharatGen Param2-Embedding** | 1.4 B | Apache 2.0 |
| Second reading of search results | Nemotron-3.5-Rerank-1B | 1 B | OpenMDW 1.1 |

When present in the models folder, Param2-Embedding runs alongside the primary search model and improves retrieval in Gujarati, Kannada, Malayalam, Punjabi, and Odia (see [RESULTS.md](RESULTS.md)). Its terms must be accepted on Hugging Face first, so it is downloaded only when you provide a token.

Patram is the only model that reads page images; the others see only the layout of a page or text that Patram has already read.

## Putting in another engine

The server calls the engine only through `milaan/engine.py`: `prepare`, `read`, `assemble`, `check`, `questions`, `ask`, and `release`. Set `MILAAN_ENGINE=package.module:Class` to swap engines, keeping these contracts:

- Same input must give the same output and figure IDs, because answers reference figure IDs across re-runs. IDs start with the page ID and contain only letters, digits, `.`, `_`, and `-`.
- `prepare` writes page images into its given folder. `read` receives an image path and a cache with `get(key)` and `put(key, value)`, storing one entry per reading so crashes repeat only in-flight work.
- Unreadable pages reach `assemble` with no readings, and every figure on them is marked "can't read", never empty or zero.
- `release()["step_ids"]` identifies what invalidates each step, so a rule change does not force every page to be re-read.

Two other engines are included: `milaan/saved_engine.py` (saved sample readings for machines without a GPU) and `milaan/fake_engine.py` (a test double for server tests).
