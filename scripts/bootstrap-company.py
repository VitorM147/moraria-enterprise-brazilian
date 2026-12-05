#!/usr/bin/env python3
"""Cria a empresa, os agentes de company/agents/*.json e as rotinas. Idempotente por nome.

Governança (governance/policy.toml): contratar agente é ação vermelha. Se faltar criar algum
agente, o script registra um pedido de aprovação travado pelo SHA-256 da lista exata de agentes
(avs/approvals.py) e para. Depois que o presidente aprova (python3 -m avs approvals approve ID),
rode de novo com --autorizacao ID: o script confere que o pedido foi aprovado para esta mesma
lista, desliga a trava do Paperclip só durante a criação, religa em finally e registra a tarefa
"Contratação autorizada". Se nada faltar, a trava nunca é tocada.

Uso: python3 scripts/bootstrap-company.py [--autorizacao ID_DO_PEDIDO]
Variáveis (scripts/common.sh): PAPERCLIP_DATA, COMPANY_HOME, COMPANY_NAME, COMPANY_TZ"""
from __future__ import annotations

import argparse
import json
import os
import pathlib
import shutil
import subprocess
import sys

REPO = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))
from avs import approvals  # noqa: E402

DATA = os.environ.get("PAPERCLIP_DATA", str(pathlib.Path.home() / ".paperclip-avs"))
HOME = os.environ.get("COMPANY_HOME", str(REPO))
NAME = os.environ.get("COMPANY_NAME", "Autonomous Venture Studio")
TZ = os.environ.get("COMPANY_TZ", "America/Sao_Paulo")
ROUTINES = [
    ("Relatório de fila (COO)", "coo", "40 8 * * 1-5"),
    ("Relatório financeiro semanal", "cfo", "45 8 * * 1"),
    ("Ciclo executivo semanal (CEO)", "ceo", "10 9 * * 1"),
]


class BootstrapError(RuntimeError):
    pass


def pc(*args, check=True):
    out = subprocess.run(["paperclipai", *args, "-d", DATA, "--json"], capture_output=True, text=True)
    if out.returncode:
        if not check:
            return None
        raise BootstrapError(f"paperclipai {' '.join(args[:3])}: {out.stderr[-800:]}")
    return json.loads(out.stdout) if out.stdout.strip() else {}


def items(x):
    return x if isinstance(x, list) else x.get("items", [])


def bin_path() -> str:
    dirs = [os.path.dirname(shutil.which(b) or "") for b in ("paperclipai", "node")]
    return ":".join(dict.fromkeys([d for d in dirs if d] + ["/usr/local/bin", "/usr/bin", "/bin"]))


def load_specs() -> list[dict]:
    specs = [json.loads(p.read_text(encoding="utf-8")) for p in sorted((REPO / "company/agents").glob("*.json"))]
    slugs = {s["slug"] for s in specs}
    for s in specs:
        if s["reportsTo"] and s["reportsTo"] not in slugs:
            raise BootstrapError(f"{s['slug']} responde a '{s['reportsTo']}', que não existe")
    return specs


def build_payload(spec: dict, ids: dict) -> dict:
    payload = json.loads(json.dumps(spec["payload"]).replace("${COMPANY_HOME}", HOME))
    if payload["adapterType"] == "process":
        payload["adapterConfig"]["env"] = {"PATH": bin_path(), "AVS_DATA_DIR": f"{HOME}/company/data"}
    else:
        os.makedirs(payload["adapterConfig"]["cwd"], exist_ok=True)
    if spec["reportsTo"]:
        payload["reportsTo"] = ids[spec["reportsTo"]]
    return payload


def ordered(specs: list[dict]) -> list[dict]:
    """Superiores antes dos subordinados; falha se houver ciclo."""
    done, out = set(), []
    while len(out) < len(specs):
        ready = [s for s in specs if s["slug"] not in done and (not s["reportsTo"] or s["reportsTo"] in done)]
        if not ready:
            raise BootstrapError("hierarquia com ciclo em company/agents")
        for s in ready:
            done.add(s["slug"])
            out.append(s)
    return out


