# Data

This page lists every data set behind Milaan, with its licence, what we took from it, and which pages were kept apart. No data set contains Aadhaar cards, PAN cards, bank papers or medical records.

## Used for training

| Source | Licence | What we took |
|---|---|---|
| [NIST Special Database 19](https://www.nist.gov/srd/nist-special-database-19) | Public domain | Digits of 3,597 writers, set into measurement tables that we drew by program |
| [UCI Pen-Based Recognition of Handwritten Digits](https://archive.ics.uci.edu/dataset/81) (E. Alpaydin, F. Alimoglu) | CC BY 4.0 | Pen strokes of digits, drawn into the same tables |
| [UCI Devanagari Handwritten Character Dataset](https://archive.ics.uci.edu/dataset/389) (S. Acharya, P. Gyawali) | CC BY 4.0 | Devanagari digits, drawn into Marathi and Hindi pages |
| [UoS Data Rescue](https://zenodo.org/records/15730546) (L. G. Singh, S. E. Middleton, 2025) | CC BY 4.0 | 308 scanned pages of handwritten weather books. 41 pages were kept apart for the test below |
| [DocLayNet](https://huggingface.co/datasets/docling-project/DocLayNet-v1.2) (IBM) | CDLA-Permissive 1.0 | 262 printed pages from the start of `data/train-00003-of-00072.parquet`. The training text is what the published Patram read on them, so that tuning does not change how ordinary pages are read |
| [Mozilla Common Voice](https://github.com/common-voice/common-voice) | CC0 | Hindi, Marathi and English sentences, set in open fonts |
| Fonts | SIL Open Font License | Print and handwriting fonts for the drawn pages |

Milaan Finder was trained on drawn pages only. Milaan Reader was trained on the sources above. No city bill, no page of the Nashik measurement book and no page of a public benchmark was used to train either model.

## Kept apart from training

The weather books were split before the last training run. Two collections (Ambanja 1904 and Zanzibar 1882) were held out completely. From the others, we held out every page whose file name, read as one number byte by byte, divides by 11. Both lists are in [`results/raw/weather/split.json`](../results/raw/weather/split.json), and the coordinates of all 835 test crops are in `pieces.json.gz` beside it. `python results/bench/weather.py` cuts the same crops from the original scans.

The two whole collections matter most, because their handwriting is absent from training. On the other held-out pages the writer may also appear in the training pages.

## Used for measuring only

| Source | Licence | What we measured |
|---|---|---|
| UoS Data Rescue, the 41 held-out pages | CC BY 4.0 | Reading of old handwriting |
| [CORD v2](https://huggingface.co/datasets/naver-clova-ix/cord-v2) (Clova AI) | CC BY 4.0 | Which figures may be accepted without a person. Thresholds were set on the 800 receipts of the training split. The 200 receipts of the validation and test splits were scored once |
| [OHR-Bench v2](https://huggingface.co/datasets/opendatalab/OHR-Bench) (OpenDataLab) | CC BY 4.0 on Hugging Face. The project's GitHub page restricts it to research | Search over 8,561 pages. This is a research measurement, and nothing from the set is part of the product |
| [Sarvam Indic OCR Bench](https://huggingface.co/datasets/sarvamai/indic-ocr-bench) | Apache 2.0 | Reading of Indian languages |
| [Hindi business papers](https://huggingface.co/datasets/hyperbots-inc/synthetic-hindi-business-documents) (Hyperbots) | CC BY 4.0 | Reading of printed Hindi papers |
| [Belebele](https://huggingface.co/datasets/facebook/belebele) (Meta) | CC BY-SA 4.0 | Search by meaning in Indian languages |
| Measurement book of the [Nashik Municipal Corporation](https://nmc.gov.in/) | Published by the corporation for non-commercial use with credit | Reading of 42 pages with 1,040 figures. We looked at these pages while choosing settings, so this is not a blind test |
| Bills of the Bruhat Bengaluru Mahanagara Palike | Public on the city's server, no open licence stated | The city bill tests described below |

`python results/bench/get.py` downloads the public datasets at the versions we measured. Their page images are not in this repository. `results/raw` stores the saved model readings, along with the benchmark answer texts needed for scoring, so all scores can be recounted without downloading.

## The city bills

The city of Bengaluru publishes supporting documents for its contractors' bills, and the Internet Archive holds a public copy. We drew jobs at random from that copy (9,119 jobs in the first draw, 9,154 in the later two), excluding any job seen before. Each draw shuffled the sorted list of jobs with a random generator started from a fixed seed (20261225, 20261226 and 20261227, see `results/city/draw.py`) and took the first jobs that had a measurement book, a bill and a rate list. The three draws are in `results/city/jobs.json`, `jobs2.json`, and `jobs3.json`, with the URL and SHA-1 of every file.

We repeated the draws on 26 December 2026. The second and third gave the same files again, byte for byte. The first can't be repeated, because the archive then listed 9,119 jobs and lists 9,154 now, and we did not save the older list.

From each job we took only the measurement book, bill, and rate list, excluding bank documents and site photographs. One job in the first draw contained a cheque photograph. We removed it before reading anything and dropped it from the list so repeated runs do not fetch it.

Some archive files are a single blank page uploaded for a missing document, so that blank sheet appears in multiple jobs. It has no text, and no other file is shared between development and test jobs.

**Answer keys.** AI assistants typed the figures from the page images before anybody opened what Milaan had read on these pages. The assistant that typed `first` and `second` also wrote Milaan's code. People did not type these keys, and we have no record that a person checked them, which is the main reservation about these tests. The keys are in `results/city/keys/`, one folder for each test:

| Folder | Pages | How it was typed | What was fixed before the first scoring |
|---|---|---|---|
| `loose` | 14 | once | SHA-256 `eef26185623fe5dd199866d0574806f3763b155d0de4998ab59449f5ac32de33` of one file with all pages, noted on 24 December 2026. That file is not in this repository. The 14 text files here hold the same figures |
| `first` | 75 | once | No hash was noted. The files were written on 25 December between 02:42 and 03:00 UTC and first scored at 05:20 |
| `second` | 22 | once | `cat *.txt \| sha256sum` gives `2f8e8d586ee86095fb61c3530c029e849e4bffff669224ca1556b844ff434956`, noted on 25 December at 15:34 UTC. The first scoring was at 16:26 |
| `third` | 40 | twice, by two assistants that did not see each other's text. The differences on 9 pages were settled by a third look | `sha256sum *.txt \| sha256sum` gives `23ab3822707051f367eb121dedd6187a6fd666d6d719899391ec3bb6538c3c59`, noted on 25 December at 20:25 UTC. The first scoring was at 22:41 |

`keys/SHA256SUMS` lists the hash of every key file as it is now, written on 26 December after all scoring. Anybody can run `sha256sum -c SHA256SUMS` in that folder and the two commands above in `second` and `third` (with `LC_ALL=C`), and will see that the files are the ones these hashes belong to. The times rest on our word: they come from our work diary and from file dates, and no outside party stamped them. For the first test there is only the file date.

Two more files in the folders were made after the scoring, also by AI assistants, and were corrected until 26 December. `beside.jsonl` holds accepted figures that the typed keys say nothing about, looked up on the page, and `holds.tsv` says for each hold whether the papers support it.

**Personal details.** The saved readings in `results/city/saved/` keep every figure as read. Names of people, firms, and streets were replaced with other letters of the same length, as were telephone, tax, and account numbers, following `results/city/mask.py`. A long number that still looks like an account or a telephone number in these files therefore has invented digits and belongs to nobody we know of. This masking also alters some non-name words, breaking a few links between documents. All published counts come from these masked readings so anyone can reproduce them.

**Page images.** The original page images are not in this repository. `samples/fetch.py` fetches the sample file from the city's server, which mostly responds only inside India. [`samples/school-bill`](../samples/school-bill) holds a copy of the same 11 files, 43 pages at the size Milaan works with (at most 3,000 pixels), with personal details covered. They are there to try Milaan with. Our results for this file were measured on the original pages, not on these copies. On the copies, a normal installation with the 4-bit reader found the bill's total of Rs 19,01,288, held item 9 because its unit differs from the agreement, and left 127 figures for a person. Rs 89,375 cleared without one, less than on the original pages ([`results/raw/school-copies.txt`](../results/raw/school-copies.txt)). The website and paper show pictures of selected pages from that file (job 147-17-000088, a school in Koramangala), credited to the city. These pictures are in `web/src/assets/story` and `docs/paper`.

The city puts these papers on its own server, where anybody can open them without a login. We found no open licence for them, neither from the city nor on the Internet Archive. We therefore claim no right to them, and the Apache License of this repository does not cover them. We show them because they document how public money was spent and because the research can't be checked without seeing the kind of page it is about. Names, signatures, telephone numbers and addresses are covered.

If you are named in these papers, or speak for the city, and want a page taken down, open an issue on GitHub or, if it should stay private, use *Security*, then *Report a vulnerability* ([SECURITY.md](../SECURITY.md)). We will take the page down. Please put no personal details into a public issue.

A finding on one of these bills means two documents disagree, and says nothing about the conduct of any person.

## Invented papers

The files in `demo/papers` are drawn by program. The people, firms and works in them do not exist. Their pen strokes come from NIST Special Database 19 and the UCI digits. They are used in the test suite and as a first example after installation.
