#!/bin/bash
# The evaluation in one command. What it does, and what every word means: results/evaluate.py
#   results/reproduce.sh              from Patram's saved readings, no graphics card
#   results/reproduce.sh quick        the same without building the city bills again
#   results/reproduce.sh gpu          reads the public sets anew. On an installation: ./milaan.sh measure
set -e; cd "$(dirname "$0")/.."
command -v uv >/dev/null || { echo "uv is missing. It brings the right Python: https://docs.astral.sh/uv/getting-started/installation"; exit 1; }
exec uv run -q --with pyarrow --with scipy --with rapidfuzz --with huggingface_hub --with httpx --extra engine python results/evaluate.py "$@"
