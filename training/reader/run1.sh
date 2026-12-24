#!/bin/bash
# usage: run1.sh name steps max_seconds [lr]   made-up strips, a share of cells, ordinary pages
W=/opt/dlami/nvme/w; cd ~/work/research/pipeline/tune; export PYTORCH_ALLOC_CONF=expandable_segments:True COST=9000 CKPT=0 COMPILE=1 EVAL=150 NV=150 SHOW=25 MAX_S=$3
[ -n "$F16" ] && export F16VIT=1
grep '"strip"' $W/tr1/index.jsonl > $W/tr1/strips.jsonl; grep '"cell"' $W/tr1/index.jsonl > $W/tr1/cells.jsonl
env -u LD_LIBRARY_PATH /opt/dlami/nvme/train/bin/python train.py $W/$1 $2 ${4:-1e-4} $W/tr1/strips.jsonl $W/tr1/cells.jsonl:.35 $W/keep/index.jsonl 2>&1 | grep --line-buffered -v -i "warn\|shards"; echo END
