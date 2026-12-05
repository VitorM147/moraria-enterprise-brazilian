"""Analista financeiro (determinístico): separa dinheiro recebido, pendente e projeção (seção 16.11).
Nunca soma pendente ou projeção como receita. Lê LEDGER_CSV (padrão: company/data/ledger.csv)."""
from __future__ import annotations

import csv
import os
import sys
from collections import defaultdict
from decimal import Decimal, InvalidOperation

import pc
from avs import policy

FIN = policy.finance()
TIPOS = (*FIN["revenue_types"], *FIN["non_revenue_types"], *FIN["expense_types"])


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
        data = (r.get("data") or "").strip()
        if len(data) < 7 or data[4] != "-":
            raise pc.TaskInputError(f"livro-caixa linha {n}: data inválida {data!r} (use AAAA-MM-DD)")
        rows.append({"unidade": (r.get("unidade") or "sem-unidade").strip(), "tipo": tipo, "valor": valor,
                     "mes": data[:7]})
    return rows


def _lucro(t: dict) -> Decimal:
    receita = sum((t[k] for k in FIN["revenue_types"]), Decimal(0))
    return receita - sum((t[k] for k in FIN["expense_types"]), Decimal(0))


def milestones(total_recebido: Decimal, recebido_por_mes: dict[str, Decimal]) -> list[tuple[str, bool]]:
    melhor_mes = max(recebido_por_mes.values(), default=Decimal(0))
    out = []
    for m in FIN["milestones"]:
        if "cumulative_brl" in m:
            ok = total_recebido >= Decimal(str(m["cumulative_brl"]))
        else:
            ok = melhor_mes >= Decimal(str(m["monthly_brl"]))
        out.append((m["label"], ok))
    return out


def summarize(rows: list[dict]) -> dict:
    tot = defaultdict(Decimal)
    por = defaultdict(lambda: defaultdict(Decimal))
    mes = defaultdict(lambda: defaultdict(Decimal))
    for r in rows:
        tot[r["tipo"]] += r["valor"]
        por[r["unidade"]][r["tipo"]] += r["valor"]
        mes[r["mes"]][r["tipo"]] += r["valor"]
    ultimo = max(mes) if mes else None
    lucro_ultimo = _lucro(mes[ultimo]) if ultimo else Decimal(0)
    recebido_mes = {m: sum((t[k] for k in FIN["revenue_types"]), Decimal(0)) for m, t in mes.items()}
    return {"totais": dict(tot), "lucro": _lucro(tot), "vendas": sum(r["tipo"] in FIN["revenue_types"] for r in rows),
            "unidades": {u: {"recebido": t["recebido"], "lucro": _lucro(t)} for u, t in sorted(por.items())},
            "ultimo_mes": ultimo, "lucro_ultimo_mes": lucro_ultimo,
            "pode_propor_reinvestimento": lucro_ultimo >= Decimal(str(FIN["reinvestment_min_monthly_profit_brl"])),
            "marcos": milestones(tot["recebido"], recebido_mes)}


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
    md += ["", "## Marcos", *[f"- [{'x' if ok else ' '}] {label}" for label, ok in s["marcos"]], "",
           "## Reinvestimento",
           f"Lucro do último mês ({s['ultimo_mes'] or '—'}): R$ {brl(s['lucro_ultimo_mes'])}. "
           + ("Já é possível **propor** reinvestimento ao presidente (nunca executa sozinho)."
              if s["pode_propor_reinvestimento"] else
              f"Proposta de reinvestimento só a partir de R$ {brl(Decimal(str(FIN['reinvestment_min_monthly_profit_brl'])))}"
              " de lucro no mês.")]
    return "\n".join(md) + "\n"


def handle(issue: dict) -> str:
    ledger = pc.safe_data_path(os.environ.get("LEDGER_FILE", FIN["ledger_file"]))
    with open(ledger, encoding="utf-8", newline="") as f:
        s = summarize(parse_ledger(f))
    pc.put_document(issue["id"], "financeiro", "Relatório financeiro", report_markdown(s))
    pc.finish(issue["id"], f"Lucro realizado: R$ {brl(s['lucro'])} (pendente e projeção fora da conta).")
    return f"OK financeiro {issue.get('identifier')}"


if __name__ == "__main__":
    sys.exit(pc.run(handle))
