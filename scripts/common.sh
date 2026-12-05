# Variáveis comuns. Ajuste no .env (copiado de .env.example).
set -euo pipefail
REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
[ -f "$REPO_DIR/.env" ] && set -a && . "$REPO_DIR/.env" && set +a
export PAPERCLIP_VERSION="${PAPERCLIP_VERSION:-2026.1202.0}"
export PAPERCLIP_DATA="${PAPERCLIP_DATA:-$HOME/.paperclip-avs}"
export COMPANY_HOME="${COMPANY_HOME:-$REPO_DIR}"
export BACKUP_MIRROR="${BACKUP_MIRROR:-$HOME/avs-backups}"
export PAPERCLIP_TELEMETRY_DISABLED=1 DO_NOT_TRACK=1
export NVM_DIR="$HOME/.nvm"; [ -s "$NVM_DIR/nvm.sh" ] && . "$NVM_DIR/nvm.sh" >/dev/null
PC() { paperclipai "$@" -d "$PAPERCLIP_DATA"; }
CONFIG="$PAPERCLIP_DATA/instances/default/config.json"
