# Changelog

## 0.3.0 — 05/12/2026 — o melhor dos três repositórios num só
Incorporado do **autonomous-company-zero-cost**: governança aplicada pelo código (`governance/policy.toml`
+ `avs/policy.py`), trava de cobrança (`python -m avs doctor`), remoção de segredos, conteúdo externo marcado
como dado, marcos de receita e sinais de encerramento, gitleaks e dependabot.
Incorporado do **Moraria-Works**: aprovações travadas por SHA-256 em SQLite com `BEGIN IMMEDIATE`, painel local
seguro (agora o escritório ao vivo), o conciliador de CSV como primeiro produto, scripts para Windows e testes
de concorrência.
Corrigido o que a auditoria apontou nos outros dois: cota detectada só em execução que falhou e com padrões de
cada CLI; conciliador lê arquivos do cliente em vez de CSV fixo.
Achado novo: o `--runner auto` do Paperclip troca as CLIs oficiais por `paperclip_runner` com `approve-all`;
o bootstrap agora força `--runner legacy` e o CI falha se isso acontecer.

## 0.2.1 — 04/12/2026 — correções da revisão do commit bfe723e (PR #1)
Validação de caminho, testes unitários, CI rodando no repositório privado, bootstrap governado.

## 0.2.0 — 04/12/2026
Núcleo sobre o Paperclip, 10 agentes, fase 2 ativada.
