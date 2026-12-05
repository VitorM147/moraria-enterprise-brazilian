"""Conciliador (determinístico): roda o produto products/conciliador sobre arquivos do cliente.

Descrição da tarefa (arquivos dentro de company/data):
    vendas: vendas-dezembro.csv
    extrato: extrato-dezembro.csv
    id: pedido        (opcional, padrão "id")
    valor: total      (opcional, padrão "valor")
"""
from __future__ import annotations

import sys

import pc
from products.conciliador import reconcile as rc


def optional(description: str | None, key: str, default: str) -> str:
    try:
        return pc.field_from_description(description, key)
    except pc.TaskInputError:
        return default


def handle(issue: dict) -> str:
    desc = issue.get("description")
    id_col, valor_col = optional(desc, "id", "id"), optional(desc, "valor", "valor")
    tabelas = {}
    for papel in ("vendas", "extrato"):
        caminho = pc.safe_data_path(pc.field_from_description(desc, papel))
        try:
            tabelas[papel] = rc.load(caminho.read_text(encoding="utf-8-sig"), id_col, valor_col, papel)
        except (rc.EntradaInvalida, UnicodeDecodeError) as e:
            raise pc.TaskInputError(str(e)) from None
    r = rc.compare(tabelas["vendas"], tabelas["extrato"])
    pc.put_document(issue["id"], "conciliacao", "Conciliação", rc.to_markdown(r))
    c = r.contagem()
    pc.finish(issue["id"], f"Conciliação pronta: {c['confere']} conferem, {c['divergente']} divergentes, "
                           f"{c['somente_vendas'] + c['somente_extrato']} sem par.")
    return f"OK conciliação {issue.get('identifier')}"


if __name__ == "__main__":
    sys.exit(pc.run(handle))
