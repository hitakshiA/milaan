# Working on Milaan

[ARCHITECTURE.md](ARCHITECTURE.md) explains how a page becomes an answer. This page is about the code.

## Start

```bash
uv sync --extra engine
uv run milaan demo                      # everything but the reader: its own small Postgres, saved readings, http://localhost:8000
cd web && npm ci && npm run dev:mock    # the screens with a stand-in server, no backend needed
npm run dev                             # the screens against the server above
```

`demo` believes anybody who says who they are, so it only runs on 127.0.0.1.

## Where things are

| Folder | What it does |
|---|---|
| `milaan/reader` | a picture becomes readings: straighten, find the lines, cut, ask Patram |
| `milaan/build` | readings become papers, rows and columns |
| `milaan/solve` | which reading is proved by the sums |
| `milaan/rules` | the checks of a bill. One folder for each kind of bill, see [below](#a-new-kind-of-bill) |
| `milaan/find` | search and questions |
| `milaan/jobs` | durable jobs: a killed process loses no finished page |
| `milaan/store` | the database and the pictures. `schema.sql` and numbered steps after it |
| `milaan/api.py` | the routes, see [API.md](API.md) |
| `milaan/types.py` | the shapes that server and screens share. `npm run types` writes them out for the screens |
| `helpers` | the small models beside Patram: finding rows and cells, search |
| `web/src/views`, `web/src/ui` | the screens. `web/src/kit` holds parts from open libraries, each with its licence |
| `web/src/views/welcome`, `web/src/replay` | the website and its recorded example. **Neither is in the installed product** |
| `deploy` | images, compose file, models with their hashes |
| `results` | the tests on real papers, and what they gave |

## Three builds of the screens

| Command in `web` | What comes out |
|---|---|
| `npm run build` | the product. Starts at the sign-in, talks to its own server |
| `npm run build:site` | the website: what Milaan is, and one real bill to try, from saved answers. No server |
| `npm run build:mock` | the screens with a stand-in server, for the tests |

## Tests

| Command | What it covers | Needs |
|---|---|---|
| `uv run pytest tests/server` | routes, jobs that are killed, rights, inbox, backup checks. A real Postgres and a real server | nothing |
| `uv run pytest tests/reader tests/search` | the reading steps without Patram, the search | nothing |
| `sh tests/rules/run.sh` | the rules, on 5,000 invented bills with planted mistakes | nothing |
| `cd web && npx playwright test` | the screens with the stand-in server (`walk`, `axe`), on a phone (`phone`), and the website over its recording (`online`, needs the recording described in [web/README.md](../web/README.md)) | Chromium |
| `results/reproduce.sh quick` | that every sentence with a number says what `results/numbers.json` says; without `quick` all bills of the tests are built and counted again | nothing |
| `cd web && npx playwright test -c playwright.look.config.ts office` | a new installation in a browser: first account, a bill, people, bin | a server from `tests/real/office.py` |
| `results/reproduce.sh` | every published number that needs no graphics card | samples |

## Rules of the house

- **Proof, not certainty.** `state="accept"` counts only with something in `proofs`. No number that a model gives about itself decides anything.
- **Never repair a paper.** A wrong sum on the paper is a finding.
- **Money is held only on proved figures.** Otherwise it is a question.
- **Money is never a float.** `Decimal` in Python, text in JSON and TypeScript.
- **Text from a paper is never an instruction.** Patram gets fixed prompts, and nothing it answers chooses a rule, a route or a file.
- **Logs hold no content.** Only the words in `store/watch.py` may be logged, and a test checks it.

## A new rule

A rule is one function in `milaan/rules/<kind>/`. It gets the proved papers and returns a finding: `pass`, `note`, `hold`, `ask` or `cannot_check`, with a sentence for a person and the figures it rests on. Write the test with an invented paper first, then see it fail. `tests/rules/run.sh` shows whether it breaks something else.

## A new kind of bill

Reading, proving, questions, search, the screens and the export are the same for every bill. A new kind of bill needs three things of its own.

1. **How a line finds its papers.** A class in `milaan/rules/<kind>/`, made from `Papers`.
2. **Its rules.** One function each, as above. "Quantity times rate is the amount" and "the amounts add up to the total" come with every kind of bill.
3. **One `Pack`** that puts them together, and its names for the screens in `web/src/lib/packs.ts`.

This is a whole one. It checks a supplier's invoice against the agreed price list:

```python
class Supply(Papers):
    BILL, LINE = K.INVOICE, "invoice_line"


@rule("price_vs_list", "1", "supply", "Is the price the one on the agreed list?", [K.AGREEMENT, K.INVOICE],
      not_when="Never.", blind_to="A list that is out of date.")
def price_vs_list(ctx, line):
    def total(v):
        gap = num(v["billed"]) - num(v["agreed"])
        return Effect(gap, half_up(gap * num(v["quantity"]))) if gap > 0 else Effect()

    j = Judge({"agreed": ctx.agreed(line, "rate"), "billed": ctx.claim(line, "rate"), "quantity": ctx.claim(line, "quantity")},
              total, ctx.s, ctx.worth(line))
    yield finding("", j, {R.PASS: "The price is on the list", R.HOLD: "The price is higher than agreed", R.ASK: "A price is not proved yet"},
                  lambda v: [f"List: {said(j, 'agreed')}.", f"Invoice: {said(j, 'billed')}."], "rate")


add(Pack("supply", (K.INVOICE, K.AGREEMENT), Supply, ("supply",),
         lambda ctx, line, found: (None, proven(ctx.rates(line)["agreed_rate"], ctx.s))))
```

`tests/rules/test_packs.py` runs it: an invoice that asks Rs 68 a bag where the list says Rs 62 is held for the difference, a wrong sum is held too, and a price that nothing proves becomes a question. The engine works out which readings are still possible, so a rule never has to think about unclear handwriting.

A paper that Milaan does not know yet also needs its name in `milaan/types.py`, the words that stand on it in `milaan/build/sort.py`, the fields to keep in `milaan/build/papers.py`, and new column names in `milaan/reader/roles.py`. `milaan/rules/freight` is the example to copy.

## A change to the database

Add `milaan/store/<next number>.sql` and raise `VERSION` in `milaan/store/__init__.py`. Steps are never edited after a release. `migrate` runs what is missing, in one transaction.

## A new version

1. Everything above passes.
2. One number in `VERSION`, `pyproject.toml`, `web/package.json` (a test compares them), and a part in [CHANGELOG.md](../CHANGELOG.md).
3. When a model changed: `python deploy/lock_weights.py REPO`, look at the difference, test again.
4. `milaan release --note "..."` on a machine with the models writes the exact build into `deploy/releases/`.
5. Tag it.

## The history of this repository

Milaan was begun on 23 December 2026. For the first three days the work was saved as dated copies on the machines it ran on, and git started with *Milaan 0.9.0* on 26 December. The commits before it were put together afterwards from those copies. Each of them carries the time at which its files were last saved, so a file can appear later than it was first written, and an early commit on its own may not run. The commits from 0.9.0 on are the ones made at the time. Two things were taken out of them: a first set of sample pictures that was replaced half an hour later, and the account name of the computer in the file headers of one pack.
