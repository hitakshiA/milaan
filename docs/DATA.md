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

The weather books were split before the last training run. Two collections were held out whole: Ambanja 1904 and Zanzibar 1882. From the other collections we held out every page whose file name, read as one number byte by byte, divides by 11. Both page lists are in [`results/raw/weather/split.json`](../results/raw/weather/split.json), and the exact place of all 835 test pictures is in `pieces.json.gz` beside it. `python results/bench/weather.py` cuts the same pictures from the original scans.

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

`python results/bench/get.py` downloads the public sets at the versions we measured. Their page pictures are not part of this repository. `results/raw` holds what the models read on them, with the sets' own answer texts where scoring needs them, so that the scores can be counted again without a download.

## The city bills

The city of Bengaluru publishes the papers behind its contractors' bills, and the Internet Archive holds a public copy of them. We drew jobs by lot from that copy (9,119 jobs at the first draw, 9,154 at the later two), with a fixed seed, after leaving out every job we had seen before. The three draws are in `results/city/jobs.json`, `jobs2.json` and `jobs3.json`, with the address and the SHA-1 of every file. A job was passed over when its measurement book, bill or rate list was missing.

From each job we took the measurement book, the bill and the rate list. Bank papers and site photographs were not taken. One job of the first draw had a photograph of a cheque among its papers. We removed it before anything was read, and the list no longer contains it, so a repeated run does not fetch it.

Some files in the archive are one empty white sheet that the city uploads in place of a missing paper. The same empty sheet therefore occurs in more than one job. It carries no text, and no other file is shared between practice and test jobs.

**Answer keys.** An AI assistant typed the figures from the page pictures twice, without seeing what Milaan had read. Where the two versions differed, the picture was looked at a third time. A key was sealed with a hash before its test was scored. The keys are in `results/city/keys/`. They were not typed by people, and this is the main reservation about these tests.

**Personal details.** The saved readings in `results/city/saved/` hold every figure as it was read. Names of people, firms and streets were replaced by other letters of the same length, and so were telephone, tax and account numbers. `results/city/mask.py` describes the rule. The replacement also changes some words that are not names, so a few links between papers are lost. The counts we publish are the counts of these masked readings, so that anyone can repeat them.

**Page pictures.** The pictures are not part of this repository. `samples/fetch.py` gets the sample file from the city's server, which mostly answers only inside India. The website and the paper show some pages of that file, with names, signatures, telephone numbers and addresses covered, and with credit to the city.

A finding on one of these bills means that two papers do not agree. It says nothing about the conduct of any person.

## Invented papers

The files in `demo/papers` are drawn by program. The people, firms and works in them do not exist. Their pen strokes come from NIST Special Database 19 and the UCI digits. They are used in the test suite and as a first example after installation.
