#!/bin/bash
# usage: run2.sh name steps max_seconds [lr]   corrected pages (tr3): flagged 1s, flat 7s, slanted joined writing, clear slashes, 2-7 digit numbers; more cells than run1
W=/opt/dlami/nvme/w; cd ~/work/research/pipeline/tune; export PYTORCH_ALLOC_CONF=expandable_segments:True COST=8000 CKPT=0 COMPILE=1 EVAL=${EVAL:-400} NV=300 VAL=val,val2 SHOW=50 MAX_S=$3
grep '"strip"' $W/tr3/index.jsonl > $W/tr3/strips.jsonl; grep '"cell"' $W/tr3/index.jsonl > $W/tr3/cells.jsonl
env -u LD_LIBRARY_PATH /opt/dlami/nvme/train/bin/python train.py $W/$1 $2 ${4:-1e-4} $W/tr3/strips.jsonl:.6 $W/tr3/cells.jsonl:.8 $W/keep/index.jsonl 2>&1 | grep --line-buffered -v -i "warn\|shards"; echo END
