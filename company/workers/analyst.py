"""Analista (determinístico): pontua oportunidades pela matriz 0-10 da seção 16.8 e entrega
o ranking ao Redator numa subtarefa. Descrição esperada da tarefa: `csv: <arquivo em company/data>`."""
from __future__ import annotations

import csv
import os
import sys

import pc
from avs import policy

# Critérios, pesos e sinais de encerramento vêm de governance/policy.toml.
CRITERIOS = policy.criteria()
PESOS = {c.name: c for c in CRITERIOS}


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
    total = sum(c.weight * (10 - row[c.name] if c.invert else row[c.name]) for c in CRITERIOS)
    return round(total / sum(c.weight for c in CRITERIOS), 2)


def kill_flags(row: dict, nota: float, ks: dict | None = None) -> list[str]:
    """Sinais de encerramento da política: recomendam, não decidem."""
    ks = ks or policy.kill_signals()
    flags = []
    if nota < ks["score_below"]:
        flags.append(f"nota abaixo de {ks['score_below']:g}")
    if row["pagamento"] <= ks["pagamento_at_or_below"]:
        flags.append("pouca disposição a pagar")
    if row["risco"] >= ks["risco_at_or_above"]:
        flags.append("risco alto")
    return flags


def rank(rows: list[dict]) -> list[tuple[float, str]]:
    return sorted(((score(r), r["oportunidade"]) for r in rows), key=lambda t: (-t[0], t[1]))


def ranking_markdown(ranked: list[tuple[float, str]], source: str, flags: dict | None = None) -> str:
    flags = flags or {}
    md = ["# Ranking de oportunidades", "", f"Fonte: `{source}` ({len(ranked)} linhas)", "",
          "| # | Oportunidade | Nota |", "|---|---|---|"]
    md += [f"| {n} | {nome.replace('|', '/')} | {s:.2f} |" for n, (s, nome) in enumerate(ranked, 1)]
    alertas = [(nome, f) for _, nome in ranked if (f := flags.get(nome))]
    if alertas:
        md += ["", "## Sinais de encerramento (recomendação, não decisão)"]
        md += [f"- {nome}: {', '.join(f)}" for nome, f in alertas]
    return "\n".join(md) + "\n"


def handle(issue: dict) -> str:
    iid = issue["id"]
    ref = pc.field_from_description(issue.get("description"), "csv")
    path = pc.safe_data_path(ref)
    rows = load_rows(path)
    ranked = rank(rows)
    flags = {r["oportunidade"]: kill_flags(r, score(r)) for r in rows}
    pc.put_document(iid, "ranking", "Ranking", ranking_markdown(ranked, ref, flags), "ranking calculado")
    existing = [c for c in pc.list_issues() if c.get("parentId") == iid]
    child = existing[0] if existing else pc.cli("issue", "child:create", iid, "--payload-json", (
        '{"title":"Redigir memo executivo do ranking","status":"todo",'
        f'"assigneeAgentId":"{os.environ["WRITER_AGENT_ID"]}","description":"parent: {iid}"}}'))
    pc.finish(iid, f"Ranking pronto ({len(ranked)} oportunidades). Entregue ao Redator: "
                   f"{child.get('identifier', child.get('id'))}")
    return f"OK {issue.get('identifier')} -> {child.get('identifier')}"


if __name__ == "__main__":
    sys.exit(pc.run(handle))
