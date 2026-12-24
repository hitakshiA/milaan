# Milaan

**Reads the papers behind a contractor's bill, handwriting included, and says for every line: pay, hold or ask. Every answer shows the ink it rests on.**

When a school wall is built, the engineer measures it and writes the sizes by hand into a measurement book: number x length x breadth x depth, page after page. The bill is made from that book. Before the money goes out, somebody has to compare the bill with the book, the agreement, the invoices and the lab reports. In practice there is time to check a few lines.

Milaan checks all of them. It is built around [BharatGen Patram 1.5](https://huggingface.co/bharatgenai/Patram1.5-7B), an Indian document model, which runs on your own machine. No page leaves it.

- **Handwritten tables on phone photos**, not just clean scans. English, Hindi and Marathi, Devanagari digits too.
- **No silent mistakes.** A figure counts only if a sum on the paper, a second paper or a person confirms it. Everything else is asked, best question first.
- **Ask the file** in three languages: "What rate was agreed for the flooring?" The answer is a place on a page, or "not found".
- **What goes out** is an Excel file with live sums, a note to the contractor, and a sealed record of who decided what.

## Try it in two minutes, without a graphics card

You need [uv](https://docs.astral.sh/uv/) and [Node 22+](https://nodejs.org).

```bash
deploy/local.sh        # opens on http://localhost:8080
```

Open a sample file with one click. What Patram read on the sample papers was saved before; everything after that runs live on your machine: the proofs, the rules, the questions, the search, the Excel file. One sample is the real, public file of a school building in Bengaluru, 43 pages, which the script gets from the city's own server (it mostly answers only inside India).

## Run it for real

One machine with an NVIDIA card of 24 GB or more, Docker, and a Hugging Face token whose owner has accepted the terms of Patram 1.5:

```bash
HF_TOKEN=hf_... deploy/gpu.sh
```

It downloads the weights at fixed versions, puts our tuning into Patram, builds the images and starts everything. Now you can add papers of your own. More in [deploy/README.md](deploy/README.md), also for AWS.

## What it reaches

<!-- results:start -->
<!-- results:end -->

How each number was measured, with the failures, is in [docs/RESULTS.md](docs/RESULTS.md). The same numbers stand in the product under *Quality*.

## How it works

```mermaid
flowchart LR
  U[Scans, photos, PDFs] --> P[Turn, flatten, trim] --> L[Find lines,<br/>boxes, marks] --> R[Patram reads each<br/>figure alone and<br/>among its neighbours] --> S[Sums and second<br/>papers prove it] --> C[Rules check<br/>the bill] --> D[Pay, hold or ask]
```

Patram never has to say where something stands or whether it is sure. Our own code cuts the page, gives it one small piece at a time, and lets the paper's arithmetic decide between its likely readings. [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) has the whole pipeline with diagrams, and what happens when something breaks.

## What is where

| Folder | What |
|---|---|
| `milaan/reader` | picture to readings: straighten, cut, ask Patram |
| `milaan/build`, `milaan/solve` | readings to papers, rows and proved figures |
| `milaan/rules` | the checks, with a pack for construction and one for freight |
| `milaan/find` | search and questions |
| `milaan/jobs`, `milaan/store`, `milaan/api.py` | durable jobs, database, server. Routes in [docs/API.md](docs/API.md) |
| `helpers` | the small models beside Patram |
| `web` | the screens |
| `samples`, `demo` | sample files, with an answer key for the invented ones |
| `deploy` | laptop, one GPU machine, AWS |
| `tests`, `results` | tests, scores and the script that makes the tables |

## Tests

```bash
uv run pytest                               # server, jobs, reader, rules
sh tests/rules/run.sh                       # 5,000 invented bills against the rules
(cd web && npx playwright test)             # the screens
results/reproduce.sh                        # every number above that needs no graphics card
```

## What it does not do yet

- Dates and running totals on pages without ruled lines are often left open, so a person is asked more than needed there.
- A page blurred to about 13 dots per digit is refused; it has to be photographed again.
- It checks papers. It can't see whether a wall was built. For that it makes a list of the measurements that are most worth checking at the site.
- It is made for construction and freight bills. Another trade needs its own pack of rules.

## Licence

Apache 2.0, see [LICENSE](LICENSE) and [NOTICE](NOTICE). The interface parts in `web/src/kit` have licences of their own. "Milaan reader" is fine-tuned from BharatGen Patram 1.5 7B; BharatGen does not endorse this product.
