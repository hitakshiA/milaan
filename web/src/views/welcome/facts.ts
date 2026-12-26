/** accepted: of the figures in the answer key. all: every accepted figure on the same pages, also those the key does not hold. wrong: of all, a right figure under a wrong heading included. */
export interface Test { name: string; what: string; figures: number; accepted: number; all: number; wrong: number }
export const TESTS: Test[] = [
  { name: "One school bill, 43 pages", what: "Measurement book, bill and price list of one school. Used to build Milaan, so not a blind test.", figures: 569, accepted: 456, all: 592, wrong: 7 },
  { name: "200 shop receipts", what: "Public receipts (CORD v2) the reader had never seen, scored once.", figures: 1832, accepted: 1433, all: 1433, wrong: 4 },
  { name: "40 city bills, first blind test", what: "Drawn at random from 9,119 public job files, read with frozen code and scored once. Its faults were repaired before the next test.", figures: 2263, accepted: 854, all: 958, wrong: 47 },
  { name: "12 new city bills, second blind test", what: "Drawn the same way after repairs; code frozen, scored once.", figures: 685, accepted: 314, all: 381, wrong: 3 },
  { name: "20 more city bills, third blind test", what: "Read by released and tuned Patram. None of the 40 errors is a misread digit; most are right numbers in the wrong column.", figures: 1229, accepted: 573, all: 612, wrong: 40 },
  { name: "14 loose book pages", what: "Poor handwriting, with no bill beside them. Read again after repairs, so not a blind test.", figures: 398, accepted: 166, all: 166, wrong: 0 },
];

/** A file is right only if everything in it is. Share of groups of receipts with no mistake left. */
export const GROUPS = { sizes: [5, 10, 20, 50], plain: [77.4, 57.6, 33.8, 5.7], milaan: [97.9, 96.1, 92.7, 80.7] };

export const LEARNED: [string, string][] = [
  ["It knows which way is up", "Given four rotations of a page, it picked the right one 443 times out of 443."],
  ["It points even at blank spots", "Asked for a missing figure, it still returns a location, so Milaan reads that spot before trusting it."],
  ["It tells typed from handwritten", "A typed figure is shown as read when three reads agree. On the city bills of the last test 2 of 10 such figures were wrong, so no money rests on them. Handwriting never gets that shortcut."],
  ["Margins help small text", "Adding a wide white margin cuts errors on small blurred figures nearly in half: 22 mistakes in 143 fell to 12 to 14."],
  ["It mistakes a tick for 1", "We check pen marks on figures separately. Across 40 bills we checked 3,132 marks: 644 were figures and the rest were ticks and strokes."],
  ["Form prompts cut guessed answers", "Asked in a plain sentence for a missing value, it guessed a figure 42 times in 100. With a structured form prompt, only 6 times."],
  ["One row is as good as the page", "Asked for one row, it got 90 of 100 figures right, matching the whole page. One row takes half a second; the page takes 24."],
  ["More pages make worse answers", "From the right page it answered 56 of 100 questions. From three pages at once, 47. So Milaan shows you the place instead of writing an answer."],
  ["It ignores hidden instructions", "We hid a false total on 144 pages and it never appeared in an answer. 31 of the readings changed slightly in other places, so the sums still decide."],
];

export interface Tongue { name: string; own: string; print: number; nemotron: number; param2: number; asked: number }
/** print: share of signs read right on 20 clean printed pages. nemotron, param2: right passage first, of 900 questions. asked: right answers of 12 in the running product. */
export const TONGUES: Tongue[] = [
  { name: "English", own: "English", print: 100, nemotron: 95.2, param2: 92.9, asked: 12 }, { name: "Hindi", own: "हिन्दी", print: 99, nemotron: 90.3, param2: 85.6, asked: 12 }, { name: "Marathi", own: "मराठी", print: 98.2, nemotron: 71.1, param2: 87.3, asked: 12 },
  { name: "Nepali", own: "नेपाली", print: 98, nemotron: 79.8, param2: 86, asked: 10 }, { name: "Tamil", own: "தமிழ்", print: 93.4, nemotron: 83.7, param2: 81, asked: 12 }, { name: "Malayalam", own: "മലയാളം", print: 86.5, nemotron: 35.3, param2: 84.6, asked: 10 },
  { name: "Punjabi", own: "ਪੰਜਾਬੀ", print: 86.2, nemotron: 29.4, param2: 80.6, asked: 12 }, { name: "Bengali", own: "বাংলা", print: 86.1, nemotron: 88.6, param2: 85.1, asked: 12 }, { name: "Kannada", own: "ಕನ್ನಡ", print: 85, nemotron: 28.2, param2: 83.7, asked: 12 },
  { name: "Urdu", own: "اردو", print: 80.5, nemotron: 88.4, param2: 82.3, asked: 12 }, { name: "Assamese", own: "অসমীয়া", print: 77.4, nemotron: 69.4, param2: 82.7, asked: 12 }, { name: "Gujarati", own: "ગુજરાતી", print: 77.1, nemotron: 35.4, param2: 81.4, asked: 12 },
  { name: "Telugu", own: "తెలుగు", print: 66.6, nemotron: 85.2, param2: 83, asked: 12 }, { name: "Odia", own: "ଓଡ଼ିଆ", print: 41.9, nemotron: 5.6, param2: 83.8, asked: 12 },
];

