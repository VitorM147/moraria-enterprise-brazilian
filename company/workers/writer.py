"""Redator (determinístico): lê o ranking da tarefa-mãe e publica um memo de decisão.
Descrição esperada da tarefa: `parent: <id da tarefa-mãe>`."""
from __future__ import annotations

import re
import sys

import pc

LINHA = re.compile(r"^\|\s*(\d+)\s*\|\s*(.+?)\s*\|\s*(-?\d+(?:\.\d+)?)\s*\|\s*$")


def parse_ranking(body: str) -> list[tuple[int, str, float]]:
    rows = [(int(m[1]), m[2], float(m[3])) for m in map(LINHA.match, (body or "").splitlines()) if m]
    if not rows:
        raise pc.TaskInputError("o documento 'ranking' da tarefa-mãe não tem linhas de tabela")
    return sorted(rows)


def memo_markdown(rows: list[tuple[int, str, float]], top_n: int = 3) -> str:
    top = rows[:top_n]
    md = ["# Memo ao presidente", "", "**Recomendação:** abrir validação comercial para:",
          *[f"{pos}. {nome} (nota {nota:.2f})" for pos, nome, nota in top], ""]
    resto = len(rows) - len(top)
    if resto:
        md.append(f"Os outros {resto} itens ficam em observação.")
    md += ["", "Contra-argumento obrigatório: as notas são autoavaliadas. "
               "Validar com evidência de pagamento antes de construir."]
    return "\n".join(md) + "\n"


def handle(issue: dict) -> str:
    iid = issue["id"]
    parent = pc.field_from_description(issue.get("description"), "parent")
    try:
        doc = pc.cli("issue", "document:get", parent, "ranking")
    except pc.PaperclipError:
        raise pc.TaskInputError(f"tarefa-mãe {parent} sem documento 'ranking'") from None
    body = doc.get("body") or (doc.get("latestRevision") or {}).get("body", "")
    pc.put_document(iid, "memo", "Memo executivo", memo_markdown(parse_ranking(body)))
    pc.finish(iid, "Memo publicado. Aguarda decisão do presidente.")
    return f"OK memo {issue.get('identifier')}"


if __name__ == "__main__":
    sys.exit(pc.run(handle))
