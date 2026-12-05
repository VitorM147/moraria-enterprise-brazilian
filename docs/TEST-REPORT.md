# Relatório de testes — 04/12/2026

**Ambiente:** VM Linux de nuvem (2 vCPU, 7 GB RAM), Node 24.23.0, Python 3.13, `paperclipai@2026.1202.0`,
Postgres embutido, usuário sem privilégios. **Não** é o seu PC. Nenhuma CLI de IA instalada → nenhum token consumido.

| # | Teste | Resultado | Evidência |
|---|---|---|---|
| 1 | Instalar e subir o Paperclip | ✅ | `/api/health` → `ok`, versão 2026.1202.0, backup horário ativo |
| 2 | Postgres embutido como root | ❌ → contornado | `initdb EACCES`: Postgres não roda como root. **Rode como usuário comum no WSL** |
| 3 | Criar empresa e 2 agentes (`process`) | ✅ | empresa AUT, agentes Analista e Redator |
| 4 | Trabalho real + entrega registrada | ✅ | AUT-1: documento `ranking` (5 oportunidades pontuadas pela matriz da seção 16.8) |
| 5 | Handoff entre agentes | ✅ | Analista criou AUT-2 atribuída ao Redator; Redator leu o ranking e publicou `memo` |
| 6 | Falhas registradas | ✅ | 9 execuções com falha (bugs meus: campo ausente na inbox; status sem revisor; documento sem revisão-base), cada uma com stderr no log |
| 7 | Recuperação de tarefa | ✅ | após correção, AUT-1 reprocessada até `done` sem duplicar subtarefa |
| 8 | Governança | ✅ | Paperclip recusou (422) "em revisão" sem revisor e (409) contratação direta após exigir aprovação |
| 9 | Ociosidade | ✅ | agente acordado sem trabalho terminou em ~1 s, 0 tokens |
| 10 | Persistência após reinício | ✅ | servidor e Postgres derrubados e religados 6 vezes; issues e documentos intactos |
| 11 | Backup + restauração | ✅ (após ajuste) | 1ª tentativa: "out of shared memory"; com `max_locks_per_transaction=1024` restaurou e a issue criada após o backup (AUT-5) desapareceu |
| 12 | COO e Financeiro determinísticos | ✅ | relatórios `fila` e `financeiro`; lucro 17,40 = 19,90 − 2,50; pendente e projeção fora da receita |
| 13 | `bootstrap-company.py` | ✅ | 10 agentes, hierarquia correta, fase 2 pausada, 3 rotinas; 2ª execução não duplicou |
| 14 | Rotina → tarefa → agente | ✅ | rotina "Relatório de fila" disparada gerou AVS-1, concluída pelo COO |
| 15 | Agentes de IA sem CLI | ✅ (esperado) | ficam `paused`/`verifying` até o teste de configuração passar |
| 16 | `tests/integration/test_handoff.sh` | ✅ | "TODOS OS TESTES PASSARAM" (5/5) |
| 17 | Execuções totais na empresa de teste AUT | — | 14 execuções: 5 sucesso, 9 falha; 0 tokens; custo US$ 0 |

## Não testado (depende do seu PC ou das suas contas)
- Claude Code, Codex CLI e Grok Build executando tarefas via Paperclip.
- Consumo real de cota por tarefa (base para subir a concorrência).
- WSL2 no seu hardware, `paperclipai service install` no Windows/WSL.
- Workflow `radar.yml` no GitHub (a API do HN não era acessível deste ambiente).
- Fluxo semiautomático do Grok Bot.
- Tailscale/acesso pelo celular.
