"""Analista (determinístico): pontua oportunidades pela matriz 0-10 da seção 16.8
e entrega o ranking ao Redator criando uma subtarefa."""
import csv, os, sys, tempfile
from pc import cli, inbox

def _lista():
    d = cli("issue", "list", "-C", os.environ["PAPERCLIP_COMPANY_ID"])
    return d if isinstance(d, list) else d.get("items", [])

PESOS = {  # critérios negativos entram invertidos (10 - nota)
 "demanda":2.0,"pagamento":2.0,"velocidade":1.5,"custo_impl":-1.0,"margem":1.0,
 "distribuicao":1.5,"automacao":1.0,"competicao":-1.0,"dependencia_dono":-1.0,
 "recorrencia":1.0,"escala":0.5,"risco":-1.5}

def score(row):
    tot = peso = 0.0
    for k, w in PESOS.items():
        v = float(row[k]); v = 10 - v if w < 0 else v
        tot += abs(w) * v; peso += abs(w)
    return round(tot / peso, 2)

items = inbox()
if not items:
    print("Sem trabalho: ocioso, nenhuma chamada a LLM."); sys.exit(0)
for issue in items:
    iid = issue["id"]
    cli("issue", "checkout", iid, "--agent-id", os.environ["PAPERCLIP_AGENT_ID"],
        "--expected-statuses", "todo,backlog,in_progress")
    issue = cli("issue", "get", iid)
    path = (issue.get("description") or "").split("csv:")[-1].strip().split()[0]
    rows = list(csv.DictReader(open(path, encoding="utf-8")))
    ranked = sorted(((score(r), r["oportunidade"]) for r in rows), reverse=True)
    md = ["# Ranking de oportunidades", "", f"Fonte: `{path}` ({len(rows)} linhas)", "",
          "| # | Oportunidade | Nota |", "|---|---|---|"]
    md += [f"| {n} | {o} | {s} |" for n, (s, o) in enumerate(ranked, 1)]
    f = tempfile.NamedTemporaryFile("w", suffix=".md", delete=False); f.write("\n".join(md)); f.close()
    try:  # idempotente: em nova tentativa, atualiza sobre a revisão atual
        rev = cli("issue", "document:get", iid, "ranking").get("latestRevisionId")
        extra = ["--base-revision-id", rev] if rev else []
    except RuntimeError:
        extra = []
    cli("issue", "document:put", iid, "ranking", "--title", "Ranking", "--body-file", f.name,
        "--change-summary", "ranking calculado", *extra)
    existentes = [c for c in _lista() if (c.get("parentId") == iid)]
    child = existentes[0] if existentes else cli("issue", "child:create", iid, "--payload-json",
        '{"title":"Redigir memo executivo do ranking","status":"todo",'
        f'"assigneeAgentId":"{os.environ["WRITER_AGENT_ID"]}",'
        f'"description":"parent:{iid}"}}')
    cli("issue", "update", iid, "--status", "done",
        "--comment", f"Ranking pronto ({len(rows)} oportunidades). Entregue ao Redator: {child.get('identifier', child.get('id'))}")
    print("OK", issue.get("identifier"), "->", child.get("identifier"))
