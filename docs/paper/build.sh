#!/bin/bash
# build.sh   figures from results/quality.json, then the PDF. Needs tectonic on the path (https://tectonic-typesetting.github.io)
set -e; cd "$(dirname "$0")"; python3 figures.py; tectonic milaan.tex; mv milaan.pdf ../milaan-paper.pdf; echo docs/milaan-paper.pdf
