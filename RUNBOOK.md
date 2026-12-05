# Runbook

## Instalação (uma vez)
1. **Windows (PowerShell):** `powershell -ExecutionPolicy Bypass -File scripts\inspect-windows.ps1 > inspecao.txt`
   e me mande o `inspecao.txt`. Se o WSL não estiver instalado: `wsl --install -d Ubuntu` (pede reinício).
2. **WSL Ubuntu:**
   ```bash
   git clone <seu-repo> ~/avs && cd ~/avs && cp .env.example .env
   bash scripts/install.sh && bash scripts/start.sh
   python3 scripts/bootstrap-company.py          # mostra PEDIDO=<N>
   python3 -m avs approvals approve <N> --by presidente
   python3 scripts/bootstrap-company.py --autorizacao <N>
   bash tests/integration/test_handoff.sh      # deve terminar em "TODOS OS TESTES PASSARAM"
   ```
3. **Login das IAs — você faz, eu nunca vejo as credenciais:**
   ```bash
   npm i -g @anthropic-ai/claude-code @openai/codex
   claude        # entre com a conta Claude Pro; saia com /exit
   codex         # entre com a conta ChatGPT Plus
   # Grok Build (só se tiver SuperGrok ou X Premium+): instalador em https://x.ai/cli ; depois: grok
   ```
4. No painel (http://127.0.0.1:3100) abra cada agente de IA → **Configuration → Test**. Passou? `Resume`.
   Os agentes de IA ficam pausados até esse teste passar (comportamento do Paperclip, visto no teste).
5. **Travas de custo:** Claude → Settings → Usage: *extra usage* **desligado**. ChatGPT: não comprar créditos.

## Operação diária
| Quando | O quê |
|---|---|
| Automático, dias úteis 08:40 | COO gera relatório de fila (código, sem IA) |
| Automático, segunda 08:45 | Financeiro gera relatório (código, sem IA) |
| Automático, segunda 09:10 | CEO roda o ciclo executivo (Claude) |
| Você, quando quiser | Painel → **Inbox/Approvals**: aprovar, rejeitar, pedir revisão |
| Você, ao vender | Adicionar linha em `company/data/ledger.csv` (tipo `recebido`, `taxa`…) |

Para dar trabalho: crie uma issue e atribua ao agente (ou ao CEO, que delega). Agentes de IA não acordam sozinhos.

## Grok Bot — fluxo semiautomático (sem API)
1. Crie no GitHub a etiqueta `grok-research` no repo público.
2. O Pesquisador (ou você) abre uma issue com essa etiqueta contendo a pergunta de pesquisa.
3. No Grok Bot, ensine por demonstração uma tarefa recorrente: "abrir issues com a etiqueta grok-research,
   pesquisar, responder num comentário com fontes e datas, trocar a etiqueta para `grok-done`".
   O Grok Bot entra no site com a conta que você autorizar — **conceda acesso só a esse repositório**.
4. A rotina de pesquisa no Paperclip lê as issues `grok-done` (via `git pull`/navegador) e cria a tarefa de validação.
Não testado ainda — depende do seu plano Grok e de você configurar o Grok Bot.

## Cota esgotada
Sintoma: execução falha com mensagem de limite. Ação automática: a issue fica registrada com o erro.
Ação sua (até automatizarmos): `paperclipai issue update <ID> --status todo -d $PAPERCLIP_DATA` depois do reset
(Claude e Codex mostram o horário de reset no próprio CLI: `/status`).

## Backup e recuperação
- Automático: backup do banco a cada 60 min, retenção 30 dias (`$PAPERCLIP_DATA/instances/default/data/backups`).
- Manual + espelho: `bash scripts/backup.sh`. Copie também `.../secrets/master.key` para local seguro **fora do Git**.
- Restaurar: `bash scripts/restore.sh [arquivo]` (pede para digitar RESTAURAR; faz backup do estado atual antes).
  Requer `max_locks_per_transaction = 1024` (o `install.sh` configura; sem isso o restore falha com
  "out of shared memory", como aconteceu no teste).

## Incidentes
| Problema | Diagnóstico | Correção |
|---|---|---|
| Painel não abre | `curl 127.0.0.1:3100/api/health` | `bash scripts/start.sh`; log em `$PAPERCLIP_DATA/logs/server.out` |
| Agente falhando | `paperclipai issue runs <ID> -d $PAPERCLIP_DATA` e o `.ndjson` em `data/run-logs` | corrigir, `issue update --status todo` |
| Agente em loop | painel → Pause no agente | revisar prompt/limites; `maxTurnsPerRun` |
| PC reiniciou | — | `bash scripts/start.sh` (ou `paperclipai service install` para subir sozinho) |

## Acesso pelo celular (opcional)
Instale Tailscale no Windows e no celular; refaça o onboarding com `--bind tailnet`. Nunca exponha a porta 3100 na internet.

> O radar (`radar/` + `.github/workflows/radar.yml`) só roda grátis num repositório **público**. Se este repositório
> for privado, copie essas duas pastas para um repo público separado (ex.: `avs-radar`); o workflow se desliga sozinho em repo privado.
