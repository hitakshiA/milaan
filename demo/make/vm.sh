#!/bin/bash
# DRAW_SETS on that machine names the folder with the digit sets and fonts.
# vm.sh up | run '<command>' | down : the Linux machine that holds the digit samples and fonts. MACHINE is its ssh address, for example MACHINE=me@drawing-box
D=$(cd "$(dirname "$0")/.." && pwd); H=${MACHINE:?set MACHINE to the ssh address of the Linux machine}
case $1 in
up) rsync -az --exclude=__pycache__ --exclude=papers "$D/" "$H:work/milaan-demo/";;
run) shift; ssh "$H" "cd ~/work/milaan-demo && CUDA_VISIBLE_DEVICES= OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2 nice -n 15 taskset -c ${CPUS:-6,7} $*";;
down) shift; for f in "$@"; do rsync -az --delete "$H:work/milaan-demo/$f" "$D/$(dirname "$f")/"; done;;
esac
