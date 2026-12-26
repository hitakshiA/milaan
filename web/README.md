# Milaan screens

React, TypeScript and Vite, built into plain files that Milaan's web server hands out. Nothing is loaded from the internet: fonts and icons are part of the build.

There are three builds of the same code. `npm run build:site` needs a recording first: start a server (`./milaan.sh try`), then `python samples/record.py http://127.0.0.1:8080` from the folder above writes every answer of it to `replay/public/`. That folder is not in the repository.

| Command | What it is |
|---|---|
| `npm run build` | what an installation gets. It has no pages that advertise Milaan and opens at the setup or the sign-in |
| `npm run build:site` | the website: the same screens over saved results, with a page in front that explains Milaan. No server and no graphics card behind it |
| `npm run dev:mock` | for working on the screens without a server: a drawn sample file at http://localhost:5173, changes last until the page is loaded again |

## Work on the screens

    npm ci
    npm run dev:mock                                        # without a server
    MILAAN_API=http://127.0.0.1:8000 npm run dev            # against a server, for example `./milaan.sh try 8000`

Other states of the sample file: put one of these before the `#` in the address. `?mockfail=bill` makes calls to that route fail, `?mockslow=1` shows loading, `?mockempty=1` has no bills, `?mockodd=questions` sends something no screen understands.

After a change of a picture or a question in `src/assets/story`, `uv run scripts/site-assets.py` makes the light copies the website loads.

| Folder | What is in it |
|---|---|
| `src/views` | one file for each screen, `welcome/` for the page of the website |
| `src/ui` | parts used by several screens: the shell, the page viewer, the command list |
| `src/kit` | parts adapted from open libraries, each with its source and licence in [NOTICE.md](src/kit/NOTICE.md) |
| `src/lib` | the calls to the server, live updates, money and dates |
| `src/mock` | the drawn sample file, never part of an installation |

`src/types.ts` is written from `milaan/types.py` by `npm run types`; don't edit it. The routes are in [docs/API.md](../docs/API.md).

## Checks

    npm run check                                           # types
    npx playwright test                                     # a walk through every screen, and axe for accessibility, in light and dark
    npm run build && tests/real/office.sh                   # a new installation against a real server, from the first account to the bin
    npm run shots                                           # pictures of every screen into shots/

The tests use the Chrome on your machine. `BROWSER_CHANNEL=chromium` takes the one of Playwright (`npx playwright install chromium`).

Keys for each screen stand under **Settings, Keyboard**, or press `?`.
