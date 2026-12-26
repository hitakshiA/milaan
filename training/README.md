# How we taught Patram to read handwriting

The scripts here made [Milaan Reader 7B](https://huggingface.co/hitakshiA/Milaan-Reader-7B) from BharatGen's [Patram 1.5](https://huggingface.co/bharatgenai/Patram1.5-7B), and [Milaan Finder](https://huggingface.co/hitakshiA/Milaan-Finder) from RF-DETR Small. They stand as they ran on 24 December 2026, with the folder names of our machine in them. The product doesn't need them, because `./milaan.sh setup` downloads the finished models.

## Four runs

Each run was tested before the next one was planned. The two columns count cells on 42 pages of a measurement book of the Nashik Municipal Corporation. It was never trained on, although we looked at it while working. Patram as published reads 74.8 % of the lengths and 66.3 % of the quantities.

| Run | What was new | Lengths right | Quantities right | What we learned |
|---|---|---:|---:|---|
| 1 | Drawn tables with the digits of 3,597 real writers | 81.0 % | 73.3 % | What it learns on drawn pages carries over to real ones |
| 2 | More writers, and the 1 and 7 of a clerk | 87.2 % | 79.1 % | Long numbers got worse. It also ran out of memory at step 900, so the save at step 800 was used |
| 3 | Whole pages without lines, ordinary pages mixed in | 88.4 % | 80.1 % | It began to forget Hindi and Marathi |
| **4** | Real old handwriting, Marathi and Hindi pages | 86.9 % | 80.8 % | The languages came back. This is the published model |

Run 4 took 60 minutes for 3,000 steps on one RTX PRO 6000 and used 75.7 GB of its memory: LoRA with rank 32 on the language model, the adapter and the vision tower, 10,237 pictures, learning rate 5e-5. It is published as [Milaan-Reader-7B-LoRA](https://huggingface.co/hitakshiA/Milaan-Reader-7B-LoRA). The LoRAs and logs of all four runs, step by step, are in [milaan-mb-reader-7b-lora](https://huggingface.co/hitakshiA/milaan-mb-reader-7b-lora). How the result does on open handwriting that nobody had looked at is in [Results 2](../docs/RESULTS.md#2-which-copy-of-patram-reads-best).

## What makes the pages

| Script in `reader/` | What it does |
|---|---|
| `bank.py`, `clean.py`, `penbank.py` | Collect digits by writer from NIST Special Database 19 and UCI Pen Digits, and drop those with a wrong label |
| `gen_r1.py`, `gen.py` | Draw strips of a measurement book. Every figure is random and the quantity never follows from the sizes, so the model has to read instead of calculate. A digit under a blot is labelled `?` |
| `gen_free.py`, `gen_page.py` | Draw pages without ruled lines, and whole pages with a box round everything |
| `gen_dev.py` | Draws site papers in Marathi and Hindi with Devanagari digits |
| `uos/` | Cuts rows and cells from the weather books of UoS Data Rescue. Forty-one pages stay out for the test |
| `keep.py` | Lets the published Patram read 262 ordinary pages, so that training doesn't change how it reads print |

## Training and testing

| Script | What it does |
|---|---|
| `reader/train.py` | LoRA training on one card. Pictures of like size go together, some are bent and shaded as in a photo |
| `reader/run1.sh` to `run4.sh` | The settings of the four runs. Run 3 goes on from run 2, run 4 from run 3 |
| `reader/ledger.py` | Writes down everything about a run while it goes: settings, hashes of the data, loss, speed, memory |
| `reader/exam.py` | Tests on writers that training never saw |
| `reader/merge.py`, `soup.sh` | Fold the LoRA into the weights, or mix several saves |
| `reader/ink.py` | A second checker of 1.9 million numbers. It added nothing once Patram was tuned, so the product doesn't have it |
| `finder/train.py`, `finder/look.py` | Teach RF-DETR Small to put boxes on a page, and draw what it sees |

## The first day

`first-tests/` holds what we tried on 23 December, before any tuning: asking for one figure, for a strip, for a column, for the page, and finally letting the multiplication in a row decide between readings. That last idea (`proof.py`) became [`milaan/solve`](../milaan/solve).

Every source and its licence is in [docs/DATA.md](../docs/DATA.md).
