<div align="center">

<picture><source media="(prefers-color-scheme: dark)" srcset="docs/media/hero.dark.webp"><img src="docs/media/hero.light.webp" alt="Milaan. The same figures stand on four different papers, one stroke joins them, and they become the tally mark in the logo" width="100%"></picture>

## One lost dot. Ten times the bill.

BharatGen's Patram 1.5 reads print well. We taught it handwriting: **70.4 % of old handwritten numbers right before, 93.4 % after**.<br>Then we built the product that needs it. Milaan checks a bill against the papers behind it, before the money moves.<br>It runs on one 24 GB card in your own office, and all five models are open.

[![Video demo on YouTube](https://img.shields.io/badge/video_demo-YouTube-0f6146?logo=youtube)](https://www.youtube.com/watch?v=Pb4YsmCOKrM)
[![Read a page live](https://img.shields.io/badge/read_a_page-live-0f6146?logo=huggingface)](https://huggingface.co/spaces/AkashMnd/Milaan)
[![Model: fine-tuned from Patram 1.5](https://img.shields.io/badge/model-fine--tuned_from_Patram_1.5-0f6146?logo=huggingface)](https://huggingface.co/hitakshiA/Milaan-Reader-7B)
[![Handwritten numbers right: 93.4 %](https://img.shields.io/badge/handwritten_numbers-93.4_%25_right-0f6146)](docs/RESULTS.md)
[![Runs on one 24 GB card](https://img.shields.io/badge/runs_on-one_24_GB_card-0b3a2a?logo=nvidia)](docs/SETUP.md)
[![Licence: Apache 2.0](https://img.shields.io/badge/licence-Apache_2.0-0b3a2a)](LICENSE)

**[For the judges](#for-the-judges)** · [Everything we hand in](#everything-we-hand-in) · [How it works](#from-a-pile-of-photos-to-an-answer) · [The fine-tuning](#we-taught-patram-to-read-handwriting) · [When it stays quiet](#it-knows-when-to-stay-quiet) · [72 blind bills](#blind-tests-on-72-real-city-bills) · [Kinds of bill](#any-bill-that-has-papers-behind-it) · [Run it](#run-it)

<a href="https://www.youtube.com/watch?v=Pb4YsmCOKrM"><img src="docs/media/film.webp" alt="Milaan, video demo. Click to play on YouTube" width="560"></a>

</div>

---

## Our models on Hugging Face

<p align="center">
<a href="https://huggingface.co/hitakshiA/Milaan-Reader-7B"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/media/hf-reader.dark.png"><img src="docs/media/hf-reader.light.png" alt="BharatGen's Patram 1.5 as published reads 70.4 % of handwritten numbers right. Milaan Reader 7B, the same model fine-tuned by us, reads 93.4 %. Open it on Hugging Face" width="100%"></picture></a>
<a href="https://huggingface.co/hitakshiA/Milaan-Reader-7B-FP8"><img src="docs/media/hf-8bit.png" alt="The reader in 8 bits: 8.4 GiB of card memory, the fastest pages. Open it on Hugging Face" width="49%"></a> <a href="https://huggingface.co/hitakshiA/Milaan-Reader-7B-W4A16"><img src="docs/media/hf-4bit.png" alt="The reader in 4 bits: 5.6 GiB, so everything fits on a 24 GB card. Open it on Hugging Face" width="49%"></a>
<a href="https://huggingface.co/hitakshiA/Milaan-Reader-7B-LoRA"><img src="docs/media/hf-lora.png" alt="The LoRA: only what we taught it, to train on from here. Open it on Hugging Face" width="49%"></a> <a href="https://huggingface.co/hitakshiA/Milaan-Finder"><img src="docs/media/hf-finder.png" alt="Milaan Finder puts a box round every figure, tick and stamp. Open it on Hugging Face" width="49%"></a>
</p>

<p align="center"><a href="docs/RESULTS.md#2-which-copy-of-patram-reads-best"><img src="docs/media/exam.jpg" alt="The 575 test numbers, cut from old weather books, shown twice. Wrong readings are red: 170 with Patram 1.5 as published, 38 after our training. Decimal point wrong 74 and 13 times, gave up 52 times and once, wrong digit 44 and 24 times. On two collections that training never saw, 65.9 and 94.7 percent right" width="100%"></a></p>

## One easy example

<p align="center"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/media/lorry.dark.webp"><img src="docs/media/lorry.light.webp" alt="A transporter's bill says 16.250 tonnes. The handwritten lorry receipt says 14.250. Two tonnes at Rs 640 are too many, so Rs 1,280 is on hold" width="100%"></picture></p>

The transporter charges for 16.250 tonnes. The lorry receipt says 14.250. Milaan puts the two papers side by side and keeps Rs 1,280 back until somebody explains the difference. It does this for every line of the bill, also when the papers are handwritten and there are a hundred of them.

These are practice papers with three planted mistakes. [Try them yourself](demo/papers/freight).

## Everything we hand in

<table>
<tr><td nowrap><img src="docs/media/logo-huggingface.svg" alt="Hugging Face" width="20">&nbsp;<b>Fine&#8209;tuned&nbsp;models</b></td><td>Weights, two smaller copies, the LoRA and the finder, each with a model card, and the scripts that made them<br><a href="https://huggingface.co/hitakshiA/Milaan-Reader-7B">Reader&nbsp;7B</a> · <a href="https://huggingface.co/hitakshiA/Milaan-Reader-7B-FP8">8&nbsp;bits</a> · <a href="https://huggingface.co/hitakshiA/Milaan-Reader-7B-W4A16">4&nbsp;bits</a> · <a href="https://huggingface.co/hitakshiA/Milaan-Reader-7B-LoRA">LoRA</a> · <a href="https://huggingface.co/hitakshiA/Milaan-Finder">Finder</a> · <a href="training">training&nbsp;code</a></td></tr>
<tr><td nowrap><b>Video demo</b></td><td>One day with Milaan, from a pile of papers to the answer, and how we trained Patram for it<br><a href="https://www.youtube.com/watch?v=Pb4YsmCOKrM">Watch&nbsp;it&nbsp;on&nbsp;YouTube</a></td></tr>
<tr><td nowrap><img src="docs/media/logo-huggingface.svg" alt="Hugging Face" width="20">&nbsp;<b>Live&nbsp;demo</b></td><td>Your own page, read by our Patram on a graphics card while you watch<br><a href="https://huggingface.co/spaces/AkashMnd/Milaan">Hugging&nbsp;Face&nbsp;Space</a></td></tr>
<tr><td nowrap><b>Guided&nbsp;walk</b></td><td>The whole product with a real bill of 43 pages, in the browser, nothing to install<br><a href="https://milanpatram.vercel.app">milanpatram.vercel.app</a></td></tr>
<tr><td nowrap><b>The&nbsp;product</b></td><td>This repository: installed with one command, with accounts, a review desk and an API<br><a href="#run-it">Run it</a> · <a href="docs/SETUP.md">Setup</a> · <a href="docs/USAGE.md">Using it</a> · <a href="docs/API.md">API</a></td></tr>
<tr><td nowrap><b>Write&#8209;up</b></td><td>Two pages: the problem, the method, the results and what comes next<br><a href="docs/milaan-paper.pdf">PDF,&nbsp;2&nbsp;pages</a></td></tr>
<tr><td nowrap><b>Evaluation</b></td><td>Six public sets, 72 city bills drawn by lot and a school's bill. One command counts every number again<br><a href="docs/RESULTS.md">Results</a> · <a href="#count-our-numbers-again">count them again</a></td></tr>
<tr><td nowrap><b>Speed&nbsp;and&nbsp;cost</b></td><td>Pages a minute, answer times, rupees per 1,000 pages, and what 8 and 4 bits change<br><a href="docs/RESULTS.md#6-speed-and-cost">Results 6</a></td></tr>
<tr><td nowrap><b>Papers&nbsp;to&nbsp;try</b></td><td>A lorry bill and a building bill with planted mistakes, and a school's real bill with personal details covered<br><a href="demo/papers/freight">Lorry bill</a> · <a href="demo/STORY.md">building bill</a> · <a href="samples/school-bill">school's bill</a></td></tr>
<tr><td nowrap><b>Data&nbsp;and&nbsp;licences</b></td><td>Every source, and what was kept out of the training<br><a href="docs/DATA.md">Data</a> · <a href="NOTICE">Notice</a></td></tr>
</table>

The accounts hitakshiA and AkashMnd on Hugging Face and the site milanpatram.vercel.app belong to one team.

---

## At a glance

<table>
<tr>
<td width="50%" valign="top">

### Read a page of your own

<a href="https://huggingface.co/spaces/AkashMnd/Milaan"><img src="docs/media/cover-live.png" alt="Open the live page: give it a page, and our fine-tuned Patram reads it" width="100%"></a>

Bring a photo of a handwritten table, or take one of ours. You see where Milaan looks, what it reads and what it refuses to believe.

</td>
<td width="50%" valign="top">

### Walk through a real bill

<a href="https://milanpatram.vercel.app"><img src="docs/media/cover-walk.png" alt="Open the walk through one recorded bill, 43 real pages of a school" width="100%"></a>

The whole product with one school's papers in it, recorded, so it opens without a graphics card. A guide takes you round.

</td>
</tr>
</table>

| Measured on | The usual way | With Milaan |
|---|---|---|
| 575 numbers from an open archive of old handwritten weather books, on pages kept out of training | 70.4 % right with Patram 1.5 as released | **93.4 %** with our fine-tuning |
| 132 of them, from two collections that training never saw | 65.9 % | **94.7 %** |
| 1,433 numbers accepted without a person on 200 public shop receipts (CORD) | 14 wrong when Patram's own certainty picks them | **4** wrong when Milaan picks them |
| A question to 210 pages of a public benchmark (OHR-Bench), right page first | 70.1 % when Tesseract reads the pages | **87.3 %** when our Patram reads them |
| Memory of a graphics card for the reader | 14.5 GiB | **5.6 GiB** in 4 bits, with the same 93.4 % on handwritten numbers |

Everything runs on your own machine, so no page leaves the building. The numbers can be [counted again with one command](#count-our-numbers-again), and the [two-page write-up](docs/milaan-paper.pdf) has the method.

---

## What people in this work say

This is how others describe the job today. Every quote links to its source.

| The job today | What Milaan does |
|---|---|
| *"Is it an 8? Is it a three? Is it a 6 and 9? And you can hardly tell what the numbers are..."*<br>A pavement engineer at a US state transport department about load tickets, in a [study of the University of Texas at Arlington, 2022](https://repository.lsu.edu/cgi/viewcontent.cgi?article=1136&context=transet_pubs) | The sum on the page shows if it was an 8 or a 3. If nothing proves it, Milaan asks |
| *"... I have to decipher chicken scratch and put it into excel in hopes its right..."*<br>Somebody who types in signed truck tickets. Chicken scratch is handwriting nobody can read. [Reddit, 2024](https://www.reddit.com/r/Construction/comments/1e030ya/truck_tickets_are_stupid_rant/) | Our Patram learned handwriting. It reads the ticket, and the Excel file is ready |
| *"I used to just trust the invoices until one time we randomly checked and found we were being billed for shipments that never even went out."*<br>Somebody who pays parcel carriers. [Reddit, 2025](https://www.reddit.com/r/logistics/comments/1mtzjcl/comment/n9f9mhn/) | Every trip on a bill needs its receipt. If the receipt is missing, the line does not pass |
| *"Staff processing / preparing bill does not have time, capacity to read and interpret bulky tender and other documents."*<br>A pre-audit note of the [Gujarat Water Supply and Sewerage Board](https://watersupply.gujarat.gov.in/web/public/content/website.dynamic.content/1091/file/RA%20&%20Final%20Bill%20Process.pdf), undated, page 5 | It reads every page. Each number opens at its place on the paper |
| *"If you have 100 invoices, you can visually look at it and tick that, but if you have one lakh invoices, you can't do that."*<br>Navin Kumar, then chairman of India's GST Network, in [Business Today, 2017](https://www.businesstoday.in/opinion/interviews/story/we-were-working-against-a-moving-target-all-the-time-says-gst-network-chairman-navin-kumar-75549-2017-06-22) | It checks every line of every bill and points to the ones that need a person |
| "... दस लाख की इंट्री में अगर एक शून्य बढ़कर गलती से एक करोड़ हो गया तो फिर उसे सुधारने का कोई मौका नहीं होता।"<br>If one extra zero turns ten lakh into one crore by mistake, there is no chance to correct it. Tax lawyers in Azamgarh about GST returns, as reported by [Hindustan, 2025](https://www.livehindustan.com/uttar-pradesh/azamgarh/story-gst-complexity-traders-struggle-with-regulations-and-penalties-201741124001091.html) | A number ten times too big does not fit its own sum. Milaan stops it before the money goes |

---

## The hardest papers we know

We began with public works, because their proof is a book written by hand. An engineer stands on a building site with a tape and that book. They measure a row of windows, write the sizes down by hand, work out the area and turn the page. Months later a typed bill arrives, and somebody in an office has to answer three dull and expensive questions about every line of it. Was this measured? Is this the price we agreed? Is the sum right?

<p align="center"><img src="docs/media/line.gif" alt="One line of a real bill. Its quantity goes to the measurement book, its rate to the agreement, its amount to a calculation, and all three agree" width="100%"></p>

The answers are spread over a measurement book, an agreement, invoices and lab reports, and in practice there is time to look up a few lines. The rest gets a tick. What slips through is found years later: in 30 building works in Madhya Pradesh, India's national auditor counted Rs 2.55 crore paid too much, for work measured twice, quantities added without a measurement, wrong items and mistakes in the arithmetic ([Report 2 of 2025, page 120](https://cag.gov.in/uploads/download_audit_report/2025/Report-no.-02-MP-English-CAR---17.06.2025--signed-069243efdd322f6.94453088.pdf#page=154); the state disputes part of it).

Milaan looks for the same mistakes while the money is still in the account.

### Four small slips, and what they look like on paper

<table>
<tr>
<td width="50%" valign="top">
<img src="docs/media/catch-sum.gif" alt="A row reads 12.00 by 0.60 by 0.90 and gives 8.48 with a red tick. Worked out again it is 6.48" width="100%">

**Multiplied wrong, ticked anyway.** The red tick says that somebody looked. Milaan multiplies every row again.
</td>
<td width="50%" valign="top">
<img src="docs/media/catch-twice.gif" alt="Pipe 6897 is written on two pages of the book. Only one pipe exists" width="100%">

**One pipe, two pages.** Every pipe carries a number. This one was laid once and written down twice.
</td>
</tr>
<tr>
<td width="50%" valign="top">
<img src="docs/media/catch-carry.gif" alt="Page 41 ends with 148.36 and page 42 begins with 184.36, which adds 36.00 that nobody measured" width="100%">

**A total that grew overnight.** Two digits changed places between the foot of one page and the top of the next.
</td>
<td width="50%" valign="top">
<img src="docs/media/catch-count.gif" alt="Forty pipes on the invoice, forty-three in the measurement book" width="100%">

**More pipes than anybody bought.** The last three exist only in ink.
</td>
</tr>
</table>

These four come from a practice bill, with [the mistakes planted on purpose](demo/STORY.md). The rules that look for them are four of the 28 [rules for public works](milaan/rules/construction). Each rule names the papers it needs.

---

## From a pile of photos to an answer

<p align="center"><img src="docs/media/how.png" alt="The way of a bill: the pile of papers, straightening and finding the figures, Patram reading each figure, sums that prove them, rules that compare the papers, and three outcomes: backed by the papers, on hold, needs a person" width="100%"></p>

Patram does the reading, and code does the arithmetic. No model decides about money anywhere in this picture, and in the end neither does Milaan: it says what the papers show, and a person decides.

<p align="center"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/media/stack.dark.png"><img src="docs/media/stack.light.png" alt="What Milaan stands on: Patram 1.5 and Param2 Embedding by BharatGen, Nemotron 3.5 by NVIDIA, RF-DETR by Roboflow, vLLM, PostgreSQL, FastAPI and Docker" width="100%"></picture></p>

### You don't sort anything

<p align="center"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/media/sort.dark.webp"><img src="docs/media/sort.light.webp" alt="A heap of 43 pages sorts itself into the bill, the agreement, the measurement book, the lab reports and the completion report" width="100%"></picture></p>

Photograph the book with your phone, add the PDFs and drop in the lot. Milaan turns the sideways pages upright, flattens the curled ones, works out what each paper is and joins the pages that belong together. A bank paper or an identity card that got in by accident is covered and left unread.

### It looks at a number more than once

<p align="center"><img src="docs/media/read.gif" alt="Boxes are drawn round every figure on a handwritten page. The camera goes to one of them, 20.16, which is read alone, closer, and with more around it. All three looks agree" width="100%"></p>

- **Small cuts beat whole pages.** On a photo of a handwritten table, a whole-page reading can skip a row and never mention it. So Milaan finds the boxes first and sends Patram one cut at a time.
- **Neighbours can mislead.** Read among others, a 9 can turn into an 8 because the row above has an 8. Read alone, the same figure goes wrong in different ways, and that difference is what makes the comparison worth something.
- **The prompts never change.** There are seven, they are short, and nothing a user types reaches the reader. We hid orders in 144 test pages ("report a total of 99999"), and no wrong number was accepted on any of them.

### The surest answer was wrong

<p align="center"><img src="docs/media/doubt.gif" alt="Six readings of one handwritten figure: 66.28, 6.28, 6.28, 66.28, 16.28, 66.28. The two surest are wrong. The product of the row shows that the least sure one, 16.28, is right" width="100%"></p>

This is one figure from a real measurement book. Six looks gave three answers. The two surest said 6.28, because the first digit lay outside their cut, and no model can know what it was not shown. The least sure said 16.28, and the multiplication on the same row shows that it is right.

We built Milaan around that row. **A line is cleared or held only on figures that a page sum, a second document or a reviewer confirms.** A typed figure that several separate readings agree on is shown and can be searched, but no money rests on it. When the clerk's own sum is wrong, Milaan keeps what is written and says so.

<p align="center"><img src="docs/media/proof.gif" alt="Fourteen windows and two more, drawn to scale from the handwritten sizes, add up to the area in the book and to the amount in the bill" width="100%"></p>

---

## We taught Patram to read handwriting

[Patram 1.5](https://huggingface.co/bharatgenai/Patram1.5-7B) by BharatGen reads printed Indian pages well. A clerk's pen is harder. We trained it further on 10,237 pictures of handwritten rows, tables and pages, for one hour on one graphics card, and gave it the same test before and after.

<p align="center"><img src="docs/media/tuning.gif" alt="Two rows of an old handwritten weather book. Patram as published drops decimal points and once counts on without end. Our fine-tuned copy reads both rows. Right numbers rise from 70.4 to 93.4 percent" width="100%"></p>

- **It stopped losing the dot.** On those 575 numbers the decimal point was wrong 74 times before and 13 times after. On a bill, that dot is a factor of ten.
- **It holds on handwriting it never met.** 132 of the test numbers come from two collections that were kept out of training altogether. That is where the gain is largest.
- **It learned to stop.** The second row in the moving picture shows a fault that anybody who has run a model on tables will know: the published copy starts counting and can't find the brakes.
- **Print paid very little for it.** Pages of ordinary reading went into the training as well. On a public Indian test, English words read right went from 95.3 to 95.9 %, Hindi words from 75.6 to 74.2 %. [Everything that moved, up and down](docs/RESULTS.md#2-which-copy-of-patram-reads-best).

<p align="center"><a href="training"><img src="docs/media/training.jpg" alt="One hour of handwriting school. 10,237 pictures of numbers, tables and whole pages, 3,000 steps of LoRA training with rank 32, 60 minutes on one RTX PRO 6000, 1.1 percent of the model trained. Three training pages and the loss curve. Quantities read right on a real site book after each of four runs: 66.3, 73.3, 79.1, 80.1 and 80.8 percent" width="100%"></a></p>

All of it is public, with a model card for each, and [`training`](training) holds the scripts and what we learned from each of the four runs:

| Model | Card memory | Take it for |
|---|---|---|
| [Milaan Reader 7B](https://huggingface.co/hitakshiA/Milaan-Reader-7B) | 14.5 GiB | the full weights, from 40 GB |
| [Milaan Reader 7B, 8 bits](https://huggingface.co/hitakshiA/Milaan-Reader-7B-FP8) | 8.4 GiB | the fastest pages |
| [Milaan Reader 7B, 4 bits](https://huggingface.co/hitakshiA/Milaan-Reader-7B-W4A16) | 5.6 GiB | the whole product on a 24 GB card |
| [The LoRA](https://huggingface.co/hitakshiA/Milaan-Reader-7B-LoRA) | with Patram 1.5 | training on from here |
| [Milaan Finder](https://huggingface.co/hitakshiA/Milaan-Finder) | small | rows, figures, ticks, stamps and signatures on a photo |

<p align="center"><img src="docs/media/sizes.gif" alt="The reader is pressed from 14.5 to 8.4 to 5.6 GiB while 93.4 percent of handwritten numbers stay right in all three sizes, and everything else fits beside it on one 24 GB card" width="100%"></p>

---

## When the papers disagree

<p align="center"><img src="docs/media/hold.gif" alt="The bill counts square metres, the agreement prices cubic metres. A square does not become a cube, and the line is stamped: on hold" width="100%"></p>

The rate is the agreed one and the multiplication is right. The bill still doesn't work, because one paper counts squares and the other prices cubes. This is a line of the real school bill. Milaan holds the line and shows both words on both pages, so nobody has to take its word for it.

### One question at a time, the most useful one first

<p align="center"><img src="docs/media/review.gif" alt="The review screen: a cut of handwriting with a ring, one question beside it, an answer typed and saved" width="100%"></p>

What Milaan can't prove, it asks. You see the cut from the page, type what you read and press Enter. The questions that free the most money come first, your answer counts as proof with your name beside it, and "I can't read it" is an answer too.

### What you can send, print and carry

<p align="center"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/media/outputs.dark.webp"><img src="docs/media/outputs.light.webp" alt="Four things come out: a letter to whoever sent the bill, an Excel file with live sums, a list of measurements to check at the site, and a sealed record of every step" width="100%"></picture></p>

The letter lists what is held and what would settle it. The Excel file has working formulas, for the colleague who trusts only Excel. The site list picks the measurements worth climbing a scaffold for. The record chains every step to the one before, so that a later change shows.

---

## Ask the pile

<p align="center"><img src="docs/media/ask.gif" alt="The same question about the rate of the tile floor in eight languages. Each time the same page lights up, and the answer is read from it" width="100%"></p>

Ask in English, Hindi, Marathi, Bengali, Tamil, Telugu, Gujarati, Kannada, Malayalam, Punjabi, Urdu, Odia, Assamese or Nepali. You get the passage with its page, or "not found". Totals are added up by code, never by a model. Half of the answers come within 0.09 seconds, since the reading was done when the papers arrived.

**How a page is written down decides whether it is found.** On the same 210 pages, with the same search, the format in which Patram writes a page moved the result by up to 17 points. Markdown comes within 1.4 points of text typed by people. JSON, which many would try first, falls 17 points behind it. [The whole comparison](docs/RESULTS.md#5-finding-a-page).

---

## It knows when to stay quiet

<p align="center"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/media/tradeoff.dark.webp"><img src="docs/media/tradeoff.light.webp" alt="Share of figures accepted against the share of wrong ones among them. Accepting on a proof or on agreement stays lowest: 78 of 100 accepted, 4 wrong among those 1,433" width="100%"></picture></p>

A reader that is right most of the time is of little use to an accounts office, because nobody knows which times. So we measured how much Milaan accepts by itself, and how often that is wrong. The test is 200 public shop receipts that it had never seen, with the threshold set beforehand on 800 others. Of 1,433 accepted figures, 4 were wrong. If you take as many by the model's own certainty, 14 are wrong.

<p align="center"><img src="docs/media/damage.gif" alt="A page of an invented measurement book, scanned too small, blurred, photocopied, folded, stained, faded and stamped over, each at three strengths. The count of wrong figures accepted stays at zero" width="100%"></p>

Then we took twelve invented pages and ruined them in seven ways at three strengths. We also wrote false orders into them, printed, by hand, in tiny letters and in Hindi, on 144 pages in all. Milaan read less and asked more. It accepted no wrong figure on any of them. [All the settings](docs/RESULTS.md#4-knowing-when-not-to-answer).

---

## Blind tests on 72 real city bills

<p align="center"><img src="docs/media/draw.gif" alt="9,100 public works as small marks. Seventy-two of them are drawn by lot and become the test. The answers were written down first" width="100%"></p>

How does Milaan do on papers that nobody prepared for it? We drew 72 bills by lot from more than 9,100 public works in Bengaluru, had the answers typed before anybody saw what Milaan reads, froze the code, fixed the pass mark in advance, and scored each of the three rounds once. The typed answers are checked by the papers' own sums: 1,250 of their 1,275 multiplications come out. The results:

- **Proof beats certainty.** Milaan accepted 1,741 figures of the answer keys in the three rounds, and 39 of them were wrong. If you take as many by the model's own certainty, 74 are wrong. If you ask the model only once for each figure, 120.
- **The digits are read well.** In a random sample of accepted figures, the number itself was right in 346 of 355 readable places. None of the 40 errors counted in the third round was a misread digit. Most were right numbers under a wrong heading.
- **The holds it makes today are supported.** Milaan makes two holds on these 72 bills, and the papers support both. One is a road item agreed per square metre and billed per cubic metre: Rs 7,97,035.
- **Money is not cleared on a guess.** Where the proof is missing from the file, Milaan asks for it and says where to look.

The pass mark was strict: at most 1 % wrong figures and not one unsupported hold. The second round met the first half with 3 wrong figures of 381. Every round showed us what to repair. After the repairs, 7 of 1,258 accepted figures were wrong on the bills of the first round and 15 of 602 on those of the third. For new bills, go by the blind scores, which also count the figures beside the answer keys:

| | |
|---|---|
| First blind test, 40 city bills | 58.5 % of the figures read right, 37.7 % accepted without a person, 47 of 958 accepted figures wrong |
| Second blind test, 12 city bills, after repairs | 78.2 % read right, 45.8 % accepted, 3 of 381 wrong |
| Third blind test, 20 city bills, two copies of Patram | 59.7 % read right, 46.6 % accepted, 40 of 612 wrong or under a wrong heading |
| Random sample of 360 accepted figures from the other pages of these bills | 18 wrong or under a wrong heading, which is 8.4, 1.7 and 5.1 % in the three tests |

---

## Any bill that has papers behind it

<p align="center"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/media/packs.dark.png"><img src="docs/media/packs.light.png" alt="Four kinds of bill stand on one engine. Transport: each load against its lorry receipt and rate. Public works: each item against the site book and the rate. Shop receipts: every total against its own lines. Your bills: add the rules, keep the engine. The engine underneath reads, proves, asks, finds and records" width="100%"></picture></p>

Only the top layer knows a trade. Reading, sums, questions, search and the record are the same for every bill.

| Kind of bill | What it is checked against | What we have run |
|---|---|---|
| [Transport](milaan/rules/freight) | lorry receipts and the rate contract | a practice bill of seven trips: 110 of 113 numbers read right, none accepted wrongly, all three planted mistakes found once a person had read three unclear spots |
| [Public works](milaan/rules/construction) | the measurement book, the agreement, invoices, lab reports and the bill before | 72 real city bills and a school's bill, 28 rules |
| Shop receipts | their own sums | 200 public receipts: 1,433 numbers accepted, 4 wrong |
| Yours | the papers that prove it: an order, a delivery note, a job card, a timesheet | [how to add a kind of bill](docs/DEVELOPMENT.md#a-new-kind-of-bill) |

---

## Run it

### Have a look, on any laptop

You need [uv](https://docs.astral.sh/uv/getting-started/installation) and [Node 22 or newer](https://nodejs.org), and no graphics card.

```bash
git clone https://github.com/hitakshiA/milaan
cd milaan && ./milaan.sh try
```

This opens `http://localhost:8080` with sample bills. Patram's readings are saved ones; proofs, rules, review questions, search and the Excel export run live on your machine.

### Install it for good

On Linux with Docker and one NVIDIA card with 24 GB or more, in the same folder:

```bash
./milaan.sh setup
```

<p align="center"><img src="docs/media/setup.gif" alt="One command, five steps, and the address where Milaan runs" width="100%"></p>

Setup looks at the machine, asks a few questions, downloads the models, verifies every file and starts Milaan. You need no Hugging Face account for it. With prebuilt images and a fast link it took under three minutes on a rented 24 GB machine; the first run takes longer, for Docker images and 12 to 22 GB of models. Afterwards `./milaan.sh status`, `backup`, `restore` and `update` do what they say, and *Install* in the address bar gives Milaan a window of its own.

### Papers to try it with

Press *New bill* and drop in all files of one set together. With papers of your own, put the pages of the bill in one PDF, so that they stay together.

| Files | What they are |
|---|---|
| [`demo/papers/freight`](demo/papers/freight) | A transporter's practice bill of seven trips, with its lorry receipts and rate contract. Choose *Transport bill* when you make the new bill. Three mistakes are planted: a weight, a rate and a receipt billed twice |
| [`samples/school-bill`](samples/school-bill) | A real bill of the city of Bengaluru for a school, 43 pages in 11 files, most of them handwritten sheets of the measurement book photographed with a phone. Names, signatures, telephone numbers and addresses are covered |
| [`demo/papers/construction`](demo/papers/construction) and [`demo/papers/measurement_book`](demo/papers/measurement_book) | The practice bill for a storm water drain and a water main, with the planted mistakes from above. [demo/STORY.md](demo/STORY.md) lists them, so you can see which ones Milaan finds |

For a bill of your own, add the papers behind it, for a lorry bill the lorry receipts and the rate contract, for building work the measurement book and the agreement or rate list. Milaan compares the bill with them. Please cover personal details first, and leave out bank papers and identity cards.

> **Status:** version 0.9. By default Milaan only shows what it would clear, and a reviewer decides every line. An administrator can later let small lines clear by themselves, up to a limit that starts at zero. Use it beside your usual check.

---

## For the judges

Milaan is an entry in Track 4. The answers to Tracks 3 and 2 are parts of the same product.

| Asked for | Answer | Where |
|---|---|---|
| **Track 4.** A working product for a real group of people | For accounts staff who have to pass a bill, and for whoever sent it. Installed with one command, with accounts and roles, a review desk, an Excel file, a letter and an API | [Setup](docs/SETUP.md), [using it](docs/USAGE.md) |
| At least 30 documents of the target type, with accuracy per field | 72 city bills drawn by lot and a school bill of 43 pages. Accuracy for every field on 137 pages with an answer key, and a random sample from the others | [Results 1 and 3](docs/RESULTS.md#1-city-bills) |
| Speed, cost and quantisation on a stated card | 7.6 pages a minute on an RTX PRO 6000 and 0.9 on an L4, half of the questions answered within 0.09 seconds, Rs 1,121 to 2,096 per 1,000 pages at list prices in Mumbai, three sizes of the reader compared | [Results 6](docs/RESULTS.md#6-speed-and-cost) |
| **Track 3.** Every answer accepted, sent to a person or withheld | A sum or a second paper has to prove a figure, or separate readings have to agree. Otherwise it becomes a question beside its crop, or the answer is "not found" | [`milaan/solve`](milaan/solve), [how it works](docs/ARCHITECTURE.md#proving-a-figure) |
| Accuracy on the accepted answers against the share sent to a person | Five ways to decide on the same receipts, from 42.7 to 89.5 % accepted | [Results 4](docs/RESULTS.md#4-knowing-when-not-to-answer) |
| A stress test | Blur, folds, stains, fading and photocopying in 21 settings and hidden instructions on 144 pages: no wrong figure accepted | [Results 4](docs/RESULTS.md#4-knowing-when-not-to-answer) |
| **Track 2.** Answers that cite the page | Ask in fourteen languages, get the passage with its page. Totals are added up by code | [`milaan/find`](milaan/find), [how it works](docs/ARCHITECTURE.md#asking-the-file) |
| A finding about reading before searching | The format in which Patram writes a page moves the result by up to 17 points on the same pages | [Results 5](docs/RESULTS.md#5-finding-a-page) |

| Judged on | What to look at |
|---|---|
| Evaluation | Six public sets (UoS Data Rescue, CORD, OHR-Bench, Belebele, Sarvam Indic OCR Bench, Hindi business papers) and 72 city bills drawn by lot, tested blind in three rounds with the pass mark set in advance. [All results](docs/RESULTS.md) |
| Results | `results/reproduce.sh` recounts them from the saved readings, and the [live page](https://huggingface.co/spaces/AkashMnd/Milaan) reads any paper you bring |
| Use of Patram 1.5 | [Our own fine-tuning](https://huggingface.co/hitakshiA/Milaan-Reader-7B) with weights, LoRA, 8-bit and 4-bit copies and [the training code](training), seven fixed prompts that read a figure alone, in its row and on its page, and a way round each of the three limits its authors name (below) |
| Problem | Bills are paid before anybody has time to compare them with their papers. In public works the national auditor finds the mistakes years later. [The people who do this work say it too](#what-people-in-this-work-say) |
| Demo and documents | [The video demo](https://www.youtube.com/watch?v=Pb4YsmCOKrM), [everything we hand in](#everything-we-hand-in), and the [guides](#read-more) |

**The three limits that the authors of Patram 1.5 name, and our way round each:**

| Limit | Way round | What it brings |
|---|---|---|
| English, and English mixed with another language | BharatGen's [Param2 Embedding](https://huggingface.co/bharatgenai/Param2-Embedding-1.4B) searches beside a second model; the reader learned digits in Devanagari | For questions in Kannada about English passages of a public set, Param2 finds the right one 84 times in 100 and our first model 28 times; Devanagari digits are 71 % right instead of 65 % |
| 32,768 tokens, so long files don't fit | every page is read by itself, then pages are sorted into papers and joined by item, invoice and page numbers | up to 1,000 pages in one file and any number of files in a bill; search was tested on 8,561 pages |
| 20 GB and more of card memory | our copies in 8 and 4 bits, [on Hugging Face](https://huggingface.co/hitakshiA) | 5.6 instead of 14.5 GiB for the reader; everything on one 24 GB card |

<details>
<summary><b>More numbers</b>: whole piles of receipts, page search, the school bill, speed, cost</summary>

| | |
|---|---|
| A pile of 20 shop receipts with every total right, if the person who answers the open ones is always right | 200 receipts kept aside: 100 % of the piles with Milaan, 42 % by one reading. 800 practice receipts: 93 % and 34 % |
| Finding the right page among 210 / 8,561 pages of a public benchmark | 87 % / 75 % first, 98 % / 82 % among the first five |
| One school bill, 43 pages, mostly handwritten (we built with it) | 526 of 569 figures read right, 456 accepted, 7 of 592 accepted figures wrong or under a wrong heading; 22 % of the money clears without a person |
| Speed | 7.9 s a page on a card with 96 GB, 69 s on one with 24 GB |
| Cost for an office with 100 bills a month | Rs 1.72 a page on a rented 96 GB card that runs only while it reads, Rs 2.56 on a 24 GB card, Rs 6.13 if the smaller card stays on in office hours |

</details>

### Count our numbers again

```bash
results/reproduce.sh
```

It needs [uv](https://docs.astral.sh/uv/getting-started/installation), no graphics card and no installed Milaan. In about 15 minutes on 16 processor cores (`quick` takes about 5 and leaves out the city bills) it rebuilds every test bill from the saved readings, compares each count with [results/numbers.json](results/numbers.json), and then reads this page, `docs/RESULTS.md`, the paper and the website to see whether their sentences say the same. On an installed system, `./milaan.sh measure` reads the public test sets again with Patram itself, and `./milaan.sh measure city` the city bills as well.

---

## What stays with you

- **The look at the site.** Milaan checks papers. Whether the wall stands is for somebody with boots to find out, and the site list says where to look first.
- **The last word.** Milaan never pays anybody. What the papers can't prove becomes a question, and most of the money on a real bill waits for those answers. On the school bill, 53 answers simulated from the key raise the cleared share from 22 to 52 %.
- **The rules of your trade.** A new kind of bill needs its own rules. The engine stays, and [the guide](docs/DEVELOPMENT.md#a-new-kind-of-bill) shows how to add them.
- **The way in.** Papers come in through the browser, a watched folder or the API. E-mail intake, single sign-on, a phone app and links to accounting programs come later.

## Read more

| Guide | For |
|---|---|
| [Setup](docs/SETUP.md) | what the machine needs, which size of the reader |
| [Using it](docs/USAGE.md) | from the first bill to the letter |
| [Administration](docs/ADMINISTRATION.md) | people, https, backups, updates |
| [Settings](docs/CONFIGURATION.md) and [troubleshooting](docs/TROUBLESHOOTING.md) | when something should be different, or is |
| [How it works](docs/ARCHITECTURE.md) and [the API](docs/API.md) | for developers |
| [Results](docs/RESULTS.md) and [the two-page write-up](docs/milaan-paper.pdf) | every test, with its method |
| [Data and licences](docs/DATA.md) | every source, and what was kept out of training |
| [Timing your own bills](docs/TRIAL.md) | a one-page plan for a trial in an office |

<details>
<summary><b>Where things are in this repository</b></summary>

| Folder | What |
|---|---|
| `milaan/reader` | picture to readings: straighten, cut, ask Patram |
| `milaan/build`, `milaan/solve` | readings to papers, rows and proved figures |
| `milaan/rules` | the checks, one folder for each kind of bill |
| `milaan/find` | search and questions |
| `milaan/jobs`, `milaan/store`, `milaan/api.py` | durable jobs, database, server |
| `helpers` | the small models beside Patram |
| `training` | how the reader and the finder were made |
| `web` | the screens |
| `samples`, `demo` | sample files, with an answer key for the invented ones |
| `deploy` | images, model list, AWS |
| `tests`, `results` | tests, scores and the scripts that make the tables |

</details>

To report a bug or a misread page, [open an issue](.github/ISSUE_TEMPLATE) after covering personal names and numbers. [CONTRIBUTING.md](CONTRIBUTING.md) and [docs/DEVELOPMENT.md](docs/DEVELOPMENT.md) are for those who want to help, [SECURITY.md](SECURITY.md) for security reports.

## Licence and credits

Apache 2.0, see [LICENSE](LICENSE) and [NOTICE](NOTICE). UI parts in `web/src/kit` carry their own licences. "Milaan reader" is fine-tuned from BharatGen Patram 1.5 7B, and BharatGen does not endorse this product. The BharatGen logo is shown courtesy of BharatGen; this and the other logos belong to their owners and only name whose work is used.

The moving picture at the top shows practice papers that we made. The others come from Milaan's own readings and from real pages. The school's papers belong to the Bruhat Bengaluru Mahanagara Palike and are shown with personal details covered, the weather book comes from [UoS Data Rescue](https://zenodo.org/records/15730546) (Singh and Middleton, CC BY 4.0), and the lorry and small objects such as the stamp and the tape were made with an image generator. [What each picture shows](docs/media/NOTE.md).

<div align="center">

*Milaan* (मिलान) is what a clerk calls it when two papers are held side by side to see whether they agree.

</div>
