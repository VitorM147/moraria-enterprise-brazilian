#!/usr/bin/env bash
# Teste de integração (sem LLM, custo zero): 2 agentes, handoff, entregas, idempotência, ociosidade,
# persistência após reinício. Cria a empresa isolada "AVS Teste Integracao".
. "$(dirname "$0")/../../scripts/common.sh"
W="$REPO_DIR/company/workers"; DD="$REPO_DIR/company/data"; N="AVS Teste Integracao"; BIN="$(dirname "$(command -v paperclipai)"):$(dirname "$(command -v node)"):/usr/bin:/bin"
j() { python3 -c "import json,sys;d=json.load(sys.stdin);$1"; }
fail() { echo "FALHOU: $*"; exit 1; }
curl -fs http://127.0.0.1:3100/api/health >/dev/null || fail "Paperclip não está rodando (bash scripts/start.sh)"

CID=$(PC company list --json | j "print(next((c['id'] for c in d if c['name']=='$N'),''))")
[ -n "$CID" ] || CID=$(PC company create --json --payload-json "{\"name\":\"$N\"}" | j "print(d['id'])")
mk() { PC agent list -C "$CID" --json | j "print(next((a['id'] for a in d if a['name']=='$1'),''))"; }
WID=$(mk Redator-teste); [ -n "$WID" ] || WID=$(PC agent create -C "$CID" --json --payload-json \
 "{\"name\":\"Redator-teste\",\"role\":\"general\",\"adapterType\":\"process\",\"adapterConfig\":{\"command\":\"python3\",\"args\":[\"writer.py\"],\"cwd\":\"$W\",\"timeoutSec\":120,\"env\":{\"PATH\":\"$BIN\",\"AVS_DATA_DIR\":\"$DD\"}},\"runtimeConfig\":{\"heartbeat\":{\"enabled\":false,\"maxConcurrentRuns\":1}}}" | j "print(d['id'])")
AID=$(mk Analista-teste); [ -n "$AID" ] || AID=$(PC agent create -C "$CID" --json --payload-json \
 "{\"name\":\"Analista-teste\",\"role\":\"researcher\",\"adapterType\":\"process\",\"adapterConfig\":{\"command\":\"python3\",\"args\":[\"analyst.py\"],\"cwd\":\"$W\",\"timeoutSec\":120,\"env\":{\"PATH\":\"$BIN\",\"AVS_DATA_DIR\":\"$DD\",\"WRITER_AGENT_ID\":\"$WID\"}},\"runtimeConfig\":{\"heartbeat\":{\"enabled\":false,\"maxConcurrentRuns\":1}}}" | j "print(d['id'])")

ISS=$(PC issue create -C "$CID" --standalone --json --title "Teste: pontuar oportunidades $(date +%s)" \
  --description "csv: exemplo-oportunidades.csv" --status todo --assignee-agent-id "$AID" | j "print(d['identifier'])")
echo "1/6 tarefa criada: $ISS"
for i in $(seq 1 30); do
  ST=$(PC issue get "$ISS" --json | j "print(d['status'])"); [ "$ST" = done ] && break; sleep 4; done
[ "$ST" = done ] || fail "$ISS não concluiu (status=$ST). Veja: paperclipai issue runs $ISS -d $PAPERCLIP_DATA"
PC issue document:get "$ISS" ranking --json | j "assert '| 1 |' in d['body']" || fail "ranking ausente"
CHILD=$(PC issue list -C "$CID" --json | j "
iid=[i['id'] for i in d if i['identifier']=='$ISS'][0]
print(next(i['identifier'] for i in d if i.get('parentId')==iid))")
for i in $(seq 1 30); do ST=$(PC issue get "$CHILD" --json | j "print(d['status'])"); [ "$ST" = done ] && break; sleep 4; done
[ "$ST" = done ] || fail "subtarefa $CHILD não concluiu"
PC issue document:get "$CHILD" memo --json | j "assert 'Recomendação' in d['body']" || fail "memo ausente"
echo "2/6 handoff OK: $ISS -> $CHILD, documentos 'ranking' e 'memo' publicados"

N1=$(PC issue list -C "$CID" --json | j "print(len(d))")
PC agent wake "$AID" >/dev/null 2>&1; sleep 15
N2=$(PC issue list -C "$CID" --json | j "print(len(d))")
[ "$N1" = "$N2" ] || fail "agente ocioso criou tarefas ($N1 -> $N2)"
echo "3/6 ocioso OK: acordado sem trabalho, nenhuma tarefa criada, nenhuma chamada a LLM"

BAD=$(PC issue create -C "$CID" --standalone --json --title "Teste: caminho malicioso" \
  --description "csv: ../../../etc/passwd" --status todo --assignee-agent-id "$AID" | j "print(d['identifier'])")
for i in $(seq 1 30); do ST=$(PC issue get "$BAD" --json | j "print(d['status'])"); [ "$ST" = blocked ] && break; sleep 4; done
[ "$ST" = blocked ] || fail "$BAD deveria ficar bloqueada (status=$ST)"
PC issue comments "$BAD" --json | j "assert any('fora da pasta' in (c.get('body') or '') for c in (d if isinstance(d,list) else d.get('items',[])))" \
  || fail "$BAD sem comentário explicando o bloqueio"
PC issue document:get "$BAD" ranking --json >/dev/null 2>&1 && fail "$BAD não deveria ter ranking"
echo "4/6 segurança OK: $BAD pediu ../../../etc/passwd e foi bloqueada com o motivo"

bash "$REPO_DIR/scripts/stop.sh" >/dev/null
curl -fs http://127.0.0.1:3100/api/health >/dev/null && fail "servidor não parou; o teste de persistência não valeria"
bash "$REPO_DIR/scripts/start.sh" >/dev/null
PC issue get "$CHILD" --json | j "assert d['status']=='done'" || fail "estado perdido após reinício"
echo "5/6 persistência OK após reinício"
bash "$REPO_DIR/scripts/check-no-paid-keys.sh" >/dev/null || fail "chave paga encontrada"
echo "6/6 nenhuma chave de API paga no repositório"
echo "TODOS OS TESTES PASSARAM"