/** The same 284 questions, right page first and among the first five. */
export const FORMS: { name: string; first: number; five: number; ours?: boolean }[] = [
  { name: "Markdown", first: 91.2, five: 97.5, ours: true }, { name: "HTML", first: 89.4, five: 97.2 }, { name: "Plain text", first: 88.7, five: 94 }, { name: "One-line page summary", first: 77.1, five: 91.9 }, { name: "JSON", first: 74.6, five: 75.4 },
  { name: "Tesseract instead of Patram", first: 70.1, five: 76.1 }, { name: "Clean text typed by people", first: 92.6, five: 97.5 },
];
/** The size of the large archive that was searched. */
export const BIG_PAGES = "8,561";
/** Among all 8,561 pages, on the plain text Patram read. Only the last two were counted to five. */
export const BIG: { name: string; first: number; five?: number }[] = [
  { name: "Keyword match", first: 61.6 }, { name: "Keywords and meaning mixed", first: 66.5 }, { name: "Meaning alone", first: 74.6 }, { name: "Both, then a second model re-reads the top hits", first: 78.5, five: 84.9 }, { name: "Same on human-typed text", first: 84.5, five: 90.8 },
];

/** What the competition's own page says about Patram 1.5, and what Milaan does about it. */
export const WAYS: { limit: string; from: string; to: string; what: string; how: string }[] = [
  { limit: "Made for English and mixed pages", from: "28", to: "84", what: "of 100 questions in Kannada find the right English passage", how: "BharatGen's Param2 Embedding searches with a second model. Our reader also learned Devanagari digits, rising from 65 to 71 in 100." },
  { limit: "32,768 tokens, so long files don't fit", from: "1", to: "8,561", what: "pages can be searched at once", how: "Every page is read by itself. Then the pages are sorted into papers and joined by item, invoice and page numbers." },
  { limit: "A graphics card of 20 GB or more", from: "14.5", to: "5.6", what: "GiB for the reader, with the same 93.4% on handwritten numbers", how: "We published 8-bit and 4-bit versions. The full system, including its three smaller models, runs on one 24 GB card." },
];
export const FOUND: [string, string][] = [
  ["48 of 50", "questions about sample papers opened the right page. On questions kept aside for the test, 45 of 48."],
  ["35 of 38", "questions whose answer is in no paper were refused. 20 of 21 in practice, 15 of 17 kept aside."],
  ["57 of 57", "questions about totals, counts and comparisons were understood, 35 of them kept aside for the test. Plain code adds up the checked figures; no model does sums."],
  ["99.2%", "of 1,016 handwritten pipe numbers are found, because every likely reading is searched. With the best reading only, 87.9% are."],
];

export const SPEED: { name: string; what: string; pages: number; rupees: number }[] = [
  { name: "16-bit on a 96 GB card", what: "Single page: 20.5 seconds. Accepted 453 of the 569 figures in the key, none wrong.", pages: 5.8, rupees: 892 },
  { name: "8-bit on the same card", what: "Single page: 13.7 seconds. Accepted 455, none wrong.", pages: 7.6, rupees: 686 },
  { name: "4-bit on a 24 GB card", what: "Single page on the large card: 9.4 seconds. Accepted 441, six of them wrong: it dropped a line of the bill. A rule added since keeps such an error from holding money.", pages: 0.9, rupees: 1746 },
];

