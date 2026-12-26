#!/bin/bash
# The evaluation in one command. What it does, and what every word means: results/evaluate.py
#   results/reproduce.sh              from Patram's saved readings, no graphics card
#   results/reproduce.sh quick        the same without building the city bills again
#   results/reproduce.sh gpu          a running Patram reads the public sets and the damaged pages anew. The city bills and the sample files are still counted from the saved readings. On an installation: ./milaan.sh measure
#   results/reproduce.sh gpu city     reads the city bills anew as well, with today's code
# The exit code is 1 when a step fails. Without a graphics card also when a number differs from results/numbers.json by more than another kind of processor explains, is missing or is new, or when a sentence of the texts says something else
set -e; cd "$(dirname "$0")/.."
command -v uv >/dev/null || { echo "uv is missing. It brings the right Python: https://docs.astral.sh/uv/getting-started/installation"; exit 1; }
exec uv run -q --with pyarrow --with scipy --with rapidfuzz --with huggingface_hub --with httpx --extra engine python results/evaluate.py "$@"
