#!/usr/bin/env bash
. "$(dirname "$0")/common.sh"
pkill -f "paperclipai run" || true; sleep 5
pgrep -fa "paperclipai run" && echo "Ainda rodando" || echo "Parado."
