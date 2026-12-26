# Server API

Everything the screens do goes through these routes, so anything a person can do another program can do too. The shapes are in [`milaan/types.py`](../milaan/types.py); `web/src/types.ts` is made from it. Every route is under `/api`.

**Who is asking.** `Authorization: Bearer <token>`. The token comes from `POST /sign-in`, or it is a key made in the settings (`mil_...`) for another program. Pictures and event streams may also use the cookie that signing in sets; nothing else accepts it, so another web page can never act for you. In the demo on your own machine the header `X-Person: clerk@demo` is enough.

**Figures are strings**, never floats: `"477.20"`. Money always adds up: `claimed = payable + held + waiting`.

**Open points.** `gaps` of a project lists what is still open, whatever was decided about the lines: papers still being read, lines without a decision, pages that could not be read, a row that is missing, amounts that are not confirmed, questions. `draft` is true while one of them keeps what goes out a draft. `held_by_person` is the part of `held` that no paper contradicts: an engineer holds it.

**Waiting has a reason.** `waits_for` of a line is `paper` when something is not in the file and no answer can replace it, or `person` when every paper is there and a figure has to be read. `waiting_paper` of a project is the part of `waiting` that hangs on missing papers.

**An accepted figure says why.** `proofs` names what proves it: `row_product`, `page_sum`, `carry`, `amount`, `second_paper`, `in_words`, `person`, `pdf_text`, or `alike` (typed, several looks agree, no sum). `alike` is the second tier and no proof: money that depends on such a figure waits for a person. `unit_seen` says whether a look at that line alone shows the same unit.

**An open figure has no text.** Until a figure is proved or a person has read it, `text`, `value` and `candidates` are empty. Whoever reads the ink must not see a guess first.

**Errors** are `{"error": "a plain sentence", "code": "short_name"}` with a fitting HTTP status.

## Files

| Route | Does | Returns |
|---|---|---|
| `GET /projects` | the bills. `?show=open`, `done` or `bin`; `?q=` words that must all appear on the papers or in the name; `?order=new`, `old`, `name`, `money` or `questions`; `?needs=person`, `paper` or `engineer`; `?most=200&skip=0` | `[{id, name, pack, claimed, payable, held, waiting, progress, questions, lines, pages, cover, at, done_at, gone_at}]` |
| `POST /projects` `{name, pack}` | a new, empty file. `pack` is `construction` or `freight` | `Project`, 201 |
| `GET /samples` | sample files that can be opened with one click | `[{id, name, pack, about, real, credit, source, pages, ready}]` |
| `POST /samples/{id}` | opens one as a new file | `Project`, 201. 404 `no_sample` while its papers are not on this machine |
| `GET /projects/{pid}` | checklist, papers, progress, money | `Project` |
| `POST /projects/{pid}/files` | adds scans, photos, PDFs (form field `files`, repeated). `?lane=urgent` goes ahead of the queue. The same papers sent twice give the same job | `{job_id, pages, files}`, 202 |
| `POST /projects/{pid}` `{name}` or `{done, why}` | gives a bill another name, marks it as finished or takes it up again. A bill that still has open points (`gaps`) needs a reason in `why`; it goes into the history | `Project`. 409 `still_open` without a reason, `still_reading` |
| `DELETE /projects/{pid}` | puts a bill in the bin. It is deleted for good after `MILAAN_BIN_DAYS` | `{id, days}` |
| `DELETE /projects/{pid}?for_good=true` | administrator: deletes a bill that is in the bin, with its pages and readings. Its sealed history stays | `{id, files_removed}`. 409 `not_in_bin` |
| `POST /projects/{pid}/restore` | takes a bill out of the bin | `{id}` |
| `GET /projects/{pid}/notes` | what people wrote down about the bill | `[{id, line_id, text, who, at}]` |
| `POST /projects/{pid}/notes` `{text, line_id, page_id}` | adds a note to the bill, to one line, or to a page on which something is missing. After a note on a page nothing on the bill is approved by itself | the note, 201 |
| `GET /projects/{pid}/bundle.zip` | everything in one file: the papers as they came in, the Excel file, the note, all figures and the sealed history. While the papers are still being read it holds only the papers, the history and `RESULT PENDING.txt`. A file with a covered page stays out; an administrator can add `?covered=true` | file |
| `GET /projects/{pid}/events` | server-sent events, see below | stream |
| `GET /projects/{pid}/pages` | every page and whether it is waiting, being read, read, set aside or left out | `[{id, number, name, state, problem, said_kind, image_url, width, height}]` |

## Papers and pages

| Route | Does | Returns |
|---|---|---|
| `GET /papers/{id}` | one paper with its pages and rows | `Paper` |
| `GET /pages/{id}` | one page with its rows | `{page, rows}` |
| `GET /pages/{id}/reading` | how the page was read: every step, and what every look at a figure said | `PageStory`. 409 `not_read` before that |
| `GET /pages/{id}/image` | the straightened picture. `?w=1600` smaller, `?original=1` as it was sent. A page that was set aside comes back covered | picture |
| `POST /pages/{id}` `{turn, kind, out, whole_paper, rows_missing, add_row, drop_row, item}` | a person puts a page right: turns it by 90, 180 or 270 degrees and has it read again, says which paper it is (`kind`, empty: Milaan decides), leaves it out, or says that a row of it was not read (`rows_missing`). `add_row` `{item_no, description, unit, figures: {field: "as written"}, box}` types such a row; it is checked like any other and the history says who typed it. `drop_row` takes a typed row out again. `item` `{row_id, item_no}` says which item of the agreement a row belongs to, an empty number lets Milaan decide again | `{project, pending, read_again}`. 422 `not_a_number`, `no_such_item`, `no_rows_here` |
| `POST /pages/{id}/open` | reads a page after all that was set aside as a bank or identity paper | 202 `{id, state}`. 409 `not_set_aside` |
| `GET /figures/{id}/crop` | the ink of one figure. `?pad=0.02` more around it, `?row=1` its whole row | picture |

