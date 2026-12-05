# Pesquisa de ferramentas (dez/2026)

Legenda de confiança: **V** = verificado nesta pesquisa (fonte oficial ou teste); **S** = fonte secundária;
**C** = conhecimento prévio (até jun/2026), **não** reverificado — confira antes de depender.

## Selecionadas

| Ferramenta | Licença | Versão/atualização | Requisitos | Consumo (medido/estimado) | Limite grátis / risco de cobrança | Conf. |
|---|---|---|---|---|---|---|
| **Paperclip** (github.com/paperclipai/paperclip, docs em paperclip.ing) | MIT | `paperclipai@2026.1202.0` (testado em 04/12/2026) | Node ≥ 24.11; Python 3 + CLIs para adaptadores locais; Postgres embutido | Servidor ocioso + Postgres: algumas centenas de MB de RAM no teste; CPU ~0 ocioso | Grátis/self-hosted. Risco: habilitar agentes em nuvem (e2b, Modal…) ou adaptadores com API key. Telemetria ligada por padrão → desligada nos scripts | V |
| **Claude Code** (Claude Pro) | proprietária | — | Node; login da conta | CLI local, leve | Uso não interativo ainda consome limites do plano (página oficial, atualização 07/10/2026). Cobrança só se "extra usage" for ligado. Regra mudou 3× em 2026 | V |
| **Codex CLI** (ChatGPT Plus) | Apache-2.0 (CLI) | — | Node; login ChatGPT | CLI local, leve | Janela de 5 h + limite semanal no Plus; créditos extras são opt-in. OpenAI recomenda API key para CI compartilhado | V (limites) · C (licença) |
| **Grok Build** (`grok`) | proprietária | beta | instalador oficial x.ai/cli; login xAI | CLI local | Oficial para SuperGrok e X Premium+ (anúncio x.ai). Cotas não publicadas | V/S |
| **Grok Bot** | proprietária | beta desde ago/2026 | roda na nuvem da xAI | zero no seu PC | Sem API pública; incluso em planos SuperGrok segundo fonte secundária | S |
| **GitHub Actions** | — | — | repo público | runners do GitHub | Grátis e ilimitado em repo **público** com runners padrão; privado consome cota | V |
| **WSL2 + Ubuntu** | — | — | Windows 10/11 com virtualização | VM leve | grátis | C |
| **Tailscale** (opcional) | BSD-3 (cliente) | — | conta pessoal | desprezível | plano pessoal grátis | C |
| **Python 3 / Node 24** | PSF / MIT | — | — | — | grátis | V |

## Avaliadas e descartadas (por ora)

| Ferramenta | Motivo | Conf. |
|---|---|---|
| **Habblaud** | Não encontrado em buscas (dez/2026). Preciso do link oficial para avaliar. O painel do Paperclip já mostra execuções reais | V |
| **OpenClaw** | Desde 04/04/2026 a Anthropic não cobre harnesses de terceiros pela assinatura; exigiria API paga | V |
| **OpenCode** | Mesmo problema com Claude; com Grok a xAI permite OAuth da assinatura — possível alternativa ao Grok Build se este falhar | V |
| **CrewAI / LangGraph / AutoGen** | Frameworks de código que pedem chave de API de modelo; sem API grátis viram só orquestração, que o Paperclip já faz com governança | C |
| **n8n self-hosted** | Licença Sustainable Use (fair-code); redundante com rotinas/webhooks do Paperclip. Útil só se precisar de muitos conectores prontos | C |
| **Ollama** | Grátis e local, mas modelos que cabem num notebook são fracos para os cargos. Reserva: resumo/classificação barata se um dia faltar cota | C |
| **Oracle Always Free** | Melhor opção de VM grátis, mas: exige cartão, cota A1 reportada como reduzida a ~2 OCPU/12 GB (jun/2026, fontes secundárias; um trecho da doc oficial ainda mostra 4/24), capacidade escassa, recuperação de VMs ociosas. → **contingência** | V/S |
| **Google Cloud Free Tier** | e2-micro (~1 GB RAM) pequena demais para Paperclip + CLIs | C |
| **Cloudflare Workers** | Ótimo para webhooks e páginas (cota diária grátis), mas não roda processo contínuo nem as CLIs | C |
| **Hugging Face Spaces** | CPU grátis dorme quando ocioso; não serve para processo contínuo | C |
| **Supabase Free** | Projetos grátis pausam após inatividade; o Postgres embutido local é suficiente | C |

## Skills de terceiros (auditoria leve em 04/12/2026)

| Repositório | Commit fixado | Licença | Achados | Decisão |
|---|---|---|---|---|
| carolinacherry/claude-first-customer-finder-skill | `2304f87` (18/11/2026) | MIT | 1 SKILL.md + `generate_report.py`; sem hooks; só URLs de exemplo | **Aprovar** para o Pesquisador após leitura do script por você |
| rebelytics/one-skill-to-rule-them-all | `407f624` (04/12/2026) | **CC BY 4.0** (exige atribuição) | contém `skills/task-observer`; 11 scripts/hooks no repo | **Usar só `task-observer`**, copiado no commit fixado, com atribuição |
| Leonxlnx/taste-skill | `952435f` (27/11/2026) | MIT | `install.sh` cria **symlinks** que se atualizam com `git pull` | Usar só copiando a skill no commit fixado (nunca o instalador) |
| affaan-m/ECC | `4adeee6` (19/11/2026) | MIT | 47 scripts/hooks, inclusive hooks para Codex/Hermes e persistência de memória | **Não instalar inteiro.** Escolher peças específicas após revisão linha a linha |

Nenhuma skill foi instalada. Instalação de skill é categoria vermelha (`governance/approval-policy.yaml`).

## Fontes principais
- Paperclip README (raw.githubusercontent.com/paperclipai/paperclip/HEAD/README.md) e teste prático
- support.claude.com/en/articles/15036540 (Agent SDK e planos)
- developers.openai.com/codex/pricing e help.openai.com/en/articles/11369540
- x.ai/news/grok-build-cli e x.ai/cli
- docs.github.com — cobrança de GitHub Actions
- docs.oracle.com/iaas/Content/FreeTier/ e InfoQ (jul/2026) sobre a redução da cota
