"""COO (determinístico): ao ser acordado com uma tarefa, publica o relatório de fila
(tarefas paradas, bloqueadas, sem responsável) sem chamar LLM."""
import datetime as dt, os, sys, tempfile
from pc import cli, inbox

def lista():
    d = cli("issue", "list", "-C", os.environ["PAPERCLIP_COMPANY_ID"])
    return d if isinstance(d, list) else d.get("items", [])

items = inbox()
if not items:
    print("Sem trabalho: ocioso."); sys.exit(0)
agora = dt.datetime.now(dt.timezone.utc)
todas = lista()
def idade_h(i):
    t = i.get("updatedAt") or i.get("createdAt")
    return (agora - dt.datetime.fromisoformat(t.replace("Z", "+00:00"))).total_seconds() / 3600
abertas = [i for i in todas if i.get("status") not in ("done", "cancelled")]
paradas = [i for i in abertas if idade_h(i) > 48]
bloq = [i for i in abertas if i.get("status") == "blocked"]
sem_dono = [i for i in abertas if not i.get("assigneeAgentId") and not i.get("assigneeUserId")]
md = ["# Relatório de fila (COO)", f"Gerado: {agora:%Y-%m-%d %H:%M} UTC", "",
      f"- Abertas: {len(abertas)} | Concluídas: {sum(i.get('status')=='done' for i in todas)}",
      f"- Paradas >48 h: {len(paradas)}", f"- Bloqueadas: {len(bloq)}", f"- Sem responsável: {len(sem_dono)}", ""]
for nome, grupo in (("Paradas", paradas), ("Bloqueadas", bloq), ("Sem responsável", sem_dono)):
    if grupo:
        md += [f"## {nome}"] + [f"- {i.get('identifier')} — {i.get('title')}" for i in grupo] + [""]
for issue in items:
    iid = issue["id"]
    cli("issue", "checkout", iid, "--agent-id", os.environ["PAPERCLIP_AGENT_ID"],
        "--expected-statuses", "todo,backlog,in_progress")
    f = tempfile.NamedTemporaryFile("w", suffix=".md", delete=False); f.write("\n".join(md)); f.close()
    try:
        rev = cli("issue", "document:get", iid, "fila").get("latestRevisionId")
        extra = ["--base-revision-id", rev] if rev else []
    except RuntimeError:
        extra = []
    cli("issue", "document:put", iid, "fila", "--title", "Relatório de fila", "--body-file", f.name, *extra)
    cli("issue", "update", iid, "--status", "done", "--comment", f"Fila: {len(abertas)} abertas, {len(paradas)} paradas.")
    print("OK fila", issue.get("identifier"))
