import { useRef, useState } from "react";
import { motion, useTransform } from "motion/react";
import { cn } from "../../kit/cn";
import { go } from "../../lib/router";
import type { Quality } from "../../types";
import { ArrowUpRight, Check, Copy, Plus } from "../../ui/icons";
import { Top, Up } from "./charts";
import { out, useOwn } from "./clock";
import { Magnet } from "./parts";
import { story } from "./story";

export function Command({ text }: { text: string }) {
  const [done, setDone] = useState(false), copy = () => void navigator.clipboard.writeText(text).then(() => { setDone(true); setTimeout(() => setDone(false), 1600); });
  return <button type="button" onClick={copy} aria-label={`Copy ${text}`} className="group flex min-h-14 w-full max-w-[460px] items-center justify-between gap-5 bg-black/8 px-5 py-3 text-left transition-colors hover:bg-black/14 [.dark_&]:bg-white/10 [.dark_&]:hover:bg-white/18"><code className="min-w-0 font-sans text-[16px]/[1.35] font-medium [overflow-wrap:anywhere]">{text}</code>{done ? <Check size={20} weight="bold" className="shrink-0" /> : <Copy size={20} className="shrink-0 transition-transform group-hover:scale-110" />}</button>;
}

/* What docs/SETUP.md asks of the machine and of the person who sets it up. */
const NEEDS = ["A computer with Linux and Docker, and an NVIDIA graphics card with 24 GB of memory or more.", "At least 16 GB of main memory and 45 GB of free disk space.", "One command. It checks the computer first and says what is missing. Then it downloads the models and starts Milaan.", "After that, everybody else works in the browser with a login of their own."];
/** What it costs, side by side: first the way for a reader who only wants to look, then what the office's computer person needs. The price of a bill comes with the results of the product (results/cost.py), and the sentence beside it speaks of the same card. */
export function Cost({ q }: { q?: Quality }) {
  const price = q?.speed.find((s) => s.step === "price"), sum = "num text-[clamp(64px,9vw,150px)]/[0.9] font-semibold tracking-[-0.065em]";
  return (
    <section id="cost" aria-labelledby="cost-h" className="grid grid-cols-12 max-[900px]:grid-cols-1"><h2 id="cost-h" className="sr-only">What it costs</h2>
      <div className="room col-span-5 flex flex-col gap-[clamp(28px,4.5svh,44px)] bg-[var(--mint)] pt-[clamp(56px,10svh,110px)] pb-14 max-[900px]:gap-5 max-[900px]:py-11"><Top as="h3" lines={["Look first"]} /><Up i={1}><p className="lead max-w-[21em] font-medium">Open a real bill that has already been read. It runs here in your browser, with no account and nothing to install.</p></Up><Up i={2}><p className={sum}>Rs 0</p></Up>
        <Up i={3} className="flex flex-wrap gap-2"><button type="button" className="go" onClick={() => go()}>Open the sample bill</button><a href="/milaan-paper.pdf" className="go light gap-2.5">Read the two-page paper<ArrowUpRight size={20} weight="bold" /></a><a href="https://github.com/hitakshiA/milaan" className="go light gap-2.5">See the code<ArrowUpRight size={20} weight="bold" /></a></Up>
        <Up i={4} className="mt-auto"><p className="mb-2.5 max-w-[30em]">Your IT person can also run the samples on a laptop with Linux or macOS. No graphics card is needed.</p><Command text="git clone https://github.com/hitakshiA/milaan && cd milaan && ./milaan.sh try" /></Up></div>
      <div className="dark room col-span-7 flex flex-col gap-[clamp(28px,4.5svh,44px)] bg-[var(--pine)] pt-[clamp(56px,10svh,110px)] pb-14 text-white max-[900px]:gap-5 max-[900px]:py-11"><Top as="h3" lines={["Your own office"]} /><Up i={1}><p className="lead max-w-[27em] font-medium">Read your own papers on one computer with a graphics card, in your own building. The software is free; you pay for the machine.</p></Up>
        {price && <Up i={2}><p className="flex flex-wrap items-end gap-x-5 gap-y-2"><span className={sum}>{price.value}</span><span className="max-w-[21em] pb-2">for a bill of 43 pages, in an office with 100 bills a month. The rented 24 GB card runs only while it reads, about a minute for each page.</span></p></Up>}
        <Up i={3} className="mt-auto"><h4 className="text-[clamp(21px,1.7vw,28px)]/[1.15] font-semibold tracking-[-0.035em]">What your IT person needs</h4><ul className="mt-4 mb-6 grid grid-cols-2 gap-x-10 gap-y-4 max-[640px]:grid-cols-1">{NEEDS.map((x) => <li key={x} className="max-w-[30em] border-t border-white/30 pt-3">{x}</li>)}</ul><Command text="./milaan.sh setup" /></Up></div>
    </section>
  );
}

