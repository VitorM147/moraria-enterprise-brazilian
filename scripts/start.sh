#!/usr/bin/env bash
. "$(dirname "$0")/common.sh"
if curl -fs http://127.0.0.1:3100/api/health >/dev/null; then echo "Já está rodando."; exit 0; fi
# Trava de cobrança: com ANTHROPIC_API_KEY/OPENAI_API_KEY no ambiente, as CLIs cobrariam por API.
(cd "$REPO_DIR" && python3 -m avs doctor) || { echo "Corrija o ambiente antes de subir o Paperclip."; exit 1; }
mkdir -p "$PAPERCLIP_DATA/logs"
nohup paperclipai run -d "$PAPERCLIP_DATA" > "$PAPERCLIP_DATA/logs/server.out" 2>&1 &
for i in $(seq 1 60); do curl -fs http://127.0.0.1:3100/api/health >/dev/null && break; sleep 2; done
curl -fs http://127.0.0.1:3100/api/health | python3 -c "import json,sys;d=json.load(sys.stdin);print('Paperclip',d['version'],d['status'])"
echo "Painel: http://127.0.0.1:3100  (no Windows, o WSL2 encaminha localhost)"
