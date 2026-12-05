# Autonomous Venture Studio — Zero Cost

Infraestrutura de uma empresa digital operada por agentes de IA, com o proprietário como presidente.
Orquestração: **Paperclip** (MIT, self-hosted). Força de trabalho: **Claude Code** (Claude Pro),
**Codex CLI** (ChatGPT Plus), **Grok Build** (se sua assinatura Grok incluir) e **workers determinísticos**
(código, sem LLM). Custo adicional: **R$ 0**.

> Estado: **v0.3** — fase 2 ativada (decisão 0001). Junta o melhor dos três repositórios (ver `CHANGELOG.md`).
> Validado em ambiente Linux de teste e no CI do GitHub (unitários + integração com Paperclip real). (ver `docs/TEST-REPORT.md`).
> Ainda **não** foi instalado no seu PC e nenhum agente de IA (Claude/Codex/Grok) foi executado de verdade:
> isso depende do seu login em cada CLI.

## O que já está comprovado

| Critério de sucesso (seção 14) | Situação |
|---|---|
| Paperclip funcionando | ✅ v2026.1202.0, API + UI + Postgres embutido |
| Dois agentes executando tarefas reais | ✅ Analista e Redator (determinísticos) produziram documentos |
| Transferência de tarefas entre agentes | ✅ AUT-1 → subtarefa AUT-2 atribuída e concluída pelo outro agente |
| Entregas registradas | ✅ documentos versionados nas issues + log de execução |
| Estado persiste após reinicialização | ✅ servidor e banco derrubados e religados, dados intactos |
| Falhas registradas e recuperáveis | ✅ 9 execuções com falha registradas com stderr (bugs meus no worker); corrigidas e reprocessadas |
| Ocioso sem consumo | ✅ agente acordado sem trabalho sai em ~1 s sem chamar modelo |
| Limites das assinaturas respeitados | ⏳ depende do teste no seu PC (concorrência 1 por provedor já configurada) |
| Nenhuma cobrança gerada | ✅ no teste; no seu PC depende de manter cobrança extra desligada (ver `COSTS.md`) |
| Escritório virtual com atividade verificável | ⚠️ o painel do Paperclip mostra execuções reais; "Habblaud" não foi localizado |

## Início rápido (no seu PC)

```powershell
# 1) PowerShell: diagnóstico do Windows (só leitura)
powershell -ExecutionPolicy Bypass -File scripts\inspect-windows.ps1
```
```bash
# 2) Dentro do WSL2 Ubuntu
bash scripts/install.sh          # Node 24, Paperclip fixado, telemetria desligada
bash scripts/start.sh            # sobe em 127.0.0.1:3100
python3 -m avs doctor                   # recusa se houver chave de API que cobraria
python3 scripts/bootstrap-company.py    # registra o pedido de contratação e mostra o número
python3 -m avs approvals approve <N> --by presidente
python3 scripts/bootstrap-company.py --autorizacao <N>   # cria empresa, 10 agentes e rotinas
bash tests/integration/test_handoff.sh   # repete o teste de handoff/persistência
```
Depois, faça login **você mesmo** em cada CLI (`claude`, `codex`, `grok`) — veja `RUNBOOK.md`.

## O que é código próprio deste repositório (`avs/` e `products/`, só biblioteca padrão)
| Módulo | Faz |
|---|---|
| `avs/policy.py` | lê e valida `governance/policy.toml` (aprovações, pesos, finanças, trava de cobrança) |
| `avs/approvals.py` | aprovações do presidente travadas pelo SHA-256 do material, em SQLite |
| `avs/guard.py` | recusa subir com chave de API paga no ambiente; remove segredos de textos |
| `avs/untrusted.py` | marca conteúdo externo como dado |
| `avs/quota.py` | separa cota esgotada de erro comum, por CLI, e calcula quando retomar |
| `avs/office.py` | escritório local ao vivo: `python3 -m avs office` |
| `products/conciliador` | primeiro produto: concilia vendas × extrato a partir dos CSV do cliente |

## Documentos
- `ARCHITECTURE.md` — arquiteturas A/B/C comparadas, vencedora e contingência
- `COSTS.md` — custo real e todos os pontos onde poderia surgir cobrança
- `SECURITY.md` — menor privilégio, aprovações, injeção de prompt, segredos
- `AGENTS.md` — organograma, cargos, adaptador, permissões, KPIs
- `RUNBOOK.md` — operação diária, backup, recuperação, incidentes
- `docs/RESEARCH.md` — pesquisa de ferramentas com fontes e datas
- `docs/TEST-REPORT.md` — evidências dos testes
- `docs/FINAL-REPORT.md` — relatório final (seção 15)
- `docs/decisions/` — decisões do presidente
- `company/experiments/PLAYBOOK-FASE-2.md` — ordem de trabalho até a primeira venda
