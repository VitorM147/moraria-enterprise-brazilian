# Agentes

Cada agente tem um arquivo em `company/agents/<slug>.json` (payload de criação no Paperclip: cargo, superior,
adaptador, workspace, timeout, concorrência 1, sem permissão de contratar) e, se usa LLM, um prompt de sistema
em `company/prompts/<slug>.md` (missão, regras invioláveis, ferramentas, KPIs, critério de conclusão, escalonamento).

**Fase atual: 2** (ativada pelo presidente em 04/12/2026 — ver `docs/decisions/0001-ativar-fase-2.md`).
Ativos: CEO, COO, CTO, Engenheiro de Software, Pesquisador, Comercial, Marketing, Analista Financeiro, Auditor.
**Fase 3** (criado pausado): DevOps — liga na primeira venda.

| Agente | Cargo | Superior | Adaptador | Fase | Missão |
|---|---|---|---|---|---|
| CEO | Chief Executive Officer | Presidente | `claude_local` | 1 | Transformar capacidade de IA em receita verificável, gerindo o portfólio de até 5 experimentos. |
| COO | Chief Operating Officer (determinístico) | ceo | `process` | 1 | Distribuir tarefas, detectar bloqueios e prazos por regras em código, sem LLM. |
| CTO | Chief Technology Officer | ceo | `claude_local` | 2 | Arquitetura, reutilização de componentes e revisão técnica. |
| Engenheiro de Software | Engenheiro de software | cto | `codex_local` | 1 | Construir produtos, scripts e automações com testes. |
| Engenheiro DevOps | Engenheiro DevOps | cto | `codex_local` | 3 | Infraestrutura, CI, backups e monitoramento. |
| Pesquisador de Mercado | Pesquisador de mercado | ceo | `grok_local` | 1 | Encontrar demanda real com fontes, datas e evidência de disposição de pagamento. |
| Especialista Comercial | Especialista comercial | ceo | `claude_local` | 2 | Ofertas, propostas e roteiros de prospecção personalizados (envio só com aprovação). |
| Especialista em Marketing | Especialista em marketing | ceo | `claude_local` | 2 | Posicionamento, páginas de venda e conteúdo orgânico. |
| Analista Financeiro | Analista financeiro (determinístico) | ceo | `process` | 1 | Livro-caixa e indicadores da seção 16.11 calculados por código. |
| Auditor de Qualidade e Segurança | Diretor de Auditoria e Riscos | ceo | `codex_local` | 1 | Contestar hipóteses, revisar entregas e bloquear riscos. Usa modelo diferente do construtor. |

## Por que cada provedor
- **Codex (`codex_local`)** — engenharia, DevOps e auditoria. Regra: quem revisa usa modelo diferente de quem
  construiu. Entrega feita por Claude → Auditor (Codex). Entrega feita por Codex → revisão pelo CTO (Claude).
- **Claude (`claude_local`)** — estratégia, CEO, revisão técnica, textos comerciais.
- **Grok (`grok_local`)** — pesquisa de mercado com busca web. Exige Grok Build (SuperGrok ou X Premium+). Sem isso,
  o Pesquisador cai para `claude_local` (troque o `adapterType` no JSON) e o Grok Bot entra pelo fluxo semiautomático
  descrito em `RUNBOOK.md`.
- **`process`** — tudo que não precisa de IA: fila, finanças, pontuação, relatórios.

## Permissões padrão (todas)
- `canCreateAgents: false`, `canCreateSkills: false` — contratar e criar skills exige você.
- `heartbeat.enabled: false` — acordam só por evento (atribuição, comentário, rotina).
- `maxConcurrentRuns: 1`.
- Empresa com `requireBoardApprovalForNewAgents: true`. O bootstrap só cria agente com um pedido aprovado
  (`python3 -m avs approvals approve N`) travado pelo hash da lista exata de agentes; religa a trava ao
  terminar (mesmo em erro) e registra a tarefa "Contratação autorizada".

## Rotina do CEO (seção 16.13)
Uma rotina semanal (segunda, 09:00) cria a issue "Ciclo executivo" para o CEO, que precisa: ler os relatórios do
COO e do financeiro (gerados antes por código), reavaliar o portfólio pela matriz de `company/workers/analyst.py`,
encerrar o que bateu critério de abandono e abrir no máximo 2 pedidos de aprovação com recomendação clara.
