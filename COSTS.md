# Custos

## Custo mensal real

| Item | Custo adicional |
|---|---|
| Paperclip (MIT), Postgres embutido, Python, Node | R$ 0 |
| Claude Pro, ChatGPT Plus, assinatura Grok | já pagos por você — **R$ 0 adicional** |
| GitHub (repo público + Actions em runners padrão) | R$ 0 |
| Tailscale (plano pessoal) | R$ 0 — opcional |
| Energia do PC ligado | não contabilizado (existente) |
| **Total adicional** | **R$ 0** |

## Onde uma cobrança poderia surgir — e a trava de cada uma

| Risco | Trava |
|---|---|
| Claude "extra usage"/usage credits ligados → uso além da cota cobrado a preço de API | Manter **desligado** em Settings → Usage. Conferir mensalmente. |
| Compra de créditos ChatGPT/Codex ao bater limite | Nunca comprar; agente pausa e retoma no reset. |
| Chave de API (Anthropic/OpenAI/xAI/OpenRouter) colocada no `.env` | `.env.example` não tem campos de API key; `scripts/check-no-paid-keys.sh` falha se encontrar uma. |
| GitHub Actions em repositório **privado** | O CI (`ci.yml`) roda no privado e consome a cota grátis de minutos; só em PR e push para `main`, cancelando execuções antigas. **Não cadastre forma de pagamento no GitHub**: sem ela, esgotada a cota os jobs param em vez de cobrar. O radar agendado (`radar.yml`) continua só em repo público. |
| Oracle: upgrade para Pay-As-You-Go ou recurso acima da cota | Não fazer upgrade; alerta de orçamento; só formas Always Free. |
| Paperclip "cloud/sandbox agents" (e2b, Modal, Daytona…) | Não habilitar; adaptadores só locais. |
| Ferramentas de terceiros com trial que vira assinatura | Proibido pela política (categoria vermelha). |
| Plataformas de venda | Só as que cobram taxa **por venda**; taxa entra no cálculo de margem (ver `governance/finance.yaml`). |

## Orçamento computacional (não financeiro)
O Paperclip registra tokens por agente/provedor. Como o custo em R$ é zero, o "orçamento" é a cota:

| Provedor | Limite inicial na fase 1 |
|---|---|
| Claude Code | 1 execução simultânea; máx. 6 execuções/dia; maxTurnsPerRun 30 |
| Codex CLI | 1 execução simultânea; máx. 6 execuções/dia |
| Grok Build | 1 execução simultânea; máx. 4 execuções/dia |
| Workers determinísticos | sem limite prático |

Aumentar somente após 2 semanas de medição (`paperclipai cost by-provider`).

## Reinvestimento
Bloqueado até **R$ 2.000 de lucro mensal comprovado** (seção 18.8) e, mesmo assim, só com sua aprovação explícita.
