# How Milaan works

A contractor's bill is only a list of figures. What makes them true is in other papers: a handwritten measurement book, the agreement with its rates, invoices, lab reports. Milaan reads all of them and says for every line of the bill: **pay**, **hold** or **ask**, and shows the ink behind the answer.

Three rules hold everywhere in the code:

1. **A figure is used only when something other than the model agrees with it.** A sum on the paper, a second paper, or a person. "The model was sure" never counts.
2. **The ink is never corrected.** If the clerk multiplied wrongly, that is a finding, and the written figure stays as it is.
3. **"Not there", "left blank" and "can't be read" are three different answers.**

## The whole way of a file

```mermaid
flowchart LR
  U[Scans, photos, PDFs] --> P[Prepare<br/>turn, flatten, trim]
  P --> L[Layout<br/>lines, boxes, marks]
  L --> R[Read<br/>Patram, many small looks]
  R --> A[Assemble<br/>pages to papers and rows]
  A --> S[Prove<br/>sums and second papers]
  S --> C[Check<br/>rules of the trade]
  C --> D{Every line<br/>of the bill}
  D -->|all figures proved,<br/>rules pass| Pay
  D -->|papers disagree| Hold
  D -->|a figure is open| Ask[Ask a person<br/>best question first]
  Ask -->|answer| S
  S --> I[Search index]
  I --> Q[Ask the file]
  Pay & Hold & Ask --> E[Excel with live sums,<br/>note to the contractor,<br/>sealed record]
```

Every step is a plain function: the same input gives the same output (`milaan/engine.py`). The server saves what goes in and what comes out, so a step can be run again after a change without paying for the reading twice.

## Reading a page

Patram 1.5 reads whole pages well when they are printed. On a photo of a handwritten table it skips rows, and a table it writes down says nothing about where each figure stands. So the reading of the whole page is only the beginning: it gives words, headings and order. Every figure then has to be found on the paper and read again there, alone.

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
  subgraph look[What stands there: Patram, tuned]
    B3 -->|yes| C1[One look at the page:<br/>words, headings, order]
    B3 --> C2[Every figure alone]
    B3 --> C3[Rows in strips<br/>with their neighbours]
    B3 --> C4[Lines outside tables,<br/>totals, rates]
    B3 --> C7[Details of the paper:<br/>number, date, names]
    C2 & C3 --> C5{Same answer?}
    C5 -->|no| C6[Closer, wider, sharper looks]
  end
  subgraph lost[Figures only the whole-page reading tells of]
    C1 --> D1[No ruled boxes: columns<br/>found by ink above ink]
    C1 --> D2[Still no place: Patram<br/>points at the figure]
    D1 & D2 --> D3[The ink at that place<br/>is read alone]
    D3 --> D4{Does it say<br/>the same?}
    D4 -->|no| D5[The place was wrong,<br/>the look does not count]
  end
```

- **Why a figure is read alone.** Beside its neighbours the model guesses from habit: a 9 becomes an 8 because the row above has an 8. Alone it makes other mistakes. Two readings with different mistakes are worth more than one reading twice.
- **Certainty is kept, not trusted.** Every look brings its likely readings with their chances. They are candidates for the proof, not a verdict.
- **The questions are fixed.** Patram gets one of seven short prompts (`milaan/reader/prompts.py`). Where the answer can only be a number or yes or no, it is held to that form while it writes, so an order hidden in a document has no way out. Nothing a user types ever reaches the reader.
- **A typed figure gets air.** A small blurred figure cut tightly out of a bill is read wrong more often than the same cut on a wide white margin: on 143 such figures the margin took wrong readings from 22 to between 12 and 14. Sharpening or removing colours did not help.
- **A form is asked twice, and the paper decides.** Asked for the details of a form as a list, Patram tidies up: it writes "Nil" where the paper says "Nill", and "Rs. 20,00,000.00" where it says "Rs: 20.00 Lakhs". So a detail counts only if the list, the reading of the whole page and a look at that line alone say the same, and only behind or under its own label (`reader/facts.py`, `build/facts.py`).
- **Papers that should not be here.** Before anything is read, Patram is asked whether the page is a cheque, a passbook or an identity card. Such a page is set aside: not read, its picture covered. A person can have it read after all, and the record says who.

- **Patram can point, and it points at things that are not there.** Asked to "Point to 4389.46" it gives a place, also when the page has no such figure. So a point is a guess where to look, and only what is then read at that place counts.
- **Where the columns stand.** A typed bill without lines has no boxes to cut. In rows whose height is known, writing stands above writing; which stretch of ink is which column follows from the order of the columns and from how wide their figures must be. No model is asked (`reader/columns.py`).
- **A unit gets its own look.** "Cum" or "Sqm" stands in no sum, and money can hang on it.

Code: `milaan/reader/`, `helpers/server.py`. Every look can be seen in the product: open a page, then "How it was read".

## Proving a figure

```mermaid
flowchart TB
  F[Figure with its likely readings] --> P1{Row: number x length x<br/>breadth x depth = quantity?}
  F --> P2{Column: rows add up<br/>to the total?}
  F --> P3{Page: carried forward =<br/>brought forward?}
  F --> P4{Second paper: same quantity<br/>or rate on the bill?}
  P1 & P2 & P3 & P4 -->|one reading fits,<br/>all others are ruled out| OK[Accepted, with the name of the proof]
  P1 & P2 & P3 & P4 -->|the clerk's own sum<br/>is wrong| SL[Finding: the slip is shown]
  P1 & P2 & P3 & P4 -->|several fit, or none| OP[Open]
  OP --> H[A person sees the ink,<br/>never our guess]
  H -->|typed figure fits the ink| OK
  H -->|does not fit| H2[A second person] --> OK
