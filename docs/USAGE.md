# Using Milaan

## One bill, from papers to answer

**1. New bill.** Give it the name of the work, and drop in every paper you have: the contractor's bill, the measurement book, the agreement or price list, earlier bills, supplier invoices, test reports. Photos, scans and PDFs, in any order. You can add more later.

**2. Papers.** Milaan turns each page the right way up, says what it is, and marks every figure on it: green when a sum or a second paper proves it, yellow when it needs you. If it took a page for the wrong paper, open the page and say what it is. You can also turn a page, leave it out, or cover it, for example when a bank paper came in by mistake.

**3. Questions for you.** Here are the figures that nothing could prove, the ones that move the most money first. You see the place on the page and type what stands there. Milaan's own guess is never shown, so it can't lead you. "I can't read it" is a good answer too. When what you typed fits none of the readings that the ink allows, a second person is asked to look at the same place.

**4. Result.** Every line of the bill has one of these answers:

| | |
|---|---|
| **Backed by the papers** | quantity, price and sums agree, and every figure behind them is proved |
| **On hold** | two papers say different things, and both figures are proved. The amount and the reason stand beside it |
| **Needs a person** | something is not read for certain, or a paper is missing. The line says which |

Click a line to see the two papers beside each other, with the figures ringed.

**5. Decide.** An engineer approves or holds each line. **Milaan never pays anybody**, and "backed by the papers" is not an order to pay: it can't see whether the wall was built. To approve against the papers a reason is needed, and it is kept.

**6. Send the answer.** A letter to the contractor explains every amount on hold. The Excel file has the whole bill with working formulas. Both say on their first line whether everything was decided or whether it is a draft.

## Ask the papers

Type a question in your own words, in one of fourteen languages: "What price was agreed for the windows?" The answer is the place on the page where it stands. If the papers don't say it, Milaan says so. Sums ("how much concrete in all?") are worked out from the figures and shown step by step.

## Check at the site

A list of the measurements that are most worth measuring again, with the money behind each, ready to print.

## Finished, and the bin

A bill that is done goes to **Finished** with the menu at its right. What you delete goes to the **Bin** and is gone for good after 30 days. Until then you can bring it back.

## From a scanner

Let your scanner or a shared drive write into the folder that was named at the setup.

```
inbox/School wall, ward 12/*.pdf     one bill, named like the folder. More files put there later join it
inbox/scan0042.pdf                   a bill of its own, named like the file
```

A file is taken when it has not changed for a few seconds. It then moves to `taken`. What can't be used goes to `refused`, with a small text beside it that says why. Nothing is deleted.

## Keys

Press `Shift ?` anywhere for the whole list. The most useful: `Ctrl K` finds bills, screens and pages, `[` and `]` go to the line before and after, `P` approves, `H` holds.

## From another program

Everything the screens do goes through one web address, so another program can do it too: send papers in, wait for the result, fetch the Excel file. Make a key under **Settings, Keys**. [API.md](API.md) has the routes and an example.

## The kinds of bill

Milaan knows running bills of building works. It also has a set of rules for **freight** bills (the bill against lorry receipts and the rate contract). Those rules are tested on invented papers only: take them as an experiment.
