"""COO (determinístico): publica o relatório de fila (paradas, bloqueadas, sem responsável)."""
from __future__ import annotations

import datetime as dt
import sys

import pc

LIMITE_PARADA_H = 48


def _age_hours(issue: dict, now: dt.datetime) -> float:
    stamp = issue.get("updatedAt") or issue.get("createdAt")
    if not stamp:
        return 0.0
    return (now - dt.datetime.fromisoformat(stamp.replace("Z", "+00:00"))).total_seconds() / 3600


def queue_report(issues: list[dict], now: dt.datetime, exclude_id: str | None = None) -> tuple[str, dict]:
    todas = [i for i in issues if i.get("id") != exclude_id]
    abertas = [i for i in todas if i.get("status") not in ("done", "cancelled")]
    grupos = {
        "Paradas há mais de 48 h": [i for i in abertas if _age_hours(i, now) > LIMITE_PARADA_H],
        "Bloqueadas": [i for i in abertas if i.get("status") == "blocked"],
        "Sem responsável": [i for i in abertas if not i.get("assigneeAgentId") and not i.get("assigneeUserId")],
    }
    stats = {"abertas": len(abertas), "concluidas": sum(i.get("status") == "done" for i in todas),
             **{k: len(v) for k, v in grupos.items()}}
    md = ["# Relatório de fila (COO)", f"Gerado: {now:%Y-%m-%d %H:%M} UTC", "",
          f"- Abertas: {stats['abertas']} | Concluídas: {stats['concluidas']}"]
    md += [f"- {nome}: {len(g)}" for nome, g in grupos.items()] + [""]
    for nome, g in grupos.items():
        if g:
            md += [f"## {nome}"] + [f"- {i.get('identifier')} — {i.get('title')}" for i in g] + [""]
    return "\n".join(md), stats


def handle(issue: dict) -> str:
    now = dt.datetime.now(dt.timezone.utc)
    md, stats = queue_report(pc.list_issues(), now, exclude_id=issue["id"])
    pc.put_document(issue["id"], "fila", "Relatório de fila", md)
    pc.finish(issue["id"], f"Fila: {stats['abertas']} abertas, {stats['Paradas há mais de 48 h']} paradas.")
    return f"OK fila {issue.get('identifier')}"


if __name__ == "__main__":
    sys.exit(pc.run(handle))