const ASKED = [
  ["Does Milaan decide what gets paid?", "No. It compares the papers and says which amounts they back. A person in your office approves the payment or keeps it on hold, and the record shows who did."],
  ["What if the handwriting can't be read?", "Milaan marks the spot on the page and asks a person to type what is written there. It never fills in a figure on its own."],
  ["Which papers can I give it?", "Contractor bills, measurement books, price lists, work orders, earlier bills, supplier invoices, test reports, lorry receipts, freight bills and rate contracts. Photos, scans and PDFs all work."],
  ["Which languages does it know?", "You can ask questions in fourteen: English, Hindi, Bengali, Marathi, Telugu, Tamil, Gujarati, Urdu, Kannada, Odia, Malayalam, Punjabi, Assamese and Nepali. It reads English papers best. Papers that mix English with Hindi or Marathi work too, with more questions for you, because whatever it can't prove it asks about."],
  ["Do our papers leave the building?", "No. Everything runs on your own machine, and Milaan needs no internet connection to read or check a bill."],
  ["Is this website the product?", "No. This site demonstrates Milaan with sample bills that were already read. The installed app runs on your office computer with your own login and bills, without these demo pages."],
  ["What do I need to run it?", "Any laptop can open the sample bill. To read your own papers, you need a computer with an NVIDIA graphics card: 24 GB of memory reads about a page a minute, and 96 GB reads more than seven."],
] as const;
/** The questions an office asks before it lets a machine near its bills. */
export function Faq() {
  return (
    <section id="faq" aria-labelledby="faq-h" className="room grid grid-cols-12 gap-x-6 gap-y-10 bg-[var(--paper)] py-[clamp(72px,13svh,150px)] max-[900px]:gap-y-6 max-[900px]:py-11"><div className="col-span-5 max-[900px]:col-span-12"><Top id="faq-h" lines={["Questions", "people ask"]} className="!text-[clamp(41px,5vw,92px)]" /></div>
      <div className="col-span-7 grid gap-2 max-[900px]:col-span-12">{ASKED.map(([k, v], i) => <Up key={k} i={i} y={18}><details name="faq" className="group bg-[#efefef] open:bg-[var(--mint)] transition-colors duration-300" open={i === 0}><summary className="flex cursor-pointer list-none items-center justify-between gap-6 px-6 py-5 max-[900px]:px-4 max-[900px]:py-3.5 text-[clamp(19px,1.6vw,25px)]/[1.2] font-semibold tracking-[-0.03em] [&::-webkit-details-marker]:hidden">{k}<Plus size={22} weight="bold" className="shrink-0 transition-transform duration-300 group-open:rotate-45" /></summary><p className="max-w-[40em] px-6 pb-6 max-[900px]:px-4 max-[900px]:pb-5">{v}</p></details></Up>)}</div>
    </section>
  );
}

const PHOTOS = [
  ["Kolhapur", "urbzoo", "57920545", "CC BY 2.0", "https://creativecommons.org/licenses/by/2.0/"], ["Men working on roof", "Saral Shots", "149637035", "CC0", "https://creativecommons.org/publicdomain/zero/1.0/"],
  ["India, Day 9", "Scott Dexter", "75277643", "CC BY-SA 2.0", "https://creativecommons.org/licenses/by-sa/2.0/"], ["Files in Government Office", "Ganesh Dhamodkar", "45705408", "CC BY 2.0", "https://creativecommons.org/licenses/by/2.0/"],
] as const;
/** The name, cut across two papers once more. The halves meet with the scroll and are one before the page ends. */
export function Close() {
  const at = useRef<HTMLDivElement>(null), p = useOwn(at, 0.98, 0.76, { spare: 0.3 }), left = useTransform(p, (v) => `${((1 - out(v)) * -11).toFixed(3)}vw`), right = useTransform(p, (v) => `${((1 - out(v)) * 11).toFixed(3)}vw`);
  const word = "big block text-center !text-[min(31vw,46svh)] !leading-[1.5] !tracking-[-0.02em]";
  return (
    <footer className="relative flex min-h-[100svh] flex-col justify-between overflow-clip bg-[var(--sun)] max-[900px]:min-h-0"><div className="room flex flex-wrap items-end justify-between gap-8 pt-[11svh] max-[900px]:gap-5 max-[900px]:pt-11"><p className="lead max-w-[24em] font-medium"><b lang="hi" className="leading-none font-semibold">मिलान</b> means holding two papers side by side to see whether they match. Milaan does this with every line of a bill.</p><Magnet><button type="button" className="go" onClick={() => go()}>Try it on a real bill</button></Magnet></div>
      <div ref={at} className="pointer-events-none relative max-[900px]:mt-5" role="img" aria-label="मिलान, Milaan"><motion.span lang="hi" aria-hidden="true" className={cn(word, "mb-[-0.45em] [clip-path:inset(-10%_-40%_57%_-40%)]")} style={{ x: left }}>मिलान</motion.span><motion.span lang="hi" aria-hidden="true" className={cn(word, "absolute inset-x-0 top-0 text-[var(--go)] [clip-path:inset(43%_-40%_-10%_-40%)]")} style={{ x: right }}>मिलान</motion.span></div>
      <div className="room small flex flex-wrap justify-between gap-x-14 gap-y-4 pb-9"><p className="max-w-[52em]">The pages come from a public file of {story.file.credit}, published on {new URL(story.file.source).host}. Names, signatures and stamps are covered. Photos from Wikimedia Commons, resized and shown in softer colours: {PHOTOS.map(([t, by, id, l, u], i) => <span key={id}>{i > 0 && ", "}<a className="underline underline-offset-3" href={`https://commons.wikimedia.org/w/index.php?curid=${id}`}>{t}</a> by {by} (<a className="underline underline-offset-3" href={u}>{l}</a>)</span>)}. The weather page of 1904: <a className="underline underline-offset-3" href="https://zenodo.org/records/15730546">UoS Data Rescue</a>, Singh and Middleton (<a className="underline underline-offset-3" href="https://creativecommons.org/licenses/by/4.0/">CC BY 4.0</a>), resized.</p>
        <p className="max-w-[30em]">Milaan reader is fine-tuned from BharatGen Patram 1.5 7B. BharatGen does not endorse this product. Apache 2.0. <a className="underline underline-offset-3" href="https://github.com/hitakshiA/milaan">The code is on GitHub</a>.</p></div>
    </footer>
  );
}
