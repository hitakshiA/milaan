import { useRef, useState } from "react";
import { motion, useTransform } from "motion/react";
import { cn } from "../../kit/cn";
import { go } from "../../lib/router";
import type { Quality } from "../../types";
import { Check, Copy, Plus } from "../../ui/icons";
import { out, useOwn } from "./clock";
import { Head, Magnet, Rise } from "./parts";
import { story } from "./story";

export function Command({ text }: { text: string }) {
  const [done, setDone] = useState(false), copy = () => void navigator.clipboard.writeText(text).then(() => { setDone(true); setTimeout(() => setDone(false), 1600); });
  return <button type="button" onClick={copy} aria-label={`Copy ${text}`} className="group flex h-14 w-full max-w-[460px] items-center justify-between gap-5 bg-black/8 px-5 text-left transition-colors hover:bg-black/14 [.dark_&]:bg-white/10 [.dark_&]:hover:bg-white/18"><code className="min-w-0 truncate font-sans text-[16px] font-medium">{text}</code>{done ? <Check size={20} weight="bold" /> : <Copy size={20} className="transition-transform group-hover:scale-110" />}</button>;
}

/** What it costs, side by side. The price of a page is measured and comes with the results of the product. */
export function Cost({ q }: { q?: Quality }) {
  const price = q?.speed.find((s) => s.step === "price");
  return (
    <section id="cost" aria-labelledby="cost-h" className="grid grid-cols-12 max-[900px]:grid-cols-1"><h2 id="cost-h" className="sr-only">What it costs</h2>
      <div className="chapter room !min-h-[max(560px,76svh)] max-[900px]:!min-h-0 col-span-5 flex flex-col justify-between gap-12 bg-[var(--mint)] pt-[11svh] pb-14"><div><Head as="h3" lines={["Look first"]} /><Rise i={1}><p className="lead mt-6 max-w-[20em] font-medium">Open a real bill that has already been read, on any laptop. No account and no graphics card needed.</p></Rise></div>
        <Rise i={2} className="flex flex-col gap-8"><p className="num text-[clamp(64px,9vw,150px)]/[0.9] font-semibold tracking-[-0.065em]">Rs 0</p><Command text="./milaan.sh try" /></Rise></div>
      <div className="dark chapter room !min-h-[max(560px,76svh)] max-[900px]:!min-h-0 col-span-7 flex flex-col justify-between gap-12 bg-[var(--pine)] pt-[11svh] pb-14 text-white"><div><Head as="h3" lines={["Your own office"]} /><Rise i={1}><p className="lead mt-6 max-w-[27em] font-medium">Read your own papers on one computer with a graphics card, in your own building. The software is free; you pay for the machine.</p></Rise></div>
        <Rise i={2} className="flex flex-col gap-8">{price && <p className="flex flex-wrap items-end gap-x-5 gap-y-2"><span className="num text-[clamp(64px,9vw,150px)]/[0.9] font-semibold tracking-[-0.065em]">{price.value}</span><span className="max-w-[17em] pb-2">for a page, on a rented graphics card. A page takes about eight seconds.</span></p>}<Command text="./milaan.sh setup" /></Rise></div>
    </section>
  );
}

const ASKED = [
  ["Does Milaan decide what gets paid?", "No. It compares the papers and says what they support. A person in your office approves or holds the payment, and the record shows who did."],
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
    <section id="faq" aria-labelledby="faq-h" className="room grid grid-cols-12 gap-x-6 gap-y-10 bg-[var(--paper)] py-[clamp(72px,13svh,150px)]"><div className="col-span-5 max-[900px]:col-span-12"><Head id="faq-h" lines={["Questions", "people ask"]} className="!text-[clamp(41px,5vw,92px)]" /></div>
      <div className="col-span-7 grid gap-2 max-[900px]:col-span-12">{ASKED.map(([k, v], i) => <Rise key={k} i={i} y={18}><details name="faq" className="group bg-[#efefef] open:bg-[var(--mint)] transition-colors duration-300" open={i === 0}><summary className="flex cursor-pointer list-none items-center justify-between gap-6 px-6 py-5 text-[clamp(20px,1.6vw,25px)]/[1.2] font-semibold tracking-[-0.03em] [&::-webkit-details-marker]:hidden">{k}<Plus size={22} weight="bold" className="shrink-0 transition-transform duration-300 group-open:rotate-45" /></summary><p className="max-w-[40em] px-6 pb-6">{v}</p></details></Rise>)}</div>
    </section>
  );
}

