#!/bin/bash
# The whole product on one machine with an NVIDIA card of 24 GB or more, from nothing.
#   HF_TOKEN=hf_... deploy/gpu.sh [folder for the weights, 45 GB free]
# Downloads the weights, puts our tuning into Patram, names what is running, builds the images and starts everything. Safe to run again: finished steps are skipped.
set -e; cd "$(dirname "$0")/.."; mkdir -p "${1:-weights}"; export WEIGHTS=$(cd "${1:-weights}" && pwd) MILAAN_ENGINE=milaan.patram_engine:PatramEngine
step() { printf '\n== %s\n' "$*"; }
command -v docker >/dev/null || { echo "Docker is missing: https://docs.docker.com/engine/install"; exit 1; }
nvidia-smi --query-gpu=name,memory.total --format=csv,noheader || { echo "No NVIDIA card was found. To try the product without one: deploy/local.sh"; exit 1; }
tool() { docker run --rm --user "$(id -u):$(id -g)" -v "$WEIGHTS:/w" -v "$PWD/deploy:/deploy:ro" -e HF_TOKEN -e HF_HUB_OFFLINE=0 -e HF_HUB_DISABLE_TELEMETRY=1 --entrypoint python milaan-helpers "$@"; }

step "1 of 5  the small models' image"; docker build -q -t milaan-helpers helpers
step "2 of 5  weights"; tool /deploy/fetch.py /w
step "3 of 5  our tuning goes into Patram"; [ -f "$WEIGHTS/patram/tuned" ] || tool /deploy/merge_adapter.py /w/base /w/adapter /w/patram
[ -f "$WEIGHTS/weights.json" ] || python3 helpers/name_weights.py "$WEIGHTS" >/dev/null
[ -f .env ] || (umask 077; printf 'POSTGRES_PASSWORD=%s\nAPP_PASSWORD=%s\n' $(openssl rand -hex 16) $(openssl rand -hex 16) > .env)
run() { docker compose --env-file .env -f deploy/compose.yaml --profile gpu "$@"; }
step "4 of 5  images"; run build -q
step "5 of 5  start (Patram needs two to five minutes to load)"; run up -d --wait --wait-timeout 900; run ps
echo; echo "Milaan runs on http://localhost:${WEB_PORT:-8080}"; echo "The first login (prints its token once):"; echo "  docker compose --env-file .env -f deploy/compose.yaml run --rm migrate customer acme --name Acme"; echo "  docker compose --env-file .env -f deploy/compose.yaml run --rm migrate person clerk@acme --customer acme --name Clerk --role clerk"