export const DROPPED: [string, string][] = [
  ["Using Patram to plan sums", "It understood 28 of 57 questions about totals, while written rules handled all 57."],
  ["Accepting by model confidence", "At the same error limit, it accepts 42.7% of figures and errs over twice as often. Proof plus agreeing reads accepts 78.2%."],
  ["Asking one model if two papers agree", "It got 9 of 10 right but missed the one real mismatch by copying the other paper's figure. Plain arithmetic now compares them."],
  ["Filling a gap from the total", "Sums only choose between readings visible in the ink and cannot supply a missing figure."],
  ["A speech model and a 17B language model", "Both work, but no user of Milaan needed them."],
];
export const LIMITS: [string, string][] = [
  ["Loose, badly written book pages", "Of 398 figures on 14 such pages, 29% are not seen even after our repairs. They go to a person, which costs time."],
  ["Clearing bills without review", "Milaan leaves money it can't prove to a person. On 72 city bills under 1% cleared on its own, and most of the rest waited for proof that was not found in the file. It shows what is missing and where to look."],
  ["Odia and Telugu print", "42% and 67% of characters are right on clean printed pages. You can ask in both languages, though papers need a person."],
  ["Saying no in a very large archive", "With the right page taken out of 8,561, the search said \"not here\" for only 34 of 100 questions. Among 210 pages it was 81, in the sample bill files 35 of 38."],
  ["Who typed the answer keys", "An AI model typed the city-bill answer keys from page images and sums checked them, with no clerk review. The school bill key was checked line by line."],
  ["One city", "All real bills are from Bengaluru. A second city may write its books in another way."],
];
export const PAPERS: [string, string, string, string][] = [
  ["Hidden Clones", "2603.17111", "17 vision models that vote together count for about three.", "Agreeing reads still come from one model, so proof must come from outside it."],
  ["DiploMat", "2611.38852", "Models quietly repair wrong handwritten sums in 1 to 10% of readings.", "Every figure must be seen alone before a sum may use it. A clerk's mistake stays a finding."],
  ["TableVision", "2610.17448", "Filling a cell from the total nearly doubles its error rate.", "Sums pick between readings and never invent one."],
  ["Learn then Test", "2110.01052", "How to set a threshold that limits the error rate.", "We set our threshold for at most 1% errors, on separate receipts. New kinds of paper can still exceed it."],
  ["Look Again Before You Abstain", "2606.16667", "A second read helps, but a threshold set before it no longer holds.", "We set the threshold on the full sequence of reads."],
  ["Reading Between the Lines", "2511.19806", "A model's own certainty tells right from wrong only about two times in three.", "Confidence ranks questions and never accepts handwritten figures."],
  ["Structured RAG", "2511.08505", "Stored records beat plain search on questions about totals.", "Totals are computed from checked rows instead of search results."],
  ["Nemotron 3.5 Embed and Rerank", "2612.02850", "A second model that reads the question with each hit puts the right one first far more often.", "Used as published alongside BharatGen's search model."],
  ["Risk-limiting Financial Audits", "2305.06884", "How random spot checks can still cap payment errors.", "Accepted figures get blind spot checks; if errors appear, Milaan stops auto-accepting."],
  ["Design Patterns for Securing LLM Agents", "2506.08837", "A model reading untrusted text must never trigger actions.", "The reader gets one of a few fixed questions and can only answer them. Nothing on a paper can change what happens next."],
];

/** Plain Patram 1.5 and the tuned reader on the same pictures, in percent. None of these pages was used for tuning. */
export const TUNED: { name: string; plain: number; tuned: number }[] = [
  { name: "Numbers in old weather books", plain: 70.4, tuned: 93.4 },
  { name: "Handwritten quantities", plain: 66.3, tuned: 80.8 }, { name: "Handwritten lengths", plain: 74.8, tuned: 86.9 }, { name: "Devanagari digits", plain: 65.1, tuned: 70.9 }, { name: "English pages, words", plain: 95.3, tuned: 95.9 },
  { name: "City bills and books, mostly typed", plain: 83, tuned: 81.1 },
  { name: "Marathi pages, words", plain: 74, tuned: 73.3 }, { name: "Hindi pages, words", plain: 75.6, tuned: 74.2 }, { name: "Handwritten pipe numbers", plain: 89, tuned: 87.5 },
];

/** Handwritten quantities read right out of 100, on the same 1,040 cells of a measurement book published by the Nashik Municipal Corporation, after each training run. */
export const RUNS: { name: string; right: number; note: string }[] = [
  { name: "As released", right: 66.3, note: "Patram 1.5 by BharatGen" }, { name: "First run", right: 73.3, note: "Tables we drew, with the digits of 3,597 real writers" }, { name: "Second", right: 79.1, note: "More writers. Long numbers got worse" },
  { name: "Third", right: 80.1, note: "Whole pages. It began to forget Hindi and Marathi" }, { name: "Fourth", right: 80.8, note: "Real old handwriting, Hindi and Marathi pages. The languages came back" },
];
/** The models Milaan uses as they were published. */
export const OTHERS: [string, string, string][] = [["Param2-Embedding 1.4B", "BharatGen", "bharatgenai/Param2-Embedding-1.4B"], ["Nemotron 3.5 Embed 1B", "NVIDIA", "nvidia/Nemotron-3.5-Embed-1B-BF16"], ["Nemotron 3.5 Rerank 1B", "NVIDIA", "nvidia/Nemotron-3.5-Rerank-1B-BF16"]];
