#!/usr/bin/env python3
"""Cria a empresa, os 10 agentes (fase 2 pausados) e as rotinas. Idempotente por nome.
Uso: python3 scripts/bootstrap-company.py   (variáveis de scripts/common.sh: PAPERCLIP_DATA, COMPANY_HOME)"""
import json, os, shutil, subprocess, sys, pathlib

REPO = pathlib.Path(__file__).resolve().parent.parent
DATA = os.environ.get("PAPERCLIP_DATA", str(pathlib.Path.home() / ".paperclip-avs"))
HOME = os.environ.get("COMPANY_HOME", str(REPO))
NAME = os.environ.get("COMPANY_NAME", "Autonomous Venture Studio")
TZ = os.environ.get("COMPANY_TZ", "America/Sao_Paulo")
BIN_PATH = ":".join(dict.fromkeys([os.path.dirname(shutil.which("paperclipai") or ""),
                                   os.path.dirname(shutil.which("node") or ""), "/usr/local/bin", "/usr/bin", "/bin"]))

def pc(*args):
    out = subprocess.run(["paperclipai", *args, "-d", DATA, "--json"], capture_output=True, text=True)
    if out.returncode:
        sys.exit(f"Falhou: paperclipai {' '.join(args[:3])}\n{out.stderr[-800:]}")
    return json.loads(out.stdout) if out.stdout.strip() else {}

def pc_try(*args):
    out = subprocess.run(["paperclipai", *args, "-d", DATA, "--json"], capture_output=True, text=True)
    return out.returncode == 0

def items(x): return x if isinstance(x, list) else x.get("items", [])

comp = next((c for c in items(pc("company", "list")) if c["name"] == NAME), None)
if not comp:
    comp = pc("company", "create", "--payload-json", json.dumps(
        {"name": NAME, "description": "Venture studio de custo zero operada por agentes"}))
cid = comp["id"]
pc("company", "update", cid, "--payload-json", json.dumps({"requireBoardApprovalForNewAgents": False}))

existing = {a["name"]: a for a in items(pc("agent", "list", "-C", cid))}
specs = [json.loads(p.read_text()) for p in sorted((REPO / "company/agents").glob("*.json"))]
specs.sort(key=lambda s: (s["reportsTo"] is not None, s["reportsTo"] or ""))  # superiores primeiro
ids = {}
for _ in range(3):  # resolve hierarquia em até 3 passadas
    for s in specs:
        if s["slug"] in ids or (s["reportsTo"] and s["reportsTo"] not in ids):
            continue
        payload = json.loads(json.dumps(s["payload"]).replace("${COMPANY_HOME}", HOME))
        if payload["adapterType"] == "process":
            payload["adapterConfig"]["env"] = {"PATH": BIN_PATH,
                                               "LEDGER_CSV": f"{HOME}/company/data/ledger.csv"}
        else:
            os.makedirs(payload["adapterConfig"]["cwd"], exist_ok=True)
        if s["reportsTo"]:
            payload["reportsTo"] = ids[s["reportsTo"]]
        a = existing.get(payload["name"]) or pc("agent", "create", "-C", cid, "--payload-json", json.dumps(payload))
        ids[s["slug"]] = a["id"]
        if s.get("pausedOnCreate") and a.get("status") != "paused":
            pc("agent", "pause", a["id"])
        elif not s.get("pausedOnCreate") and a.get("status") == "paused":
            # fase avançou: tenta retomar. Agentes de IA só retomam após o teste de configuração passar.
            if not pc_try("agent", "resume", a["id"]):
                print(f"  aviso: {payload['name']} segue pausado (rode o teste de configuração no painel)")
        print(f"agente {payload['name']:<34} {payload['adapterType']:<13} {'pausado' if s.get('pausedOnCreate') else 'ativo'}")

routines = [
    ("Relatório de fila (COO)", "coo", "40 8 * * 1-5"),
    ("Relatório financeiro semanal", "cfo", "45 8 * * 1"),
    ("Ciclo executivo semanal (CEO)", "ceo", "10 9 * * 1"),
]
have = {r["title"] for r in items(pc("routine", "list", "-C", cid))}
for title, slug, cron in routines:
    if title in have:
        continue
    r = pc("routine", "create", "-C", cid, "--payload-json", json.dumps({
        "title": title, "assigneeAgentId": ids[slug], "concurrencyPolicy": "coalesce_if_active",
        "catchUpPolicy": "skip_missed"}))
    pc("routine", "trigger:create", r["id"], "--payload-json", json.dumps(
        {"kind": "schedule", "cronExpression": cron, "timezone": TZ}))
    print(f"rotina  {title} [{cron} {TZ}]")

# Equipe inicial criada: a partir daqui, toda contratação exige aprovação do presidente.
pc("company", "update", cid, "--payload-json", json.dumps({"requireBoardApprovalForNewAgents": True}))
(REPO / ".company.env").write_text(f"COMPANY_ID={cid}\n" + "".join(f"AGENT_{k.upper()}={v}\n" for k, v in ids.items()))
print(f"\nEmpresa {NAME} ({comp.get('issuePrefix')}) pronta. IDs em .company.env")
