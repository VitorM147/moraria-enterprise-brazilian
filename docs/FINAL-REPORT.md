# Relatório final — v0.1 (04/12/2026)

## Arquitetura vencedora
**C — Híbrida.** Paperclip no seu PC (WSL2) como sistema operacional da empresa; Claude Code, Codex CLI e
Grok Build como força de trabalho via login oficial; workers em Python para tudo que não exige IA;
GitHub público para tarefas determinísticas 24/7. **Contingência:** VM Oracle Always Free (sem upgrade de conta).

## Justificativa técnica
As três assinaturas só podem ser usadas, sem custo e dentro das regras, por meio das CLIs oficiais logadas por você.
Isso amarra o trabalho com IA à máquina onde o login está. A híbrida aceita esse fato em vez de fingir que existe
LLM 24/7 grátis: o que precisa de IA roda quando o PC está ligado; o que é código roda sempre.

## Ferramentas
- **Selecionadas:** Paperclip 2026.1202.0, Claude Code, Codex CLI, Grok Build (se incluso), Python, Node 24,
  WSL2, GitHub Actions (repo público), Tailscale (opcional).
- **Descartadas:** Habblaud (não localizado), OpenClaw e OpenCode com Claude (assinatura não cobre harness de terceiros),
  CrewAI/LangGraph/AutoGen (pedem API paga), n8n (redundante), Ollama (reserva), Supabase/HF Spaces/Cloudflare/GCP
  (não servem para processo contínuo). Detalhes em `docs/RESEARCH.md`.

## Custo mensal real
**R$ 0 adicional.** Pontos de risco e travas em `COSTS.md`.

## Funcionalidades comprovadas (ambiente de teste)
Orquestração, 2+ agentes trabalhando, handoff, documentos registrados, falhas registradas e recuperadas,
governança bloqueando ações sem dono, ociosidade sem consumo, persistência, backup e restauração, bootstrap de
10 agentes com hierarquia, rotinas agendadas. Ver `docs/TEST-REPORT.md`.

## Ainda não verificado
Execução real de Claude/Codex/Grok via Paperclip; consumo de cota por tarefa; seu hardware/WSL; workflow de radar;
Grok Bot; Tailscale. Nenhuma receita foi gerada e nenhuma oportunidade foi validada com evidência de pagamento.

## Riscos
1. **Política de assinaturas instável** (Anthropic mudou a regra 3× em 2026). Mitigação: revisão mensal, roteamento
   por provedor, workers sem IA.
2. **Cotas pequenas** do Pro/Plus: poucos ciclos de agente por dia. Mitigação: concorrência 1, eventos, código primeiro.
3. **PC desligado** = sem trabalho de IA. Mitigação: serviço automático no boot; contingência Oracle.
4. **Injeção de prompt** em pesquisa web. Mitigação: pesquisador sem escrita externa, auditor, aprovações.
5. **Expectativa de receita:** infraestrutura não gera dinheiro sozinha — o gargalo real será distribuição e venda.

## Estratégia 24/7 sem VPS paga
- 24/7 de verdade: GitHub Actions (radar, coletas, CI) em repo público + Grok Bot (que roda na nuvem da xAI).
- "Quase 24/7": PC ligado com Paperclip como serviço, sem suspensão nas horas que você escolher.
- Plano B: Oracle Always Free, se você criar a conta.

## Plano de expansão
| Fase | Gatilho para avançar | O que liga |
|---|---|---|
| 1 | instalar + logins + teste passando | CEO, COO, Eng., Pesquisador, Financeiro, Auditor |
| 2 (**ativa** desde 04/12/2026 por decisão do presidente) | 2 semanas de medição de cota + 1 experimento com evidência de interesse | CTO, Comercial, Marketing |
| 3 | primeira venda | DevOps, squads por produto, skills auditadas |
| 4 | R$ 2.000/mês de lucro comprovado | propostas de reinvestimento (só com sua aprovação) |

## Posição do CEO (contestação, seção 17.11)
Recomendo **não** ligar os 10 agentes de uma vez. Com Pro + Plus, o limite é a cota, não a máquina; mais agentes
dividiriam a mesma cota e gerariam mais tarefas, não mais receita. O primeiro marco que importa é **uma venda**.
Proposta: ligar a fase 1 e abrir **um único experimento comercial** de Horizonte 1 (venda rápida, produto digital,
plataforma que cobra só por venda). O ranking de teste em `company/data/exemplo-oportunidades.csv` usa notas
ilustrativas — **não é validação**; o primeiro trabalho real do Pesquisador é substituí-las por evidências.

## Decisões que dependem de você
1. Rodar `inspect-windows.ps1` e me mandar o resultado.
2. Confirmar o plano Grok que você tem (SuperGrok / X Premium+ / outro) — define se o Pesquisador usa Grok Build.
3. Autorizar a criação de 2 repositórios no seu GitHub: `avs-company` (privado, este código) e `avs-radar` (público).
4. Escolher o primeiro experimento comercial depois que o Pesquisador trouxer as fichas com evidência.
5. Mandar o link do Habblaud, se quiser que eu avalie a integração.
