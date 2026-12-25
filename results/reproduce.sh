#!/bin/bash
# Makes the numbers in docs/RESULTS.md again.
#   results/reproduce.sh          no graphics card, no downloads except the packages. The samples and the receipts go through proofs, rules and scores again from Patram's saved
#                                 readings. The forty bills are counted again figure by figure. The search, the damaged pages and the hidden orders are printed from what the tests wrote down
#   results/reproduce.sh gpu      reads the public sets anew with a running Patram, then the same. Needs a running Milaan (./milaan.sh setup) and about 10 GB for the sets
#                                 PATRAM=http://127.0.0.1:8000  HELPERS=http://127.0.0.1:8100
set -e; cd "$(dirname "$0")/.."; R=results/raw/cord; step() { printf '\n== %s\n' "$*"; }
py() { uv run -q --with pyarrow --with scipy --with rapidfuzz --with huggingface_hub --extra engine python "$@"; }

if [ "$1" = gpu ]; then
  export MILAAN_BENCH=${MILAAN_BENCH:-$HOME/.cache/milaan-bench}; P=${PATRAM:-http://127.0.0.1:8000}; P=${P#http://}; H=${HELPERS:-http://127.0.0.1:8100}; N=$MILAAN_BENCH/new; mkdir -p "$N"
  step "public sets"; py results/bench/get.py all
  step "receipts: three looks and one plain reading of each"; for x in dev held; do py results/bench/cord.py read "$N/$x.jsonl" "$P" 0 48 $x; py results/bench/cord.py plain "$N/$x.jsonl" "$P" 48 $x; done; R=$N
  step "languages"; py results/bench/lang.py read "$N/lang.jsonl" "${P##*:}" 48; py results/bench/lang.py score tuned="$N/lang.jsonl"
  step "search among 8,561 pages"; py results/bench/ohr_read.py "$N/ohr.jsonl" "${P##*:}" 30 48; rm -f "$N/search.jsonl"; py results/bench/ohr_search.py "$H" "$N/search.jsonl" tuned="$N/ohr.jsonl" only="$N/ohr.jsonl" far=1
fi

step "the sample files against their answer keys"; py tests/score_samples.py
step "receipts: proof, equal looks, certainty"; for x in dev held; do py results/bench/cord.py score "$R/$x.jsonl" $x; done
step "the second tier: bar chosen on the practice part, counted once on the held part"; for a in .01 .02 .005; do py results/bench/cord.py tier "$R/dev.jsonl" "$R/held.jsonl" $a; done
step "forty bills nobody had seen, and fourteen loose pages, counted again figure by figure"; py results/city/table.py
step "search, damaged pages, orders hidden on the paper"; py results/tables.py
step "one file for the Quality screen and the tables"; py results/build.py
