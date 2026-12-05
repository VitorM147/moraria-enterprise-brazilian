"""Analista financeiro (determinístico): lê o livro-caixa e separa dinheiro recebido,
pendente e projeção (seção 16.11). Nunca soma projeção como receita."""
import csv, os, sys, tempfile
from collections import defaultdict
from pc import cli, inbox

LEDGER = os.environ.get("LEDGER_CSV", os.path.join(os.path.dirname(__file__), "..", "data", "ledger.csv"))
items = inbox()
if not items:
    print("Sem trabalho: ocioso."); sys.exit(0)
tot = defaultdict(float); por_unidade = defaultdict(lambda: defaultdict(float)); vendas = 0
for r in csv.DictReader(open(LEDGER, encoding="utf-8")):
    v = float(r["valor_brl"]); tipo = r["tipo"]  # recebido | pendente | projecao | custo | taxa | reembolso
    tot[tipo] += v; por_unidade[r["unidade"]][tipo] += v
    vendas += tipo == "recebido"
lucro = tot["recebido"] - tot["custo"] - tot["taxa"] - tot["reembolso"]
md = ["# Relatório financeiro", "", "| Indicador | R$ |", "|---|---|",
      f"| Dinheiro recebido | {tot['recebido']:.2f} |", f"| Taxas | {tot['taxa']:.2f} |",
      f"| Custos | {tot['custo']:.2f} |", f"| Reembolsos | {tot['reembolso']:.2f} |",
      f"| **Lucro líquido realizado** | **{lucro:.2f}** |",
      f"| Pendente (não é receita) | {tot['pendente']:.2f} |", f"| Projeção (não é receita) | {tot['projecao']:.2f} |",
      "", f"Vendas registradas: {vendas}", "", "## Por unidade", "| Unidade | Recebido | Lucro |", "|---|---|---|"]
for u, t in sorted(por_unidade.items()):
    md.append(f"| {u} | {t['recebido']:.2f} | {t['recebido']-t['custo']-t['taxa']-t['reembolso']:.2f} |")
for issue in items:
    iid = issue["id"]
    cli("issue", "checkout", iid, "--agent-id", os.environ["PAPERCLIP_AGENT_ID"],
        "--expected-statuses", "todo,backlog,in_progress")
    f = tempfile.NamedTemporaryFile("w", suffix=".md", delete=False); f.write("\n".join(md)); f.close()
    try:
        rev = cli("issue", "document:get", iid, "financeiro").get("latestRevisionId")
        extra = ["--base-revision-id", rev] if rev else []
    except RuntimeError:
        extra = []
    cli("issue", "document:put", iid, "financeiro", "--title", "Relatório financeiro", "--body-file", f.name, *extra)
    cli("issue", "update", iid, "--status", "done", "--comment", f"Lucro realizado: R$ {lucro:.2f} (pendente e projeção fora da conta).")
    print("OK financeiro", issue.get("identifier"))
