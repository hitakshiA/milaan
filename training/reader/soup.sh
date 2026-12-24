#!/bin/bash
# usage: soup.sh name scale lora_dir[,lora_dir...]   merge (mean of saves, or a share of the change), serve, then the same tests for every mix: made-up exams, real cells, languages
R=$1; W=/opt/dlami/nvme/w; PY=~/work/venv/bin/python; O=~/work/runs/$R; cd ~/work/research/pipeline/tune; mkdir -p $O
[ -f $W/$R/model/tuned ] || { mkdir -p $W/$R; env -u LD_LIBRARY_PATH SCALE=$2 /opt/dlami/nvme/train/bin/python merge.py $3 $W/$R/model 2>&1 | tail -1; }
docker ps -q -f name=patram | xargs -r docker rm -f >/dev/null; bash ./serve_patram.sh $W/$R/model 8000 patram_$R .85
($PY exam.py $W/val/index.jsonl $O/val.jsonl 8000 own; $PY exam.py $W/val2/index.jsonl $O/val2.jsonl 8000 own) > $O/exam.txt 2>&1; $PY ../lab/readers/ask.py $W/cells.pkl $O/cells.jsonl patram 8000 cell 48 > /tmp/$R.cells 2>&1
cat $O/exam.txt; $PY ../lab/readers/score.py $R=$O/cells.jsonl | grep -v agree
cd ../bench; $PY lang.py read ~/work/runs/lang/$R.jsonl 8000 48 > /tmp/lang_$R.log 2>&1; $PY lang.py score $R=$HOME/work/runs/lang/$R.jsonl; echo SOUP $R
