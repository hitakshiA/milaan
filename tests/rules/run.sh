#!/bin/sh
# Runs all rule tests in four parts at once. From the milaan folder: sh tests/rules/run.sh
cd "$(dirname "$0")/../.." || exit 1
U="uv run --no-project --python 3.13 --with pydantic --with pytest --with hypothesis --with scipy --with opencv-python-headless python -m pytest -q -p no:cacheprovider"
out="${TMPDIR:-/tmp}/milaan-rules-tests"; mkdir -p "$out"   # overwritten by the next run
part() { name=$1; shift; $U "$@" >"$out/$name" 2>&1; echo $? >"$out/$name.code"; }
P=tests/rules/test_properties.py
part a tests/rules --ignore=$P &
part b $P -k "money or order" &
part c $P -k "removing" &
part d $P -k "not money and not order and not removing" &
wait
bad=0
for n in a b c d; do tail -n "${TAIL:-25}" "$out/$n"; [ "$(cat "$out/$n.code")" = 0 ] || bad=1; done
exit $bad