## The bill

| Route | Does | Returns |
|---|---|---|
| `GET /projects/{pid}/bill` | every line with its result, and every check | `{lines: [BillLine], checks: [Check]}` |
| `GET /lines/{lid}` | the proof of one line | `{line, checks, figures: {id: Figure}, pages: {id: Page}}` |
| `GET /checks/{id}` | the proof of one check, also of one on the whole bill (`line` is null) | the same shape |
| `POST /lines/{lid}/decision` `{decision, reason, seen}` | engineer only. `pay` a line that passed, `hold` it, or `accept` a held or open line with a `reason` | `BillLine`. 403 `engineer_only`, 409 `still_reading`, 422 `reason_needed`. `seen` is the `version` of the line that was on the screen; if the line has changed since, 409 `line_changed` |

If the papers change after a decision, the decision falls away and the line is undecided again.

## Questions

| Route | Does | Returns |
|---|---|---|
| `GET /projects/{pid}/questions` | what a person has to look at, the most useful question first | `[Question]` |
| `GET /projects/{pid}/unreadable` | figures that the person who looked could not read. Somebody else can answer them with the route below | `[Question]` with `given_up_by` |
| `POST /questions/{qid}/answer` `{text}` or `{cannot_read: true}` | one answer. Everything that depends on it is proved again | `{settled, next, changed_lines, second_person}`. 202 with `pending: true` if that takes over a minute. 409 `already_answered` |

`second_person: true` means that the typed figure does not fit the ink. It is kept, but not used, and somebody else gets the same question without hearing of the first answer. It counts when two people agree or an engineer says so.

## Ask the file

| Route | Does | Returns |
|---|---|---|
| `POST /projects/{pid}/ask` `{question}` | a question in English, Hindi or Marathi | `Answer`: `found` places with quotes, `text`, `linked` papers, `not_found`, the `steps` of the search, and `best` against `needed` |

## What goes out

| Route | Does | Returns |
|---|---|---|
| `GET /projects/{pid}/export.xlsx` | the bill in Excel, with live sums, and links to the pages when `MILAAN_PUBLIC_URL` is an address other machines can open | file. 409 `not_ready` while the papers are still being read |
| `GET /projects/{pid}/note` | one page to whoever sent the bill: each held line and why. It starts with DRAFT and the reasons while a line is undecided, a page or an amount is unread, or a row is missing | `{html, text}`. 409 `not_ready` |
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
| `GET /system` | the state of the machine: pages waiting and failed, seconds a page, room on the disk, last backup, health | object |
| `GET /people` | demo on your own machine only: whom you can work as. Empty with real sign-in | `[{login, name, role}]` |
| `GET /quality` | what the tests of this release measured | `Quality` |
| `GET /release` | the running release with the hash of code, rules, prompts and weights | object |
| `GET /health` | database, model servers, queue, and `can_read`: false when no reader is running, so papers would only wait. No sign-in needed | object, 503 without a database |
| `GET /openapi.json` | this table for machines (OpenAPI), so a client can be generated. No sign-in needed | object |

## Signing in

| Route | Does | Returns |
|---|---|---|
| `GET /start` | before anybody is signed in: which kind of sign-in, whether the first account is still to be made, and whether this is the edition that only plays saved readings | `{auth, setup, saved}` |
| `POST /setup` `{office, name, login, password}` | the first office and its administrator. Works once | token and person, 201. 409 `already_set_up` |
| `POST /sign-in` `{login, password, keep}` | signs in for 12 hours, or for 30 days with `keep`. Six wrong passwords for one name lock it for 15 minutes | `{token, ends_at, login, name, role, is_admin, must_change}`. 401 `wrong_password`, 429 `too_many_tries` |
| `POST /session` | sets the cookie for the person in the header | `{login, name, role, is_admin, must_change}` |
| `DELETE /session` | signs out | 204 |
| `GET /me` | who is signed in | the same as above |
| `POST /me/password` `{old, new}` | another password. Every other session of this person ends | the same as above |
| `DELETE /me/sessions` | signs this person out everywhere else | `{ended}` |
| `GET /keys` | keys for other programs: your own, or all of the office for an administrator | `[{id, login, name, at, seen_at}]` |
| `POST /keys` `{name}` | a new key. It may do what you may do, and is shown once | `{id, name, key}`, 201 |
| `DELETE /keys/{kid}` | takes a key back at once | 204 |

## The office

| Route | Does | Returns |
|---|---|---|
| `GET /office` | name, what may be approved without a person, days in the bin, number of bills, the watched folder and `inbox_problem`: why nothing can be taken from it, or null | object |
| `POST /office` `{name, mode, auto_cap, auto_accept, why}` | administrator: another name; administrator who is also an engineer: what may be paid without a person, with a reason for the record | the same. 403 `not_admin` |
| `GET /office/people` | administrator: everybody in the office | `[{login, name, role, is_admin, active, must_change, at, seen_at}]` |
| `POST /office/people` `{login, name, role, is_admin}` | administrator: adds a person | `{login, first_password}`, 201. The password is shown once and has to be changed at the first sign-in |
| `POST /office/people/{login}` `{name, role, is_admin, active, new_password}` | administrator: changes a person, shuts them out, or gives a new first password | `{login, first_password}`. 409 `last_admin` |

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
