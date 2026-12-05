#!/usr/bin/env bash
# Instala dependências gratuitas no WSL2 Ubuntu. Idempotente. Não pede nem grava credenciais.
. "$(dirname "$0")/common.sh"
grep -qi microsoft /proc/version || echo "Aviso: não parece WSL2; seguindo mesmo assim."
sudo apt-get update -y && sudo apt-get install -y git python3 jq curl ca-certificates
if ! command -v node >/dev/null || [ "$(node -p 'process.versions.node.split(".")[0]')" -lt 24 ]; then
  curl -fsSL https://raw.githubusercontent.com/nvm-sh/nvm/v0.40.3/install.sh | bash
  . "$NVM_DIR/nvm.sh"; nvm install 24; nvm alias default 24
fi
npm install -g "paperclipai@${PAPERCLIP_VERSION}"
paperclipai --version
# Primeira configuração: loopback, sem serviço, sem iniciar
if [ ! -f "$CONFIG" ]; then
  nohup paperclipai onboard --yes --no-install-service -d "$PAPERCLIP_DATA" > /tmp/paperclip-onboard.log 2>&1 &
  for i in $(seq 1 90); do curl -fs http://127.0.0.1:3100/api/health >/dev/null && break; sleep 2; done
  pkill -f "paperclipai onboard" || true; sleep 5
fi
# Telemetria desligada também no arquivo de config
python3 - "$CONFIG" <<'PY'
import json,sys; p=sys.argv[1]; c=json.load(open(p))
c["telemetry"]={"enabled":False}; c.setdefault("auth",{})["disableSignUp"]=True
json.dump(c,open(p,"w"),indent=2)
PY
# Restauração de backups grandes precisa de mais locks (comprovado no teste)
PGCONF="$PAPERCLIP_DATA/instances/default/db/postgresql.conf"
[ -f "$PGCONF" ] && ! grep -q "^max_locks_per_transaction" "$PGCONF" && echo "max_locks_per_transaction = 1024" >> "$PGCONF"
mkdir -p "$COMPANY_HOME/workspaces" "$BACKUP_MIRROR"
for s in ceo cto eng devops pesquisa comercial marketing auditor; do mkdir -p "$COMPANY_HOME/workspaces/$s"; done
echo "OK. Próximo: bash scripts/start.sh"
echo "CLIs de IA (opcional agora, você faz o login): npm i -g @anthropic-ai/claude-code @openai/codex ; Grok Build: ver https://x.ai/cli"
