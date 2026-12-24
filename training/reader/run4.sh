#!/bin/bash
# usage: run4.sh name start_lora steps max_seconds lr   mixed picture sizes, bent pages, real open handwriting (UoS), 2s without a foot and writing on the line (tr5), Marathi and Hindi rows, boxes and whole papers (tr6). Strips mostly as cut: the size test showed that enlarging does not help. Extra environment (DIGITS=1) is passed on
W=/opt/dlami/nvme/w; cd ~/work/research/pipeline/tune; export INIT=$2 PYTORCH_ALLOC_CONF=expandable_segments:True COST=${COST:-8200} CKPT=${CKPT:-4} COMPILE=1 EVAL=${EVAL:-500} NV=400 VAL=${VAL:-val,val2,vf,val3,val4} SHOW=50 MAX_S=$4 SIZES=${SIZES-0,0,1.25} VSIZE=${VSIZE-0} WARP=${WARP:-.35}
python3 - <<P
import json, re
for d in ('tf2',):
    L = [json.loads(l) for l in open('$W/' + d + '/index.jsonl')]
    for x in L: x['a'] = re.sub(r'<tr>(?:<td></td>)+</tr>', '', x['a'])      # a line that was left out must not be taught as an empty row
    open('$W/' + d + '/index.jsonl', 'w').write(''.join(json.dumps(x, ensure_ascii=False) + '\n' for x in L))
drop = set(open('$W/uos/drop.txt').read().split()) if __import__('os').path.exists('$W/uos/drop.txt') else set(); L = [json.loads(l) for l in open('$W/uos/index.jsonl')]; L = [x for x in L if x['g'] not in drop]
for k in ('strip', 'cell'): open('$W/uos/' + k + 's.jsonl', 'w').write(''.join(json.dumps(x, ensure_ascii=False) + '\n' for x in L if x['k'] == k)); print('uos', k, sum(x['k'] == k for x in L), 'dropped groups', sorted(drop))
P
for d in tr4 tr5 tr6; do grep '"strip"' $W/$d/index.jsonl > $W/$d/strips.jsonl; grep '"cell"' $W/$d/index.jsonl > $W/$d/cells.jsonl; done; grep '"keep"' $W/tr6/index.jsonl > $W/tr6/papers.jsonl
env -u LD_LIBRARY_PATH /opt/dlami/nvme/train/bin/python train.py $W/$1 $3 $5 $W/tr5/strips.jsonl:.24 $W/tr5/cells.jsonl:.33 $W/tf2/index.jsonl:.24 $W/tr4/cells.jsonl:.08 $W/uos/strips.jsonl:.3 $W/uos/cells.jsonl:.55 $W/tr6/strips.jsonl:.3 $W/tr6/cells.jsonl:.25 $W/tr6/papers.jsonl:.3 $W/keep/index.jsonl 2>&1 | grep --line-buffered -v -i "warn\|shards"; echo END