const PHOTOS = [
  ["Kolhapur", "urbzoo", "57920545", "CC BY 2.0", "https://creativecommons.org/licenses/by/2.0/"], ["Men working on roof", "Saral Shots", "149637035", "CC0", "https://creativecommons.org/publicdomain/zero/1.0/"],
  ["India, Day 9", "Scott Dexter", "75277643", "CC BY-SA 2.0", "https://creativecommons.org/licenses/by-sa/2.0/"], ["Files in Government Office", "Ganesh Dhamodkar", "45705408", "CC BY 2.0", "https://creativecommons.org/licenses/by/2.0/"],
] as const;
/** The name, cut across two papers once more. The halves meet with the scroll and are one before the page ends. */
export function Close() {
  const at = useRef<HTMLDivElement>(null), p = useOwn(at, 1, 0.62, { spare: 0.3 }), left = useTransform(p, (v) => `${((1 - out(v)) * -26).toFixed(3)}vw`), right = useTransform(p, (v) => `${((1 - out(v)) * 26).toFixed(3)}vw`);
  const word = "big block text-center !text-[min(31vw,52svh)] !leading-[1.5] !tracking-[-0.02em]";
  return (
    <footer className="relative flex min-h-[100svh] flex-col justify-between overflow-clip bg-[var(--sun)]"><div className="room flex flex-wrap items-end justify-between gap-8 pt-[11svh]"><p className="lead max-w-[24em] font-medium"><b lang="hi" className="font-semibold">मिलान</b> means holding two papers side by side to check if they match. Check every bill this way before you pay.</p><Magnet><button type="button" className="go" onClick={() => go()}>Try it on a real bill</button></Magnet></div>
      <div ref={at} className="relative" role="img" aria-label="मिलान, Milaan"><motion.span lang="hi" aria-hidden="true" className={cn(word, "[clip-path:inset(-10%_-40%_57%_-40%)]")} style={{ x: left }}>मिलान</motion.span><motion.span lang="hi" aria-hidden="true" className={cn(word, "absolute inset-0 text-[var(--go)] [clip-path:inset(43%_-40%_-10%_-40%)]")} style={{ x: right }}>मिलान</motion.span></div>
      <div className="room small flex flex-wrap justify-between gap-x-14 gap-y-4 pb-9"><p className="max-w-[52em]">The pages come from a public file of {story.file.credit}, published on {new URL(story.file.source).host}. Names, signatures and stamps are covered. Photos from Wikimedia Commons, resized: {PHOTOS.map(([t, by, id, l, u], i) => <span key={id}>{i > 0 && ", "}<a className="underline underline-offset-3" href={`https://commons.wikimedia.org/w/index.php?curid=${id}`}>{t}</a> by {by} (<a className="underline underline-offset-3" href={u}>{l}</a>)</span>)}. The weather page of 1904: <a className="underline underline-offset-3" href="https://zenodo.org/records/15730546">UoS Data Rescue</a>, Singh and Middleton (<a className="underline underline-offset-3" href="https://creativecommons.org/licenses/by/4.0/">CC BY 4.0</a>), resized.</p>
        <p className="max-w-[30em]">Milaan reader is fine-tuned from BharatGen Patram 1.5 7B. BharatGen does not endorse this product. Apache 2.0.</p></div>
    </footer>
  );
}
