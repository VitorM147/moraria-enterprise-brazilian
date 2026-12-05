"""Analista financeiro (determinístico): separa dinheiro recebido, pendente e projeção (seção 16.11).
Nunca soma pendente ou projeção como receita. Lê LEDGER_CSV (padrão: company/data/ledger.csv)."""
from __future__ import annotations

import csv
import os
import sys
from collections import defaultdict
from decimal import Decimal, InvalidOperation

import pc

TIPOS = ("recebido", "pendente", "projecao", "custo", "taxa", "reembolso")


def parse_ledger(lines) -> list[dict]:
    rows = []
    for n, r in enumerate(csv.DictReader(lines), start=2):
        tipo = (r.get("tipo") or "").strip()
        if tipo not in TIPOS:
            raise pc.TaskInputError(f"livro-caixa linha {n}: tipo inválido {tipo!r} (use {', '.join(TIPOS)})")
        raw = (r.get("valor_brl") or "").strip().replace(",", ".")
        try:
            valor = Decimal(raw)
        except InvalidOperation:
            raise pc.TaskInputError(f"livro-caixa linha {n}: valor inválido {raw!r}") from None
        if valor < 0:
            raise pc.TaskInputError(f"livro-caixa linha {n}: use valores positivos; o tipo define o sinal")
        rows.append({"unidade": (r.get("unidade") or "sem-unidade").strip(), "tipo": tipo, "valor": valor})
    return rows


def summarize(rows: list[dict]) -> dict:
    tot = defaultdict(Decimal)
    por = defaultdict(lambda: defaultdict(Decimal))
    for r in rows:
        tot[r["tipo"]] += r["valor"]
        por[r["unidade"]][r["tipo"]] += r["valor"]
    lucro = lambda t: t["recebido"] - t["custo"] - t["taxa"] - t["reembolso"]  # noqa: E731
    return {"totais": dict(tot), "lucro": lucro(tot), "vendas": sum(r["tipo"] == "recebido" for r in rows),
            "unidades": {u: {"recebido": t["recebido"], "lucro": lucro(t)} for u, t in sorted(por.items())}}


def brl(v: Decimal) -> str:
    return f"{v:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def report_markdown(s: dict) -> str:
    t = defaultdict(Decimal, s["totais"])
    md = ["# Relatório financeiro", "", "| Indicador | R$ |", "|---|---|",
          f"| Dinheiro recebido | {brl(t['recebido'])} |", f"| Taxas | {brl(t['taxa'])} |",
          f"| Custos | {brl(t['custo'])} |", f"| Reembolsos | {brl(t['reembolso'])} |",
          f"| **Lucro líquido realizado** | **{brl(s['lucro'])}** |",
          f"| Pendente (não é receita) | {brl(t['pendente'])} |",
          f"| Projeção (não é receita) | {brl(t['projecao'])} |", "",
          f"Vendas registradas: {s['vendas']}", "", "## Por unidade",
          "| Unidade | Recebido | Lucro |", "|---|---|---|"]
    md += [f"| {u} | {brl(v['recebido'])} | {brl(v['lucro'])} |" for u, v in s["unidades"].items()]
    return "\n".join(md) + "\n"


def handle(issue: dict) -> str:
    ledger = pc.safe_data_path(os.environ.get("LEDGER_FILE", "ledger.csv"))
    with open(ledger, encoding="utf-8", newline="") as f:
        s = summarize(parse_ledger(f))
    pc.put_document(issue["id"], "financeiro", "Relatório financeiro", report_markdown(s))
    pc.finish(issue["id"], f"Lucro realizado: R$ {brl(s['lucro'])} (pendente e projeção fora da conta).")
    return f"OK financeiro {issue.get('identifier')}"


if __name__ == "__main__":
    sys.exit(pc.run(handle))
