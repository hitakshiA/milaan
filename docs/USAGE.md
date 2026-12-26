# Using Milaan

## One bill, from papers to answer

**1. New bill.** Say which kind of bill it is, give it a name, and drop in every paper you have. For a works bill these are the bill, the measurement book, the agreement or price list, earlier bills, invoices and test reports. For a transport bill they are the bill, the lorry receipts and the rate contract. Photos, scans and PDFs, in any order. You can add more later.

**2. Papers.** Milaan turns each page the right way up, says what it is, and marks every figure on it: green when a sum or a second paper proves it, yellow when it needs you. If it took a page for the wrong paper, press **Say which paper this is** beside it. If a row of a page is missing in the list, open the page, press **A row is missing**, and type the row. It is marked as typed by you and checked like the others. Look for this first at footnotes and on pages without ruled lines. A page that is too blurred to read comes back to you for a new photo. You can also turn a page, leave it out, or cover it, for example when a bank paper came in by mistake.

**3. Questions for you.** Here are the figures that nothing could prove, the ones that move the most money first. You see the place on the page and type what stands there. Milaan's own guess is never shown, so it can't lead you. "I can't read it" is a good answer too: the figure stays open, the bill says so, and you or somebody else can look at it again later. When what you typed fits none of the readings that the ink allows, a second person is asked to look at the same place.

**4. Result.** Every line of the bill has one of these answers:

| | |
|---|---|
| **Backed by the papers** | quantity, price and sums agree, and every figure behind them is proved |
| **On hold** | two papers say different things, and both figures are proved. The amount and the reason stand beside it |
| **Needs a person** | something is not read for certain, or a paper is missing. The line says which |
| **Held by an engineer** | an engineer keeps the money back. Milaan itself found no conflict |

Click a line to see the two papers beside each other, with the figures ringed. When Milaan can't tell which item of the agreement or the book belongs to a line, the line offers the items to choose from.

**5. Decide.** An engineer approves or holds each line. **Milaan never pays anybody**, and "backed by the papers" is not an order to pay: it can't see whether the wall was built. To approve against the papers a reason is needed, and it is kept.

**6. Send the answer.** A letter to whoever sent the bill explains every amount on hold. The Excel file has the whole bill with working formulas. Both say on their first line whether everything was decided or whether it is a draft. It stays a draft while a line is undecided, a page or the amount of a line is unread, or a row is missing, and the screen lists these points with a link to each. Other figures may still be unclear when every line is decided. Then the first line says how many. While the papers are still being read, only the papers themselves can be saved.

## Ask the papers

Type a question in your own words, in one of fourteen languages: "What price was agreed for the windows?" The answer is the place on the page where it stands. If the papers don't say it, Milaan says so. Sums ("how much concrete in all?") are worked out from the figures and shown step by step.

## Check at the site

A list of the measurements that are most worth measuring again, with the money behind each, ready to print.

## Finished, and the bin

A bill that is done goes to **Finished** with the menu at its right. If points are still open, Milaan lists them and asks for a reason, which is kept in the history and shown in the list. What you delete goes to the **Bin** and is gone for good after 30 days. Until then you can bring it back.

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

| Kind | What the bill is checked against |
|---|---|
| **Works bill** | measurement book, agreement or price list, last bill, invoices, test reports. 28 rules |
| **Transport bill** | lorry receipts and the rate contract. 4 rules of its own, and the sums. The sample *Transporter's bill, November* shows it on practice papers |

Reading, search and questions work on any paper. Another kind of bill needs its own rules: [DEVELOPMENT.md](DEVELOPMENT.md#a-new-kind-of-bill) shows how to add one.
