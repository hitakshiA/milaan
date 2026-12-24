#!/bin/bash
# Milaan on a laptop: no graphics card, no Docker, no account.
#   deploy/local.sh [port]
# The screens, the sums, the rules, the questions and the search run live. Patram's readings of the sample papers were saved before; new papers need deploy/gpu.sh.
set -e; cd "$(dirname "$0")/.."; port=${1:-8080}
step() { printf '\n== %s\n' "$*"; }
command -v uv >/dev/null || { echo "uv is missing (it brings the right Python): https://docs.astral.sh/uv/getting-started/installation"; exit 1; }
command -v npm >/dev/null || { echo "Node 22 or newer is missing: https://nodejs.org"; exit 1; }
step "1 of 3  packages"; uv sync -q --extra engine
step "2 of 3  screens"; if [ ! -f web/dist/index.html ] || [ -n "$(find web/src web/index.html web/package.json -newer web/dist/index.html -print -quit)" ]; then (cd web && npm ci --no-audit --no-fund --silent && npm run build --silent >/dev/null); fi
step "3 of 3  real sample papers from the city of Bengaluru"; uv run -q python samples/fetch.py school || echo "Not here yet; the city's server mostly answers only inside India. The other samples work without it."
echo; echo "Open http://localhost:$port   (Ctrl-C stops it)"; exec uv run -q milaan demo --port "$port"
