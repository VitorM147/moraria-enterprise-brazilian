"""Helper mínimo: chama a CLI do Paperclip com as credenciais do run atual."""
import json, os, subprocess

def cli(*args, parse=True):
    base = ["paperclipai", *args,
            "--api-base", os.environ["PAPERCLIP_API_URL"],
            "--api-key", os.environ["PAPERCLIP_API_KEY"],
            "--run-id", os.environ["PAPERCLIP_RUN_ID"]]
    if parse:
        base.append("--json")
    out = subprocess.run(base, capture_output=True, text=True)
    if out.returncode != 0:
        raise RuntimeError(f"{' '.join(args[:2])} falhou: {out.stderr.strip()[:500]}")
    return json.loads(out.stdout) if parse and out.stdout.strip() else out.stdout

def inbox():
    data = cli("agent", "inbox")
    items = data if isinstance(data, list) else data.get("items", data.get("issues", []))
    return [i for i in items if i.get("status") in ("todo", "backlog", "in_progress")]
