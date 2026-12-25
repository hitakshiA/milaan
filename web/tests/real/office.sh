#!/usr/bin/env bash
# A new installation from its first minute, in a real browser against a real server: the first account, a bill, notes, approving, finishing, the bin, settings, people.
#   web/tests/real/office.sh            needs `uv sync --extra engine`, `npm ci` and `npm run build` first
set -euo pipefail
cd "$(dirname "$0")/../../.."; W=$(mktemp -d); PORT=${PORT:-8140}; PY=${PY:-.venv/bin/python}
"$PY" -m milaan.api demo-files "$W/demo" >/dev/null
MILAAN_ENGINE=fake "$PY" web/tests/real/office.py "$W/milaan-office-test" "$PORT" > "$W/server.log" 2>&1 & S=$!
trap 'P=$(head -1 "$W"/milaan-office-test/pg/postmaster.pid 2>/dev/null || true); kill $S $P 2>/dev/null || true; wait $S 2>/dev/null || true; sleep 1; rm -rf "$W"' EXIT   # the database is a process of its own
for _ in $(seq 60); do curl -sf "http://127.0.0.1:$PORT/api/health" >/dev/null && break; sleep 1; done
cd web; OFFICE="http://127.0.0.1:$PORT" DEMO_FILES="$W/demo/construction" npx playwright test -c playwright.look.config.ts --workers 1 office || { tail -20 "$W/server.log"; exit 1; }
