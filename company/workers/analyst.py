"""Analista (determinístico): pontua oportunidades pela matriz 0-10 da seção 16.8 e entrega
o ranking ao Redator numa subtarefa. Descrição esperada da tarefa: `csv: <arquivo em company/data>`."""
from __future__ import annotations

import csv
import os
import sys

import pc

# Peso de cada critério. Negativo = quanto maior a nota, pior (entra como 10 - nota).
PESOS = {
    "demanda": 2.0, "pagamento": 2.0, "velocidade": 1.5, "custo_impl": -1.0, "margem": 1.0,
    "distribuicao": 1.5, "automacao": 1.0, "competicao": -1.0, "dependencia_dono": -1.0,
    "recorrencia": 1.0, "escala": 0.5, "risco": -1.5,
}


def validate_row(row: dict, line: int) -> dict:
    nome = (row.get("oportunidade") or "").strip()
    if not nome:
        raise pc.TaskInputError(f"linha {line}: coluna 'oportunidade' vazia")
    notas = {}
    for k in PESOS:
        raw = (row.get(k) or "").strip().replace(",", ".")
        try:
            v = float(raw)
        except ValueError:
            raise pc.TaskInputError(f"linha {line} ({nome}): '{k}' não é número: {raw!r}") from None
        if not 0 <= v <= 10:
            raise pc.TaskInputError(f"linha {line} ({nome}): '{k}' fora de 0-10: {v}")
        notas[k] = v
    return {"oportunidade": nome, **notas}


def load_rows(path) -> list[dict]:
    with open(path, encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        faltando = [k for k in ["oportunidade", *PESOS] if k not in (reader.fieldnames or [])]
        if faltando:
            raise pc.TaskInputError(f"colunas ausentes no CSV: {', '.join(faltando)}")
        rows = [validate_row(r, i) for i, r in enumerate(reader, start=2)]
    if not rows:
        raise pc.TaskInputError("o CSV não tem nenhuma oportunidade")
    return rows


def score(row: dict) -> float:
    total = sum(abs(w) * (10 - row[k] if w < 0 else row[k]) for k, w in PESOS.items())
    return round(total / sum(abs(w) for w in PESOS.values()), 2)


def rank(rows: list[dict]) -> list[tuple[float, str]]:
    return sorted(((score(r), r["oportunidade"]) for r in rows), key=lambda t: (-t[0], t[1]))


def ranking_markdown(ranked: list[tuple[float, str]], source: str) -> str:
    md = ["# Ranking de oportunidades", "", f"Fonte: `{source}` ({len(ranked)} linhas)", "",
          "| # | Oportunidade | Nota |", "|---|---|---|"]
    md += [f"| {n} | {nome.replace('|', '/')} | {s:.2f} |" for n, (s, nome) in enumerate(ranked, 1)]
    return "\n".join(md) + "\n"


def handle(issue: dict) -> str:
    iid = issue["id"]
    ref = pc.field_from_description(issue.get("description"), "csv")
    path = pc.safe_data_path(ref)
    ranked = rank(load_rows(path))
    pc.put_document(iid, "ranking", "Ranking", ranking_markdown(ranked, ref), "ranking calculado")
    existing = [c for c in pc.list_issues() if c.get("parentId") == iid]
    child = existing[0] if existing else pc.cli("issue", "child:create", iid, "--payload-json", (
        '{"title":"Redigir memo executivo do ranking","status":"todo",'
        f'"assigneeAgentId":"{os.environ["WRITER_AGENT_ID"]}","description":"parent: {iid}"}}'))
    pc.finish(iid, f"Ranking pronto ({len(ranked)} oportunidades). Entregue ao Redator: "
                   f"{child.get('identifier', child.get('id'))}")
    return f"OK {issue.get('identifier')} -> {child.get('identifier')}"


if __name__ == "__main__":
    sys.exit(pc.run(handle))
