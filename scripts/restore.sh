#!/usr/bin/env bash
# Restaura um backup. Uso: bash scripts/restore.sh [arquivo.sql.gz]  (padrão: o mais recente)
. "$(dirname "$0")/common.sh"
F="${1:-$(ls -1t "$PAPERCLIP_DATA"/instances/default/data/backups/*.sql.gz | head -1)}"
echo "Vou restaurar: $F  — dados posteriores a esse backup serão perdidos."
read -r -p "Digite RESTAURAR para confirmar: " ok; [ "$ok" = "RESTAURAR" ] || exit 1
PC db:backup >/dev/null && echo "Backup de segurança do estado atual criado."
# O Postgres embutido precisa estar no ar; o servidor é reiniciado depois.
bash "$(dirname "$0")/start.sh" >/dev/null
node "$(dirname "$0")/restore.mjs" "$F"
bash "$(dirname "$0")/stop.sh" >/dev/null; bash "$(dirname "$0")/start.sh"
