#!/usr/bin/env bash
# Backup sob demanda + espelho fora da pasta de dados. O Paperclip já faz backup horário (retenção 30 d).
. "$(dirname "$0")/common.sh"
PC db:backup
SRC="$PAPERCLIP_DATA/instances/default/data/backups"
mkdir -p "$BACKUP_MIRROR"; cp -n "$SRC"/*.sql.gz "$BACKUP_MIRROR"/ 2>/dev/null || true
# Chave de segredos locais: copie para um lugar SEGURO e fora do Git (ex.: pendrive). Não automatizado de propósito.
ls -1t "$BACKUP_MIRROR" | head -3
echo "Dica: no Windows, agende cópia de \\\\wsl$\\Ubuntu$BACKUP_MIRROR para OneDrive/Google Drive pessoal."
