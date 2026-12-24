#!/bin/bash
# usage: run3.sh name start_lora steps max_seconds [lr]   go on from a saved LoRA; adds pages without row lines (tf). Shares are set so one pass is about 2,600 steps
W=/opt/dlami/nvme/w; cd ~/work/research/pipeline/tune; export INIT=$2 PYTORCH_ALLOC_CONF=expandable_segments:True COST=8000 CKPT=4 COMPILE=1 EVAL=${EVAL:-400} NV=300 VAL=val,val2,vf SHOW=50 MAX_S=$4
python3 - <<P
import json, re
for d in ('tf', 'vf'):      # a line that was left out must not be taught as an empty row
    L = [json.loads(l) for l in open('$W/' + d + '/index.jsonl')]; k = 0
    for x in L: a = re.sub(r'<tr>(?:<td></td>)+</tr>', '', x['a']); k += a != x['a']; x['a'] = a
    open('$W/' + d + '/index.jsonl', 'w').write(''.join(json.dumps(x, ensure_ascii=False) + '\n' for x in L)); print(d, len(L), 'pages, empty rows removed on', k)
P
for d in tr3 tr4; do grep '"strip"' $W/$d/index.jsonl > $W/$d/strips.jsonl; grep '"cell"' $W/$d/index.jsonl > $W/$d/cells.jsonl; done
env -u LD_LIBRARY_PATH /opt/dlami/nvme/train/bin/python train.py $W/$1 $3 ${5:-7e-5} $W/tf/index.jsonl:.44 $W/tr4/strips.jsonl:.37 $W/tr4/cells.jsonl:.45 $W/keep/index.jsonl 2>&1 | grep --line-buffered -v -i "warn\|shards"; echo END