def set_hiring_lock(cid: str, on: bool) -> None:
    pc("company", "update", cid, "--payload-json", json.dumps({"requireBoardApprovalForNewAgents": on}))


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--autorizacao", type=int, help="número do pedido de aprovação já aprovado pelo presidente")
    args = ap.parse_args()

    specs = ordered(load_specs())
    comp = next((c for c in items(pc("company", "list")) if c["name"] == NAME), None)
    if not comp:
        comp = pc("company", "create", "--payload-json", json.dumps(
            {"name": NAME, "description": "Venture studio de custo zero operada por agentes"}))
    cid = comp["id"]
    existing = {a["name"]: a for a in items(pc("agent", "list", "-C", cid))}
    missing_specs = [s for s in specs if s["payload"]["name"] not in existing]
    missing = [s["payload"]["name"] for s in missing_specs]
    target = f"paperclip:{NAME}:agentes"
    sha = approvals.hash_json(missing_specs)

    if missing:
        con = approvals.connect()
        if args.autorizacao is None:
            r = approvals.request(con, "contratacao_de_novos_agentes", target, sha, requested_by="bootstrap",
                                  reason="Contratar: " + ", ".join(missing))
            print("Contratar agentes exige aprovação do presidente (governance/policy.toml).")
            print("Faltam: " + ", ".join(missing))
            print(f"PEDIDO={r['id']}")
            print(f"Para aprovar:  python3 -m avs approvals approve {r['id']} --by presidente")
            print(f"Depois rode:   python3 scripts/bootstrap-company.py --autorizacao {r['id']}")
            return 2
        ok, why = approvals.check(con, "contratacao_de_novos_agentes", target, sha, approval_id=args.autorizacao)
        if not ok:
            print(f"Pedido {args.autorizacao} não autoriza esta contratação: {why}")
            return 2

    ids: dict[str, str] = {}
    created: list[str] = []
    try:
        if missing:
            set_hiring_lock(cid, False)
        for s in specs:
            payload = build_payload(s, ids)
            a = existing.get(payload["name"])
            if not a:
                # --runner legacy: mantém claude_local/codex_local/grok_local chamando as CLIs oficiais.
                # O padrão "auto" troca por paperclip_runner (ACP via Agent SDK, approve-all, modelo mais caro).
                a = pc("agent", "create", "-C", cid, "--runner", "legacy", "--payload-json", json.dumps(payload))
                created.append(payload["name"])
            ids[s["slug"]] = a["id"]
            if a.get("adapterType") != payload["adapterType"]:
                print(f"  ALERTA: {payload['name']} está com o adaptador '{a.get('adapterType')}', "
                      f"mas a configuração pede '{payload['adapterType']}'. Recrie o agente ou ajuste no painel.")
            if s.get("pausedOnCreate") and a.get("status") != "paused":
                pc("agent", "pause", a["id"])
            elif not s.get("pausedOnCreate") and a.get("status") == "paused":
                if pc("agent", "resume", a["id"], check=False) is None:
                    print(f"  aviso: {payload['name']} segue pausado (rode o teste de configuração no painel)")
            estado = "pausado" if s.get("pausedOnCreate") else "ativo"
            novo = "  (novo)" if payload["name"] in created else ""
            print(f"agente {payload['name']:<34} {payload['adapterType']:<13} {estado}{novo}")
    finally:
        set_hiring_lock(cid, True)  # a trava volta mesmo se algo falhar no meio
        if created:  # auditoria registrada inclusive quando a execução quebra no meio
            pc("issue", "create", "-C", cid, "--standalone", "--status", "done",
               "--title", f"Contratação autorizada: {len(created)} agente(s)",
               "--description", f"Pedido de aprovação #{args.autorizacao} (sha256 {sha[:16]}…)\n\n"
                                f"Criados pelo bootstrap: " + ", ".join(created), check=False)

    have = {r["title"] for r in items(pc("routine", "list", "-C", cid))}
    for title, slug, cron in ROUTINES:
        if title in have:
            continue
        r = pc("routine", "create", "-C", cid, "--payload-json", json.dumps({
            "title": title, "assigneeAgentId": ids[slug], "concurrencyPolicy": "coalesce_if_active",
            "catchUpPolicy": "skip_missed"}))
        pc("routine", "trigger:create", r["id"], "--payload-json", json.dumps(
            {"kind": "schedule", "cronExpression": cron, "timezone": TZ}))
        print(f"rotina  {title} [{cron} {TZ}]")

    (REPO / ".company.env").write_text(
        f"COMPANY_ID={cid}\n" + "".join(f"AGENT_{k.upper()}={v}\n" for k, v in ids.items()), encoding="utf-8")
    print(f"\nEmpresa {NAME} ({comp.get('issuePrefix')}) pronta. Trava de contratação: ligada. IDs em .company.env")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except BootstrapError as e:
        sys.exit(f"Falhou: {e}")
