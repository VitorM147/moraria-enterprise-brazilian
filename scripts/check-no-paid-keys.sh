#!/usr/bin/env bash
# Falha se encontrar chave de API paga no .env ou no repositório (proteção de custo e de vazamento).
cd "$(dirname "$0")/.."
PAT='(ANTHROPIC_API_KEY|OPENAI_API_KEY|XAI_API_KEY|OPENROUTER_API_KEY|GEMINI_API_KEY)\s*=\s*\S+|sk-[A-Za-z0-9_-]{20,}|xai-[A-Za-z0-9]{20,}'
if grep -rEnI --exclude-dir=.git --exclude-dir=__pycache__ --exclude=check-no-paid-keys.sh "$PAT" . ; then
  echo "ERRO: chave de API encontrada. Remova — este projeto usa só assinaturas via CLI oficial."; exit 1; fi
echo "OK: nenhuma chave de API paga encontrada."
