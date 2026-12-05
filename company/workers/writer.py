"""Redator (determinístico): lê o ranking da tarefa-mãe e publica um memo de decisão."""
import os, sys, tempfile
from pc import cli, inbox

items = inbox()
if not items:
    print("Sem trabalho: ocioso."); sys.exit(0)
for issue in items:
    iid = issue["id"]
    cli("issue", "checkout", iid, "--agent-id", os.environ["PAPERCLIP_AGENT_ID"],
        "--expected-statuses", "todo,backlog,in_progress")
    issue = cli("issue", "get", iid)
    parent = (issue.get("description") or "").split("parent:")[-1].strip()
    doc = cli("issue", "document:get", parent, "ranking")
    body = doc.get("body") or doc.get("latestRevision", {}).get("body", "")
    linhas = [l for l in body.splitlines() if l.startswith("| ") and l[2].isdigit()]
    top = [l.split("|")[2].strip() for l in linhas[:3]]
    memo = ["# Memo ao presidente", "", "**Recomendação:** abrir validação comercial para:",
            *[f"{n}. {t}" for n, t in enumerate(top, 1)], "",
            f"Demais {max(len(linhas)-3,0)} itens ficam em observação.",
            "", "Contra-argumento obrigatório: notas são autoavaliadas; validar com evidência de pagamento antes de construir."]
    f = tempfile.NamedTemporaryFile("w", suffix=".md", delete=False); f.write("\n".join(memo)); f.close()
    cli("issue", "document:put", iid, "memo", "--title", "Memo executivo", "--body-file", f.name)
    cli("issue", "update", iid, "--status", "done", "--comment", "Memo publicado. Aguarda decisão do presidente.")
    print("OK memo", issue.get("identifier"))
