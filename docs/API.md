# Server API

Everything the screens do goes through these routes, so anything a person can do another program can do too. The shapes are in [`milaan/types.py`](../milaan/types.py); `web/src/types.ts` is made from it. Every route is under `/api`.

**Who is asking.** `Authorization: Bearer <token>` (`milaan person` prints the token once), or the cookie that `POST /session` sets, which pictures and event streams need. In the demo on your own machine the header `X-Person: clerk@demo` is enough. A customer only ever sees its own files; the database itself refuses anything else. A clerk answers questions. Only an engineer decides about money.

**Figures are strings**, never floats: `"477.20"`. Money always adds up: `claimed = payable + held + waiting`.

**Waiting has a reason.** `waits_for` of a line is `paper` when something is not in the file and no answer can replace it, or `person` when every paper is there and a figure has to be read. `waiting_paper` of a project is the part of `waiting` that hangs on missing papers.

**An accepted figure says why.** `proofs` names what proves it: `row_product`, `page_sum`, `carry`, `amount`, `second_paper`, `in_words`, `person`, `pdf_text`, or `alike` (typed, several looks agree, no sum: the second tier). `unit_seen` says whether a look at that line alone shows the same unit.

**An open figure has no text.** Until a figure is proved or a person has read it, `text`, `value` and `candidates` are empty. Whoever reads the ink must not see a guess first.

**Errors** are `{"error": "a plain sentence", "code": "short_name"}` with a fitting HTTP status.

## Files

| Route | Does | Returns |
|---|---|---|
| `GET /projects` | all files, newest first | `[{id, name, pack, claimed, payable, held, waiting, progress, questions, pages, cover}]` |
| `POST /projects` `{name, pack}` | a new, empty file. `pack` is `construction` or `freight` | `Project`, 201 |
| `GET /samples` | sample files that can be opened with one click | `[{id, name, pack, about, real, credit, source, pages, ready}]` |
| `POST /samples/{id}` | opens one as a new file | `Project`, 201. 404 `no_sample` while its papers are not on this machine |
| `GET /projects/{pid}` | checklist, papers, progress, money | `Project` |
| `POST /projects/{pid}/files` | adds scans, photos, PDFs (form field `files`, repeated). `?lane=urgent` goes ahead of the queue. The same papers sent twice give the same job | `{job_id, pages, files}`, 202 |
| `GET /projects/{pid}/events` | server-sent events, see below | stream |
| `GET /projects/{pid}/pages` | every page and whether it is waiting, being read or done | `[{id, number, name, state, image_url, width, height}]` |

## Papers and pages

| Route | Does | Returns |
|---|---|---|
| `GET /papers/{id}` | one paper with its pages and rows | `Paper` |
| `GET /pages/{id}` | one page with its rows | `{page, rows}` |
| `GET /pages/{id}/reading` | how the page was read: every step, and what every look at a figure said | `PageStory`. 409 `not_read` before that |
| `GET /pages/{id}/image` | the straightened picture. `?w=1600` smaller, `?original=1` as it was sent. A page that was set aside comes back covered | picture |
| `POST /pages/{id}/open` | reads a page after all that was set aside as a bank or identity paper | 202 `{id, state}`. 409 `not_set_aside` |
| `GET /figures/{id}/crop` | the ink of one figure. `?pad=0.02` more around it, `?row=1` its whole row | picture |

## The bill

| Route | Does | Returns |
|---|---|---|
| `GET /projects/{pid}/bill` | every line with its result, and every check | `{lines: [BillLine], checks: [Check]}` |
| `GET /lines/{lid}` | the proof of one line | `{line, checks, figures: {id: Figure}, pages: {id: Page}}` |
| `GET /checks/{id}` | the proof of one check, also of one on the whole bill (`line` is null) | the same shape |
| `POST /lines/{lid}/decision` `{decision, reason}` | engineer only. `pay` a line that passed, `hold` it, or `accept` a held or open line with a `reason` | `BillLine`. 403 `engineer_only`, 409 `still_reading`, 422 `reason_needed` |

