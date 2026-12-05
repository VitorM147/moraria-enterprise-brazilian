"""Linha de comando: python -m avs <comando>.

  doctor                         confere trava de cobrança e política (roda antes de subir o Paperclip)
  approvals list [--state S]     lista pedidos
  approvals request ...          cria pedido para um arquivo/pasta (--action, --material, --target, --reason)
  approvals approve ID --by NOME aprova (recusa se o material mudou desde o pedido)
  approvals reject ID --by NOME  recusa
  approvals check ...            sai com 0 se a ação pode seguir para este material, 3 se não
  fence ARQUIVO --source ORIGEM  imprime o conteúdo externo marcado como dado, com segredos removidos
  office [--port 8780]           escritório local ao vivo (lê o Paperclip)
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from avs import approvals, guard, policy, untrusted


def _approvals(args) -> int:
    con = approvals.connect()
    if args.cmd == "list":
        for r in approvals.listing(con, args.state):
            print(f"#{r['id']:<4} {r['state']:<10} {r['action']:<34} {r['target']}  sha={r['material_sha256'][:12]}"
                  f"  {r['decided_by'] or ''}")
        return 0
    if args.cmd == "request":
        sha = approvals.hash_path(Path(args.material))
        r = approvals.request(con, args.action, args.target or str(Path(args.material).resolve()), sha,
                              requested_by=args.by, reason=args.reason, channel=args.channel)
        print(json.dumps(r, ensure_ascii=False))
        return 0
    if args.cmd in ("approve", "reject"):
        row = next((r for r in approvals.listing(con) if r["id"] == args.id), None)
        current = None
        if args.cmd == "approve" and row and Path(row["target"]).exists():
            current = approvals.hash_path(Path(row["target"]))
        r = approvals.decide(con, args.id, approve=args.cmd == "approve", by=args.by, current_sha=current)
        print(f"Pedido #{r['id']}: {r['state']}")
        return 0
    if args.cmd == "check":
        sha = approvals.hash_path(Path(args.material))
        ok, why = approvals.check(con, args.action, args.target or str(Path(args.material).resolve()), sha,
                                  channel=args.channel)
        print(("LIBERADO: " if ok else "BLOQUEADO: ") + why)
        return 0 if ok else 3
    return 2


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m avs", description=__doc__,
                                 formatter_class=argparse.RawTextHelpFormatter)
    sub = ap.add_subparsers(dest="group", required=True)
    sub.add_parser("doctor")
    a = sub.add_parser("approvals").add_subparsers(dest="cmd", required=True)
    a_list = a.add_parser("list")
    a_list.add_argument("--state", choices=["pending", "approved", "rejected", "superseded"])
    for name in ("request", "check"):
        p = a.add_parser(name)
        p.add_argument("--action", required=True)
        p.add_argument("--material", required=True, help="arquivo ou pasta que será publicado/usado")
        p.add_argument("--target", help="identificador estável do alvo (padrão: caminho do material)")
        p.add_argument("--channel")
        if name == "request":
            p.add_argument("--reason", default="")
            p.add_argument("--by", default="agente")
    for name in ("approve", "reject"):
        p = a.add_parser(name)
        p.add_argument("id", type=int)
        p.add_argument("--by", default="presidente")
    f = sub.add_parser("fence")
    f.add_argument("file")
    f.add_argument("--source", required=True)
    o = sub.add_parser("office")
    o.add_argument("--port", type=int, default=8780)
    args = ap.parse_args(argv)

    try:
        if args.group == "doctor":
            policy.load()
            problems = guard.billing_problems()
            for p in problems:
                print("ERRO:", p)
            print("OK: política válida e nenhuma variável que cobra por API." if not problems else "")
            return 1 if problems else 0
        if args.group == "approvals":
            return _approvals(args)
        if args.group == "fence":
            text = Path(args.file).read_text(encoding="utf-8", errors="replace")
            flags = untrusted.injection_flags(text)
            if flags:
                print(f"AVISO: possíveis instruções embutidas: {', '.join(flags)}", file=sys.stderr)
            print(untrusted.fence(text, args.source))
            return 0
        if args.group == "office":
            from avs import office
            return office.serve(args.port)
    except (approvals.ApprovalError, policy.PolicyError) as e:
        print("ERRO:", e, file=sys.stderr)
        return 2
    return 2


if __name__ == "__main__":
    sys.exit(main())
