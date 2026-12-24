# Milaan screens

React, TypeScript and Vite. The only runtime packages are React and two bundled fonts; nothing is loaded from the internet.

## Sample mode (no server)

    npm install
    npm run dev:mock        # http://localhost:5173

It follows `demo/STORY.md`. All pages are drawn by `scripts/make-fixtures.mjs`, none is a real document. The top bar says "Sample data". Changes last until the page is reloaded.

To see other states, put one of these before the `#` in the address:
`?mockfail=bill` (calls to that route fail), `?mockslow=1` (loading), `?mockempty=1` (no projects).

## Real mode

    # in milaan/: a server with a stand-in reader, or `milaan serve` for the real one
    .venv/bin/milaan demo --port 8000

    # in milaan/web/
    MILAAN_API=http://127.0.0.1:8000 npm run dev

Or let the server give out the screens: `npm run build`, then `milaan serve --web web/dist`.
The real build holds no sample data. With `MILAAN_AUTH=token` the screens ask for an access code. Otherwise you pick a person in the top bar.

## Keys

| Where | Keys |
|---|---|
| Bill | up, down, Enter opens the proof, `/` search, Esc clears |
| Proof | `[` `]` line before and after, `j` `k` next and last check, `P` `H` `A` pay, hold, accept (engineer), Esc back |
| Questions | `1` `2` pick, type a number and Enter, `?` can't read |
| Page | `[` `]` turn the page, Esc back |

## Checks

    npm run check                       # types
    npx playwright test                 # the walk, in sample mode, uses the installed Chrome
    npm run shots                       # pictures into shots/
    AXE=/path/to/axe.min.js npx playwright test tests/axe.spec.ts

Against a running server (`milaan demo-files FOLDER` makes the files):

    DEMO_FILES=FOLDER/construction MILAAN_API=http://127.0.0.1:8000 npx playwright test -c playwright.real.config.ts server
    SIGNIN_CODE=... MILAAN_API=... npx playwright test -c playwright.real.config.ts signin     # server with MILAAN_AUTH=token

`npm run types` writes `src/types.ts` from `milaan/types.py`. `npm run fixtures` draws the sample pages again.
The routes are in `docs/API.md`.
