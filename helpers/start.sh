#!/bin/bash
# helpers/start.sh [--finder weights.pth] [--search folder] [--port 8100]   the small models beside Patram
cd "$(dirname "$0")"; exec env LD_LIBRARY_PATH= HF_HUB_OFFLINE=1 ${HELP_PY:-/opt/dlami/nvme/help/bin/python} server.py "$@"
