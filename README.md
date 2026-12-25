# Milaan

**Milaan compares a contractor's bill with its supporting documents, including handwriting, and shows for every line which figures agree, disagree, or need review.**

When a school wall is built, the engineer records the measurements by hand in a measurement book, and the bill is prepared from it. Before payment, staff must check the bill against the measurement book, agreement, invoices, and lab reports, though in practice there is only time to check a few lines.

Milaan checks all of those pages locally on your own machine using [BharatGen Patram 1.5](https://huggingface.co/bharatgenai/Patram1.5-7B), an Indian document model, so no page leaves it.

- **Handwritten tables:** Milaan reads phone photos of handwritten tables as well as clean scans.
- **Proof before acceptance:** a figure is accepted when a page sum, a second document, or a reviewer confirms it. Unproved figures become review questions, most useful first, shown beside their crop.
- **Search in fourteen languages:** ask "What rate was agreed for the flooring?" and get a page passage or "not found".
- **Outputs:** an Excel file with live sums, a contractor letter, a site-visit checklist, and a sealed log of reviewer decisions.

A reviewer decides every payment, and Milaan never connects to a bank.

> **Status (version 0.9):** On forty unseen real bills, Milaan accepted a wrong figure 26 times in 854; after fixes, once in 314 on twelve new bills. It still leaves nearly all claimed money to a reviewer, so use it alongside your usual check. Full numbers, including failures, are in [docs/RESULTS.md](docs/RESULTS.md).

## Look at it, without a graphics card

You need [uv](https://docs.astral.sh/uv/getting-started/installation) and [Node 22 or newer](https://nodejs.org).

```bash
./milaan.sh try
```

This opens `http://localhost:8080` with sample bills using saved Patram readings, while proofs, rules, review questions, search, and Excel export run live locally.

## Install it

On Linux with Docker and one NVIDIA GPU with 24 GB or more, run:

```bash
./milaan.sh setup
```

Setup checks the machine, asks a few questions, downloads the models, verifies every file, and starts Milaan; then create your account in the browser. No Hugging Face account is needed for the default setup. With prebuilt images and a fast link, it took under three minutes on a rented 24 GB GPU machine; the first run takes longer to download Docker images and about 13 to 24 GB of models.

Use `./milaan.sh status`, `backup`, `restore`, or `update` (`./milaan.sh` lists all). On its own host, install Milaan as an app window via *Install* in the browser address bar.

| Guide | For |
|---|---|
| [Setup](docs/SETUP.md) | what the machine needs, which size of the reader |
| [Using it](docs/USAGE.md) | from the first bill to the letter |
| [Administration](docs/ADMINISTRATION.md) | people, https, backups, updates |
| [Settings](docs/CONFIGURATION.md) and [troubleshooting](docs/TROUBLESHOOTING.md) | when something should be different, or is |
| [How it works](docs/ARCHITECTURE.md) and [the API](docs/API.md) | for developers |
| [Results](docs/RESULTS.md) and [the two-page paper](docs/milaan-paper.pdf) | what it reaches and where it fails |

## What it reaches

| | |
|---|---|
| Forty unseen city bills, 2,263 figures, first try | 58.5 % read right, 37.7 % accepted without a person, 26 of these 854 wrong |
| Twelve more unseen bills, 685 figures, after the repairs | 78.2 % read right, 45.8 % accepted, 1 of these 314 wrong |
| One school bill, 43 pages, mostly by hand (we built with it) | 524 of 567 figures read right, 454 accepted, none wrong; 22 % of the money clears without a person |
| Handwritten numbers, 575 from an open archive | 93.4 % with our tuning of Patram, 70.4 % without |
| Typed city papers | Patram without our tuning is 2.3 points better. You can choose it |
| A pile of 20 receipts with every total right | 92 % of the piles with proof and a person for the rest, 39 % by reading alone |
| Finding the right page among 210 / 8,561 | 87 % / 75 % first, 98 % / 82 % among five |
| Speed and cost | 7.9 s a page on a large card, 65 s on a 24 GB card; 690 to 1,650 rupees for 1,000 pages |

## How it works

```mermaid
flowchart LR
  U[Scans, photos, PDFs] --> P[Turn, flatten, trim] --> L[Find lines,<br/>boxes, marks] --> R[Patram reads each<br/>figure alone and<br/>among its neighbours] --> S[Sums and second<br/>papers prove it] --> C[Rules check<br/>the bill] --> D[Agrees, differs<br/>or ask a reviewer]
```

Patram does not locate fields or judge its own confidence. Milaan crops each page, sends one crop at a time to Patram, and lets the document's arithmetic choose among candidate readings.

**How Milaan addresses the three limits documented by the authors of Patram 1.5:**

| Limit | Way round | What it brings |
|---|---|---|
| English, and English mixed with another language | BharatGen's [Param2 Embedding](https://huggingface.co/bharatgenai/Param2-Embedding-1.4B) searches beside a second model; the reader learned digits in Devanagari | Questions in Kannada find the right English passage 84 times in 100 instead of 28; Devanagari digits 71 % right instead of 65 % |
| 32,768 tokens, so long files don't fit | every page is read by itself, then pages are sorted into papers and joined by item, invoice and page numbers | files of any length; 8,561 pages searched at once |
| 20 GB and more of card memory | our copies in 8 and 4 bits, [on Hugging Face](https://huggingface.co/hitakshiA) | 5.6 instead of 14.5 GiB for the reader; everything on one 24 GB card |

| Folder | What |
|---|---|
| `milaan/reader` | picture to readings: straighten, cut, ask Patram |
| `milaan/build`, `milaan/solve` | readings to papers, rows and proved figures |
| `milaan/rules` | the checks, with a pack for construction and an experimental one for freight |
| `milaan/find` | search and questions |
| `milaan/jobs`, `milaan/store`, `milaan/api.py` | durable jobs, database, server |
| `helpers` | the small models beside Patram |
| `web` | the screens |
| `samples`, `demo` | sample files, with an answer key for the invented ones |
| `deploy` | images, model list, AWS |
| `tests`, `results` | tests, scores and the scripts that make the tables |

## What it does not do

- Milaan checks documents and cannot verify whether a wall was built, so it lists the measurements most worth checking on site.
- Most money on a real bill stays open until a reviewer checks a few flagged figures.
- Footnotes on measurement book pages and pages without ruled lines are often missed, and pages too blurred to read are returned.
- Milaan is built for Indian public-works running bills, so another trade needs its own rule pack.
- E-mail intake, single sign-on, second-factor login, a phone app, and accounting links are not built yet; documents enter through the browser, a watched folder, or the API.

## Help, and helping

To report a bug or misread page, [open an issue](.github/ISSUE_TEMPLATE) after covering personal names and numbers. See [CONTRIBUTING.md](CONTRIBUTING.md) and [docs/DEVELOPMENT.md](docs/DEVELOPMENT.md) to contribute, and [SECURITY.md](SECURITY.md) for security reports.

## Licence

Licensed under Apache 2.0 (see [LICENSE](LICENSE) and [NOTICE](NOTICE)). UI parts in `web/src/kit` carry their own licences. "Milaan reader" is fine-tuned from BharatGen Patram 1.5 7B, and BharatGen does not endorse this product.
