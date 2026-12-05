# Segurança e governança

## Modelo de ameaça (o que mais pode dar errado)
1. Agente executa instrução maliciosa lida num site, issue, e-mail ou documento (injeção de prompt).
2. Agente publica, envia mensagem ou altera produção sem autorização.
3. Vazamento de sessão das CLIs (`~/.claude`, `~/.codex`, `~/.grok`) ou tokens do GitHub.
4. Loop de agentes consumindo cota (A cria tarefa para B, B devolve para A…).
5. Skill/plugin de terceiros com hooks que executam código.
6. Painel exposto na rede.

## Controles

| Controle | Implementação |
|---|---|
| Menor privilégio | Cada agente tem `cwd` próprio (`~/company/workspaces/<agente>`), `filesystemScope` restrito e `networkScope` só onde necessário (`company/agents/*.json`). |
| Isolamento entre projetos | Um projeto Paperclip + um repositório/worktree por unidade de negócio; segredos escopados por empresa. |
| Credenciais | Logins das CLIs ficam no seu usuário do WSL, nunca no repositório. `.env` no `.gitignore`. Nenhuma API key paga. |
| Aprovação humana | `governance/policy.toml` (verde/amarelo/vermelho), lido por `avs/policy.py` e validado no CI. Ações de conexão externas em **Ask first** no gateway do Paperclip. |
| Irreversíveis | Publicar, enviar mensagem comercial, deploy em produção, excluir, gastar, contratar: **sempre vermelho** até você mudar por escrito. |
| Loops | `maxTurnsPerRun`, `request-depth` máx. 3, no máx. 2 subtarefas por tarefa, retentativa limitada do Paperclip, orçamento por agente com hard stop. |
| Injeção de prompt | Prompts de sistema tratam conteúdo externo como **dados**; Auditor revisa toda saída que vá para fora; agentes de pesquisa não têm permissão de escrita externa. |
| Skills de terceiros | Só por commit fixado após auditoria (`skills/AUDIT.md`); nada de `install.sh` com symlink (atualiza sozinho). |
| Exposição de rede | Paperclip em `loopback`. Acesso remoto apenas `--bind tailnet` (Tailscale). Nunca porta pública. |
| Auditoria | Log de atividade do Paperclip + revisões de configuração com rollback + backups horários. |
| Telemetria | `PAPERCLIP_TELEMETRY_DISABLED=1` e `DO_NOT_TRACK=1` em `scripts/start.sh`. |
| Autoalteração | Nenhum agente tem permissão para alterar permissões, políticas ou regras financeiras (permissões de board ficam só com você). |

## Achado de governança comprovado no teste
O Paperclip recusou (HTTP 422) que um agente movesse uma tarefa para "em revisão" sem revisor responsável.
Ou seja, ele impede tarefas "órfãs" — o worker foi ajustado para concluir ou designar revisor explicitamente.

## Adicionado na v0.3
| Controle | Implementação |
|---|---|
| Trava de cobrança | `python -m avs doctor` roda no `start.sh` e recusa subir se houver `ANTHROPIC_API_KEY`, `OPENAI_API_KEY` etc. |
| Aprovação por hash | `avs/approvals.py`: aprovação vale só para o material exato; mudou, reaprova. Bootstrap usa isso para contratar. |
| Executor do Paperclip | agentes criados com `--runner legacy` (CLIs oficiais). O `auto` usava `paperclip_runner` com `approve-all`. O CI falha se isso voltar. |
| URL da API | workers só falam com `http(s)://127.0.0.1|localhost` (nada de `file://` ou host externo). |
| Escritório | só 127.0.0.1, Host conferido, token em arquivo 600, cookie HttpOnly/SameSite=Strict, só GET, CSP sem scripts. |
| Segredos no histórico | gitleaks no CI, histórico inteiro. |
| Injeção de prompt | a cerca `untrusted.fence` é a defesa; a lista de padrões é só aviso e nenhuma permissão depende dela. |
