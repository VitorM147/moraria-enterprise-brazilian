# Arquitetura

## Fatos que decidem a arquitetura (verificados em dez/2026)

1. **As assinaturas só trabalham onde você está logado.** Claude Pro, ChatGPT Plus e SuperGrok não dão API grátis.
   O uso legítimo é rodar as CLIs oficiais (`claude`, `codex`, `grok`) logadas com sua conta. O Paperclip
   chama essas CLIs localmente (adaptadores `claude_local`, `codex_local`, `grok_local`).
2. **Claude:** a página oficial (atualização de 07/10/2026) diz que `claude -p`/Agent SDK em planos ainda consomem
   os limites da assinatura; créditos mensais de API foram dados só a Max/Ultra/Team, não ao Pro. Essa regra
   mudou 3 vezes em 2026 → tratar como **instável** e revisar mensalmente.
3. **Codex:** incluso no Plus com janela de 5 h + limite semanal; a OpenAI recomenda API key para CI
   (compartilhado). Uso local com login ChatGPT é o caminho permitido.
4. **Grok Bot** não tem API pública; roda num computador na nuvem da xAI. **Grok Build** (CLI) é oficial
   para SuperGrok e X Premium+ e é suportado pelo Paperclip.
5. **Oracle Always Free:** a cota Ampere A1 publicada caiu para 1.500 OCPU-h/9.000 GB-h por mês
   (≈2 OCPU/12 GB contínuos) segundo relatos de jun–out/2026; exige cartão; capacidade frequentemente esgotada.
6. **GitHub Actions:** gratuito e ilimitado em repositório **público** com runners padrão; privado tem cota.

Conclusão: o "cérebro" (LLM) só roda de graça e legalmente **onde as CLIs estão logadas**. Operação 24/7
de verdade só é possível para trabalho **determinístico**. Não existe forma legítima de ter LLM 24/7 grátis
sem seu PC ou uma VM gratuita ligada.

## Comparação

| Critério | A — Local (WSL2) | B — Cloud grátis | C — Híbrida |
|---|---|---|---|
| Custo real | R$ 0 (energia do PC) | R$ 0 se tudo der certo; Oracle exige cartão | R$ 0 |
| Disponibilidade | Só com PC ligado | 24/7 (se conseguir VM A1) | LLM com PC ligado; jobs determinísticos 24/7 |
| CPU/RAM | Do seu PC | ~2 OCPU / 12 GB (Oracle) | PC + runners do GitHub |
| Persistência | Postgres local + backups | Postgres na VM | Postgres local + backups no Git (sem segredos) |
| Segurança | Loopback; Tailscale opcional | Superfície pública; precisa endurecer | Loopback + Actions sem segredos |
| Escalabilidade | Limitada pelas cotas, não pela máquina | Idem | Idem |
| Manutenção | Baixa | Média/alta (capacidade, recuperação, SSH) | Baixa/média |
| Dependência do PC | Total | Nenhuma | Só para trabalho com LLM |
| Recuperação | Backup horário + `restore.sh` | Backup + Terraform | Backup + Git + Terraform opcional |

**Vencedora: C — Híbrida.** **Contingência: B com Oracle Always Free**, só se a conta for criada sem upgrade para
Pay-As-You-Go e com alerta de orçamento em US$ 0,01.

## Desenho da vencedora

```
               (24/7, grátis)                                  (quando o PC está ligado)
  GitHub (repo público "radar")                     Windows → WSL2 Ubuntu
  ├─ Actions agendadas: coleta pública ──► radar/*.json ──pull──► Paperclip (127.0.0.1:3100)
  │   determinística, sem segredos                                ├─ Postgres embutido + backup horário
  └─ Issues "grok-research" ◄──► Grok Bot (nuvem xAI,             ├─ Rotinas (cron/webhook) → issues
       aprendido por demonstração; semiautomático)                ├─ Agentes:
                                                                   │   claude_local  (Claude Code, Pro)
  Celular ──Tailscale (opcional)──► painel/aprovações              │   codex_local   (Codex CLI, Plus)
                                                                   │   grok_local    (Grok Build, se incluso)
                                                                   │   process       (workers Python, sem LLM)
                                                                   └─ Aprovações do presidente (board)
```

### Código próprio ao lado do Paperclip (v0.3)
O Paperclip orquestra; o pacote `avs/` garante as regras que o Paperclip não conhece: política da empresa,
aprovações por hash, trava de cobrança, classificação de cota e o escritório ao vivo. Os workers de código
(`company/workers`) e o produto (`products/conciliador`) usam esse pacote. Nada disso tem dependência externa.

### Regras de execução
- **Eventos, não polling:** heartbeat por timer desligado nos agentes de IA; acordam por atribuição, comentário,
  rotina ou falha. Workers determinísticos podem ter timer porque custam zero.
- **Concorrência:** 1 execução simultânea por provedor (Claude, Codex, Grok) na fase 1.
- **Fila e recuperação:** fila de wakeups do Paperclip (persistida no Postgres), retentativa limitada e escalonamento.
- **Esgotou cota:** o adaptador falha com erro de limite → issue volta para `todo` com comentário; a rotina
  `retomar-apos-cota` reabre após o horário de reset. Sem troca automática para API paga.
- **Roteamento:** código > Codex (software/infra) > Claude (estratégia/revisão) > Grok (pesquisa de mercado).
  Auditor nunca é o mesmo modelo que construiu.

### Contingência B (Oracle) — só se você decidir
Terraform em `docs/RESEARCH.md#oracle` (não incluído como script executável de propósito: criar conta e VM
são ações suas). Na VM: mesmo `install.sh`, `--bind tailnet`, login das CLIs pelo fluxo headless/remoto
que cada uma documenta (não testado aqui). Risco: VMs ociosas podem ser recuperadas pela Oracle.
