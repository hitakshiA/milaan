#!/bin/bash
# Rebuilds the whole demo file from make/ and key/truth.py.
#   ./make.sh          everything
#   ./make.sh check    builds twice and compares every file byte by byte
# Papers are drawn on the Linux machine, which holds the digit samples (NIST SD19, UCI pen digits) and fonts. truth.py runs anywhere.
set -eo pipefail; cd "$(dirname "$0")"; PY=../.venv/bin/python; [ -x $PY ] || PY=python3; VPY='~/work/venv/bin/python'; V=make/vm.sh
hashes() { find papers perfect.json missing key -type f ! -name '.*' ! -name '*.pyc' ! -name hashes.txt | LC_ALL=C sort | xargs shasum -a 256; }
two() { CPUS=6 $V run "$1" & local a=$!; CPUS=7 $V run "$2" & local b=$!; wait $a; wait $b; }      # two jobs, one CPU each
build() {
  $PY key/truth.py | tail -1; $V up
  two "$VPY make/draw.py hand | tail -1" "$VPY make/draw.py print | tail -1"
  CPUS=6 $V run "$VPY make/finish.py"
  $V down papers key/pages.json; hashes > key/hashes.txt
}
case "${1:-all}" in
all) build;;
check) build; cp key/hashes.txt "${TMPDIR:-/tmp}/milaan_first.txt"; build; if cmp "${TMPDIR:-/tmp}/milaan_first.txt" key/hashes.txt; then echo "same bytes in both builds: $(wc -l < key/hashes.txt) files"; else exit 1; fi;;
*) echo 'usage: ./make.sh [check]'; exit 2;;
esac