```

The sums are searched completely: every combination of the likely readings of a page is tried against its total, to the paisa. A figure is accepted only if every combination that fits gives it the same value.

A person who has to read the ink is never shown what the machine read. Otherwise the second witness would only repeat the first.

**A figure must have been seen.** After the sums, every figure is traced to one tight place where a look of its own says that very figure (`milaan/build/trace.py`). If only the reading of the whole page tells of it, it stays open, even when a sum calls for it: a model that writes down a table can also write down a figure that would fit.

**A product proves only what it can tell apart.** 12.20 x 4389.46 and 12.20 x 4389.40 both come to Rs 53,551. So a figure is proved by a product only when the next figure up or down would give another product.

**A second tier, for typed figures only.** The quantity an agreement allows often stands in no sum. Patram is asked of every figure in a priced list whether it is typed or written by hand. A typed one may also be accepted when at least three looks agree and the reader's certainty is over a bar; the bar was set on practice papers. Such figures carry the proof "alike", so everybody can tell them from proved ones, and results are always given with and without them. Handwriting is never accepted this way (`milaan/build/alike.py`).

Code: `milaan/solve/` (search of sums), `milaan/build/prove.py`, `milaan/build/form.py` (books written like letters). What it reaches is on the Quality screen.

## Checking the bill

Rules compare proved figures across papers: rate against agreement, quantity against book, unit against unit, pipes against the supplier's list, tests against what the work needs, last bill against this bill. A rule that needs a paper which is missing answers "cannot check" and names the paper.

**Money is held only on proved figures**, just as it is paid only on proved figures. If a figure is open and every likely reading of it would lead to a hold, a person is still asked first. A unit can hold money only when it was seen twice in both papers.

A line is paid by itself only if every figure is proved, every rule passes, the amount is under the customer's limit, and the customer has left shadow mode. A share of accepted lines goes to blind spot checks. If those go wrong, automatic acceptance switches itself off.

Code: `milaan/rules/`, `milaan/jobs/policy.py`.

## Asking the file

```mermaid
flowchart LR
  Q[Question<br/>English, Hindi, Marathi] --> N{A number, code<br/>or name in it?}
  N -->|stands nowhere| X[Not found,<br/>closest numbers shown]
  N -->|yes or none| W[Same words<br/>BM25, trade words in 3 languages]
  N --> M[Same meaning<br/>embedding]
  W & M --> R[Second model reads the question<br/>with each piece and scores it]
  R -->|best piece under the bar| X
  R -->|good enough| A[Answer built from the paper's<br/>own words, with page and place]
  A --> L[Linked papers: invoice, test,<br/>agreement, bill line]
```

The answer is never written by a model. It is put together from what stands on the paper, and every sentence points to a place on a page.

Handwritten numbers are kept in the index with all their likely readings. On 1,016 handwritten pipe numbers, normal search on the best reading finds 87.9 %, this index 99.2 %.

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
| The machine dies in the middle of a file | Every look is saved as it comes. The next start goes on from there. Killed at random in a test of 1,200 reads: none lost |
| The model server is away | The worker waits and tries again; finished pages stay |
| Somebody edits the database | Every event carries the hash of the one before, and the last seal is also written outside the database. `milaan-record` finds the change |
| One customer asks for another's file | Postgres row security refuses, whatever the code does |
| New code or weights | A numbered release holds the hash of code, rules, prompts and weights. A server can be told to refuse anything without a number |
| One step of the reading fails on a paper nobody foresaw | The page keeps what the other steps found and carries a note of the fault |
| A cheque or an identity card is in the pile | The page is set aside before it is read, its picture is covered, the bill gets a note |
| A page is too bad to read | The page is marked for a new photo. Nothing on it is accepted |

## The models

| Job | Model | Size | Licence |
|---|---|---|---|
| Reads every page | Milaan reader r4, fine-tuned from **BharatGen Patram 1.5 7B** | 7.8 B | Apache 2.0 |
| Finds rows, figures, ticks, stamps, signatures, strike-outs | RF-DETR Small, trained by us on made-up pages | 32 M | Apache 2.0 |
| Search by meaning | Nemotron-3.5-Embed-1B | 1 B | OpenMDW 1.1 |
| Second reading of search results | Nemotron-3.5-Rerank-1B | 1 B | OpenMDW 1.1 |

Patram is the only model that reads a page. The others never see more than a picture's layout or text that Patram has already read.

## Putting in another engine

The server knows the engine only through the functions in `milaan/engine.py`: `prepare`, `read`, `assemble`, `check`, `questions`, `ask`, `release`. `MILAAN_ENGINE=package.module:Class` puts in another one. It has to keep these promises:

- Same input, same output, same ids. An answer points at a figure's id, so an id may not change when the file is solved again. Ids start with the page id and hold only letters, digits, `.`, `_` and `-`.
- `prepare` writes pictures into the folder it is given. `read` gets a path to such a picture, and a cache with `get(key)` and `put(key, value)`: one entry for every look, so a crash repeats only what was in flight.
- A page that could not be read comes to `assemble` with no readings. Every figure on it is then "can't read", never empty and never zero.
- `release()["step_ids"]` names what changes each step. Without it, a change in one rule would read every page again.

Two more engines are in the box: `milaan/saved_engine.py` (saved readings of the sample papers, for a machine without a graphics card) and `milaan/fake_engine.py` (a stand-in for the server's tests).
