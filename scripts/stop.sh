#!/usr/bin/env bash
. "$(dirname "$0")/common.sh"
# O servidor pode ter subido por "run" (start.sh) ou "onboard" (install.sh).
# Só o processo node do servidor; nunca um shell que apenas mencione o comando.
pkill -f '^(\S*/)?node \S*paperclipai (run|onboard)( |$)' || true
for i in $(seq 1 20); do curl -fs http://127.0.0.1:3100/api/health >/dev/null || break; sleep 1; done
if curl -fs http://127.0.0.1:3100/api/health >/dev/null; then echo "Ainda rodando"; exit 1; fi
echo "Parado."
