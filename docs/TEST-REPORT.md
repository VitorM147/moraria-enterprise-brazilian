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

## Rodada 2 — correções da revisão independente do commit `bfe723e` (04/12/2026)

A revisão deu 6,1/10 e apontou: CI pulado em repositório privado, caminho de arquivo sem validação,
ausência de testes unitários, contradição de governança no bootstrap e histórico de um commit só.

| Teste | Resultado | Evidência |
|---|---|---|
| 25 testes unitários (`tests/unit`) | ✅ | caminho com `../`, absoluto e link recusados; notas fora de 0-10 recusadas; Decimal no financeiro; temporário apagado mesmo com erro |
| Tarefa pedindo `csv: ../../../etc/passwd` | ✅ | bloqueada com o motivo no comentário, sem documento gerado |
| Bootstrap sem `--autorizacao` com agentes a criar | ✅ | recusa com código 2 |
| Bootstrap com falha simulada no meio | ✅ | trava religada (`true`) e auditoria "Contratação autorizada: 7 agente(s)" registrada |
| Bootstrap repetido sem nada a criar | ✅ | não pede autorização e não toca na trava |
| Integração completa numa instância nova | ✅ | 6 de 6 |

Achados novos durante a correção, todos corrigidos:
- o Paperclip recusa `blocked` sem `unblockDescriptor`, e o agente só pode nomear a si mesmo;
- o executor atual do Paperclip recusa `maxTurns` no adaptador do Grok (o bootstrap quebrava no Pesquisador);
- o `stop.sh` antigo podia matar o próprio shell que o chamou e não verificava se o servidor parou,
  então o teste de persistência anterior podia passar sem reinício real.

O CI (`ci.yml`) agora roda em repositório privado e executa os testes unitários e a integração completa.

## Rodada 3 — incorporação dos outros dois repositórios (05/12/2026)

| Teste | Resultado | Evidência |
|---|---|---|
| Testes unitários | ✅ 88 | política, aprovações (incl. 4 threads concorrentes), trava de cobrança, segredos, cota, conciliador, escritório com HTTP real |
| `ruff check .` (E, F, B, W, I, UP, S) | ✅ zero avisos | ruff 0.16.9 |
| Integração numa instância nova | ✅ 7 de 7 | inclui o produto conciliando os CSV de exemplo e achando a divergência de R$ -9,00 |
| Contratação de agente novo numa empresa existente | ✅ | bootstrap pediu aprovação só do Conciliador (pedido #2) e criou após aprovar |
| Escritório contra o Paperclip real | ✅ | 401 sem token, 421 com Host falso, 303 com token; salas e estados lidos do Paperclip |
| gitleaks | ⏳ | só no CI do GitHub (o ambiente de teste não permitiu executar o binário baixado) |
| `scripts/windows/*.ps1` | ❌ não testado | sem PowerShell no ambiente de teste |

Achado: o `--runner auto` do Paperclip criava os agentes de IA como `paperclip_runner` com `approve-all` e
modelo mais caro, sem verificar login. Corrigido (`--runner legacy`) e protegido no CI.