If the papers change after a decision, the decision falls away and the line is undecided again.

## Questions

| Route | Does | Returns |
|---|---|---|
| `GET /projects/{pid}/questions` | what a person has to look at, the most useful question first | `[Question]` |
| `POST /questions/{qid}/answer` `{text}` or `{cannot_read: true}` | one answer. Everything that depends on it is proved again | `{settled, next, changed_lines, second_person}`. 202 with `pending: true` if that takes over a minute. 409 `already_answered` |

`second_person: true` means that the typed figure does not fit the ink. It is kept, but not used, and somebody else gets the same question without hearing of the first answer. It counts when two people agree or an engineer says so.

## Ask the file

| Route | Does | Returns |
|---|---|---|
| `POST /projects/{pid}/ask` `{question}` | a question in English, Hindi or Marathi | `Answer`: `found` places with quotes, `text`, `linked` papers, `not_found`, the `steps` of the search, and `best` against `needed` |

## What goes out

| Route | Does | Returns |
|---|---|---|
| `GET /projects/{pid}/export.xlsx` | the bill in Excel, with live sums and links to the pages | file |
| `GET /projects/{pid}/note` | one page to the contractor: each held line and why | `{html, text}` |
| `POST /projects/{pid}/note/sent` | says that it was copied or printed; the record keeps the hash of the text | `{html, text}` |
| `GET /projects/{pid}/site-plan` | which measurements to check again at the site: the riskiest, and some by chance | `SitePlan` |
| `GET /projects/{pid}/record` | everything that was done, and whether the chain is whole | `{events: [Event], sealed, problem}` |
| `GET /projects/{pid}/costs` | time, looks and money per page | object |

## Trust

| Route | Does | Returns |
|---|---|---|
| `GET /spot-checks` | accepted figures drawn by chance, to be read again blind | `[{id, text, crop_url, context_url}]` |
| `POST /spot-checks/{sid}/answer` `{text}` or `{cannot_read: true}` | one blind reading | object |
| `GET /spot-checks/status` | whether automatic acceptance is on, and why not | `{auto_accept, checked, wrong, stop_reason}` |
| `GET /people` | demo on your own machine only: whom you can work as. Empty with real sign-in | `[{login, name, role}]` |
| `GET /quality` | what the tests of this release measured | `Quality` |
| `GET /release` | the running release with the hash of code, rules, prompts and weights | object |
| `GET /health` | database, model servers, queue. No sign-in needed | object, 503 without a database |
| `GET /openapi.json` | this table for machines (OpenAPI), so a client can be generated. No sign-in needed | object |

## Signing in

| Route | Does | Returns |
|---|---|---|
| `POST /session` | sets the cookie for the person in the header | `{login, name, role}` |
| `DELETE /session` | signs out | 204 |

## Events

`GET /projects/{pid}/events` sends where things stand, then every change. Each event has an `id`, so a dropped connection goes on where it stopped.

| Event | Data |
|---|---|
| `progress` | `Progress` |
| `lines` | `{changed, claimed, payable, held, waiting}`: get the bill again |
| `questions` | `{open}` |
| `decision` | `{line_id}` |
| `problem` | `{text}` |

## A whole run by hand

```bash
A=http://localhost:8080/api; H='X-Person: engineer@demo'
P=$(curl -s -X POST $A/samples/freight -H "$H" | jq -r .id)
until [ "$(curl -s $A/projects/$P -H "$H" | jq -r .progress.stage)" = done ]; do sleep 1; done
curl -s $A/projects/$P/bill -H "$H" | jq '.lines[] | {item_no, result, claimed_amount}'
curl -s $A/projects/$P/ask -H "$H" -H 'content-type: application/json' -d '{"question": "Which lorry carried receipt 3084?"}' | jq '{text, not_found}'
curl -s $A/projects/$P/export.xlsx -H "$H" -o bill.xlsx
```
