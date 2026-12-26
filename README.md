# Milaan

**Milaan compares a contractor's bill with its supporting documents, including handwriting, and shows for every line which figures agree, disagree, or need review.**

[![A checked bill in Milaan: the amount the documents support, the amount on hold, the amount that needs a person, and every line of the bill](web/src/assets/story/app-result.webp)](https://milanpatram.vercel.app)

[Try a recorded example in the browser](https://milanpatram.vercel.app). It shows a public bill of the city of Bengaluru, with personal details covered.

When a school wall is built, the engineer records the measurements by hand in a measurement book, and the bill is prepared from it. Before payment, staff must check the bill against the measurement book, agreement, invoices, and lab reports, though in practice there is only time to check a few lines.

Milaan runs locally using [BharatGen Patram 1.5](https://huggingface.co/bharatgenai/Patram1.5-7B), an Indian document model, so no page leaves your machine.

- **Handwritten tables:** Milaan reads phone photos of handwritten tables as well as clean scans.
- **Proof before money:** a line is cleared or held only on figures that a page sum, a second document, or a reviewer confirms. A typed figure that several separate readings agree on is shown and searched, but no money rests on it. Everything else becomes a review question, most useful first, shown beside its crop.
- **Search in fourteen languages:** ask "What rate was agreed for the flooring?" and get a page passage or "not found".
- **Outputs:** an Excel file with live sums, a contractor letter, a site-visit checklist, and a sealed log of reviewer decisions.

Milaan does not pay bills or connect to a bank. By default, it only shows what it would clear, and a reviewer decides every line. An administrator can later allow small lines to clear without a reviewer, up to a limit that starts at zero.

> **Status (version 0.9):** We ran three blind tests on unseen city bills. Wrong accepted figures were 47 of 958 in the first test, 3 of 381 in the second, and 40 of 612 in the third, where the digits were right but most of the 40 stood under a wrong column heading. Nearly all claimed money still goes to a reviewer, so use Milaan beside your usual check. All numbers, including failures, are in [docs/RESULTS.md](docs/RESULTS.md), and [one command](#check-our-numbers) recounts them.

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

Setup checks the machine, asks a few questions, downloads the models, verifies every file, and starts Milaan; then create your account in the browser. No Hugging Face account is needed for the default setup. With prebuilt images and a fast link, it took under three minutes on a rented 24 GB GPU machine; the first run takes longer to download Docker images and 12 to 22 GB of models.

Use `./milaan.sh status`, `backup`, `restore`, or `update` (`./milaan.sh` lists all). On its own host, install Milaan as an app window via *Install* in the browser address bar.

| Guide | For |
|---|---|
| [Setup](docs/SETUP.md) | what the machine needs, which size of the reader |
| [Using it](docs/USAGE.md) | from the first bill to the letter |
| [Administration](docs/ADMINISTRATION.md) | people, https, backups, updates |
| [Settings](docs/CONFIGURATION.md) and [troubleshooting](docs/TROUBLESHOOTING.md) | when something should be different, or is |
| [How it works](docs/ARCHITECTURE.md) and [the API](docs/API.md) | for developers |
| [Results](docs/RESULTS.md) and [the two-page paper](docs/milaan-paper.pdf) | what it reaches and where it fails |
| [Timing your own bills](docs/TRIAL.md) | a one-page plan for a trial in an office, which nobody has done yet |

## What it reaches

| | |
|---|---|
| First blind test, 40 city bills | 58.5 % of the figures read right, 37.7 % accepted without a person, 47 of 958 accepted figures wrong |
| Second blind test, 12 city bills, after repairs | 78.2 % read right, 45.8 % accepted, 3 of 381 wrong |
| Third blind test, 20 city bills, two copies of Patram | 59.7 % read right, 46.6 % accepted, 40 of 612 wrong or under a wrong heading |
| Random sample of 360 accepted figures from the other pages of these bills | 18 wrong or under a wrong heading, which is 8.4, 1.7 and 5.1 % in the three tests |
| One school bill, 43 pages, mostly handwritten (we built with it) | 526 of 569 figures read right, 456 accepted, 7 of 592 accepted figures wrong or under a wrong heading; 22 % of the money clears without a person |
| Handwritten numbers, 575 from an open archive | 93.4 % with our tuning of Patram, 70.4 % without |
| Our tuning on city papers, mostly typed | 58.6 % read right on the 20 new bills, 54.6 % without it; no gain on the 40 bills of the first test. Both copies together read the most each time, which did not make their decisions better |
| A pile of 20 shop receipts with every total right, if the person who answers the open ones is always right | 200 receipts kept aside: 100 % of the piles with Milaan, 42 % by one reading. 800 practice receipts: 93 % and 34 % |
| Finding the right page among 210 / 8,561 pages of a public benchmark | 87 % / 75 % first, 98 % / 82 % among the first five |
| Speed | 7.9 s a page on a card with 96 GB, 69 s on one with 24 GB |
| Cost for an office with 100 bills a month | Rs 110 a bill on a rented 24 GB card that runs only while it reads, Rs 264 if it stays on in office hours |

## How it works

```mermaid
flowchart LR
  U[Scans, photos, PDFs] --> P[Turn, flatten, trim] --> L[Find lines,<br/>boxes, marks] --> R[Patram reads each<br/>figure alone and<br/>among its neighbours] --> S[Sums and second<br/>papers prove it] --> C[Rules check<br/>the bill] --> D[Agrees, differs<br/>or ask a reviewer]
```

Patram cannot tell which of its readings are wrong, and when asked to locate a figure it returns a position even if the figure is not on the page. Milaan therefore finds the table cells itself, sends Patram one crop at a time, and uses sums on the page to choose among the readings.

**How Milaan addresses the three limits documented by the authors of Patram 1.5:**

| Limit | Way round | What it brings |
|---|---|---|
| English, and English mixed with another language | BharatGen's [Param2 Embedding](https://huggingface.co/bharatgenai/Param2-Embedding-1.4B) searches beside a second model; the reader learned digits in Devanagari | For questions in Kannada about English passages of a public set, Param2 finds the right one 84 times in 100 and our first model 28 times; Devanagari digits are 71 % right instead of 65 % |
| 32,768 tokens, so long files don't fit | every page is read by itself, then pages are sorted into papers and joined by item, invoice and page numbers | up to 1,000 pages in one file and any number of files in a bill; search was tested on 8,561 pages |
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

## Check our numbers

```bash
results/reproduce.sh
```

This command needs [uv](https://docs.astral.sh/uv/getting-started/installation), but no graphics card and no installed Milaan. It takes about 15 minutes on 16 processor cores; `results/reproduce.sh quick` takes about 5 minutes and does not rebuild the city bills. It uses the saved Patram readings to rebuild and check every test bill, compares each count with [results/numbers.json](results/numbers.json), and checks the sentences with a test result in this page, `docs/RESULTS.md`, the paper and the website against the counts. On an installed system, `./milaan.sh measure` also re-reads the public test sets, and `./milaan.sh measure city` the city bills as well. Dataset details and licences are in [docs/DATA.md](docs/DATA.md).

## What it does not do

- Milaan checks documents and cannot verify whether a wall was built, so it lists the measurements most worth checking on site.
- Most of the money on a real bill stays open until a reviewer answers the questions (24 to 42 on the median bill in each blind test). On the school bill, 53 answers simulated from the key raise the cleared share from 22 to 52 %.
- Footnotes on measurement book pages and pages without ruled lines are often missed, and pages too blurred to read are returned.
- Milaan is built for Indian public-works running bills, so another trade needs its own rule pack.
- E-mail intake, single sign-on, second-factor login, a phone app, and accounting links are not built yet; documents enter through the browser, a watched folder, or the API.

## Help, and helping

To report a bug or misread page, [open an issue](.github/ISSUE_TEMPLATE) after covering personal names and numbers. See [CONTRIBUTING.md](CONTRIBUTING.md) and [docs/DEVELOPMENT.md](docs/DEVELOPMENT.md) to contribute, and [SECURITY.md](SECURITY.md) for security reports.

## Licence

Licensed under Apache 2.0 (see [LICENSE](LICENSE) and [NOTICE](NOTICE)). UI parts in `web/src/kit` carry their own licences. "Milaan reader" is fine-tuned from BharatGen Patram 1.5 7B, and BharatGen does not endorse this product.
