"""Escritório local ao vivo: mostra o que os agentes estão fazendo, lido do Paperclip.

Segurança (trazida do painel do Moraria-Works):
- escuta só em 127.0.0.1; recusa Host diferente de 127.0.0.1/localhost na porta certa
- token aleatório guardado em $AVS_STATE_DIR/office.token (permissão 600); sem token, 401
- primeiro acesso com ?t=TOKEN vira cookie HttpOnly SameSite=Strict, comparado com compare_digest
- só leitura (GET); CSP sem scripts; todo texto vindo de dados passa por html.escape
A página se atualiza sozinha a cada 10 s (meta refresh, sem JavaScript).
"""
from __future__ import annotations

import datetime as dt
import html
import json
import os
import secrets
import subprocess
import time
from http.cookies import SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from avs import approvals

STATE_DIR = Path(os.environ.get("AVS_STATE_DIR", Path.home() / ".avs"))
DATA = os.environ.get("PAPERCLIP_DATA", str(Path.home() / ".paperclip-avs"))
CSP = ("default-src 'none'; style-src 'unsafe-inline'; img-src data:; form-action 'none'; "
       "frame-ancestors 'none'; base-uri 'none'")
ROOMS = [("Diretoria", {"ceo"}), ("Operações e finanças", {"pm", "cfo"}), ("Auditoria", {"security", "qa"}),
         ("Engenharia", {"cto", "engineer", "devops"}), ("Mercado e vendas", {"researcher", "cmo", "designer"}),
         ("Produtos e geral", {"general"})]
TOOL = {"claude_local": "Claude Code", "codex_local": "Codex CLI", "grok_local": "Grok Build",
        "process": "código, sem IA"}
CSS = """
*{box-sizing:border-box}
body{margin:0;font:15px/1.5 system-ui,sans-serif;background:#efe6d6;color:#1d1a16}
@media(prefers-color-scheme:dark){body{background:#17140f;color:#f1ebe0}
.room,.side{background:#221d16!important}
}
header{padding:16px 20px}
h1{margin:0;font-size:26px}
header p{margin:2px 0 0;opacity:.7}
main{display:grid;grid-template-columns:minmax(0,1fr) 340px;gap:14px;padding:0 20px 24px}
@media(max-width:860px){main{grid-template-columns:minmax(0,1fr)}
}
.floor{display:grid;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));gap:12px;
border:8px solid #3b3229;padding:12px;
background:repeating-linear-gradient(90deg,#d9c3a0 0 46px,#cfb48c 46px 48px)}
.room{background:#fffaf1;border-radius:6px;padding:10px}
.room h2{margin:0 0 8px;font-size:15px}
.desks{display:flex;flex-wrap:wrap;gap:8px}
.desk{flex:1 1 140px;border-radius:8px;padding:8px;border-left:6px solid #8a8073;background:rgba(0,0,0,.04)}
.desk b,.desk span,.desk i,.desk em{display:block}
.desk span,.desk i{font-size:12.5px;opacity:.75}
.desk em{font-style:normal;font-weight:600;font-size:13px}
.work{border-color:#1f9d55}
.work em{color:#1f9d55}
.wait{border-color:#d98a00}
.fail{border-color:#d63a2f}
.fail em{color:#d63a2f}
.off{opacity:.6}
.side{background:#fffaf1;border-radius:10px;padding:12px 14px}
.side h3{margin:4px 0 6px}
ul{margin:0;padding-left:18px}
li{margin:4px 0}
li.failed{color:#d63a2f}
time{opacity:.6;margin-right:6px}
code{display:block;font-size:12px;opacity:.8;overflow-wrap:anywhere}
.alert{background:#d63a2f;color:#fff;padding:8px 12px;border-radius:8px}
"""


# ------------------------------------------------------------------ token
def load_token(path: Path | None = None) -> str:
    path = path or STATE_DIR / "office.token"
    if path.exists():
        tok = path.read_text().strip()
        if len(tok) >= 32:
            return tok
    path.parent.mkdir(parents=True, exist_ok=True)
    tok = secrets.token_urlsafe(32)
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w") as f:
        f.write(tok)
    return tok


# ------------------------------------------------------------------ dados
def _pc(*args):
    out = subprocess.run(["paperclipai", *args, "-d", DATA, "--json"], capture_output=True, text=True, timeout=30)
    if out.returncode:
        raise RuntimeError(out.stderr.strip()[-300:] or "paperclipai falhou")
    d = json.loads(out.stdout or "[]")
    return d if isinstance(d, list) else d.get("items", d)


def snapshot(company_id: str) -> dict:
    """Lê o estado real do Paperclip. Erros viram aviso na página, nunca exceção."""
    snap = {"at": dt.datetime.now(dt.UTC), "agents": [], "runs": [], "issues": [], "error": None}
    try:
        snap["agents"] = _pc("agent", "list", "-C", company_id)
        snap["runs"] = _pc("run", "list", "-C", company_id)[:200]
        snap["issues"] = _pc("issue", "list", "-C", company_id)
    except Exception as e:  # noqa: BLE001 - mostrado na página
        snap["error"] = str(e)
    try:
        snap["pending"] = approvals.listing(approvals.connect(), "pending")
    except Exception:  # noqa: BLE001
        snap["pending"] = []
    return snap


# ------------------------------------------------------------------ apresentação
def _e(v) -> str:
    return html.escape("" if v is None else str(v), quote=True)


def _since(stamp: str | None, now: dt.datetime) -> str:
    if not stamp:
        return ""
    t = dt.datetime.fromisoformat(stamp.replace("Z", "+00:00"))
    s = int((now - t).total_seconds())
    return f"há {s}s" if s < 60 else f"há {s // 60} min" if s < 3600 else f"há {s // 3600} h"


def agent_state(agent: dict, runs: list[dict], issues: dict) -> tuple[str, str]:
    """(classe, legenda) a partir do estado real do agente e das execuções em andamento."""
    active = [r for r in runs if r.get("agentId") == agent["id"] and r.get("status") in ("running", "queued")]
    if active:
        iss = issues.get(active[0].get("contextIssueId"), {})
        return "work", f"trabalhando em {iss.get('identifier', 'tarefa')}"
    st = agent.get("status")
    if agent.get("lifecycleState") not in (None, "ready"):
        return "wait", "aguardando login/teste"
    if st == "paused":
        return ("wait", "aguardando login/teste") if agent.get("lifecycleError") else ("off", "pausado")
    if st in ("error", "failed"):
        return "fail", "com erro"
    last = next((r for r in runs if r.get("agentId") == agent["id"]), None)
    if last and last.get("status") == "failed":
        return "fail", "última execução falhou"
    return "idle", "ocioso"


def render(snap: dict, company_name: str) -> str:
    now = snap["at"]
    issues = {i["id"]: i for i in snap["issues"]}
    runs = sorted(snap["runs"], key=lambda r: r.get("startedAt") or r.get("createdAt") or "", reverse=True)
    names = {a["id"]: a["name"] for a in snap["agents"]}
    rooms_html = []
    for room, roles in ROOMS:
        members = [a for a in snap["agents"] if a.get("role") in roles]
        if not members:
            continue
        desks = []
        for a in members:
            cls, label = agent_state(a, runs, issues)
            tool = TOOL.get(a.get("adapterType"), a.get("adapterType"))
            desks.append(f'<div class="desk {cls}"><b>{_e(a["name"])}</b>'
                         f'<span>{_e(a.get("title") or a.get("role"))}</span>'
                         f'<i>{_e(tool)}</i><em>{_e(label)}</em></div>')
        rooms_html.append(f'<section class="room"><h2>{_e(room)}</h2>'
                          f'<div class="desks">{"".join(desks)}</div></section>')
    feed = []
    for r in runs[:15]:
        iss = issues.get(r.get("contextIssueId"), {})
        feed.append(f'<li class="{_e(r.get("status"))}"><time>{_e(_since(r.get("startedAt"), now))}</time>'
                    f'{_e(names.get(r.get("agentId"), "agente"))}: {_e(r.get("status"))}'
                    f'{" em " + _e(iss.get("identifier")) + " — " + _e(iss.get("title")) if iss else ""}</li>')
    pend = "".join(f'<li>#{p["id"]} {_e(p["action"])} — {_e(p["reason"] or p["target"])}'
                   f'<code>python3 -m avs approvals approve {p["id"]} --by presidente</code></li>'
                   for p in snap["pending"])
    erro = f'<p class="alert">Não consegui ler o Paperclip: {_e(snap["error"])}</p>' if snap["error"] else ""
    return f"""<!DOCTYPE html><html lang="pt-BR"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1"><meta http-equiv="refresh" content="10">
<title>Escritório — {_e(company_name)}</title><style>{CSS}</style></head><body>
<header><h1>Escritório — {_e(company_name)}</h1>
<p>Estado real lido do Paperclip às {now:%H:%M:%S} UTC. Atualiza a cada 10 s.</p>{erro}</header>
<main><div class="floor">{"".join(rooms_html) or "<p>Nenhum agente ainda.</p>"}</div>
<aside class="side"><h3>Pedidos de aprovação</h3>{f"<ul>{pend}</ul>" if pend else "<p>Nenhum pedido pendente.</p>"}
<h3>Últimas execuções</h3>{f"<ul>{''.join(feed)}</ul>" if feed else "<p>Nenhuma execução ainda.</p>"}
</aside></main></body></html>"""


# ------------------------------------------------------------------ servidor
def make_handler(token: str, port: int, company_id: str, company_name: str, snap_fn=snapshot, ttl: float = 5.0):
    cache: dict = {"t": 0.0, "html": ""}

    class Handler(BaseHTTPRequestHandler):
        server_version = "avs-office"

        def log_message(self, *a):  # sem logs de acesso no terminal
            pass

        def _send(self, status: int, body: str, extra: dict | None = None):
            data = body.encode()
            self.send_response(status)
            for k, v in {"Content-Type": "text/html; charset=utf-8", "Content-Security-Policy": CSP,
                         "X-Content-Type-Options": "nosniff", "Referrer-Policy": "no-referrer",
                         "Cache-Control": "no-store", "Content-Length": str(len(data)), **(extra or {})}.items():
                self.send_header(k, v)
            self.end_headers()
            self.wfile.write(data)

        def do_GET(self):
            if self.headers.get("Host") not in (f"127.0.0.1:{port}", f"localhost:{port}"):
                return self._send(421, "Host não permitido")
            url = urlparse(self.path)
            given = (parse_qs(url.query).get("t") or [""])[0]
            if given:
                if not secrets.compare_digest(given, token):
                    return self._send(401, "Token inválido")
                return self._send(303, "", {"Location": "/", "Set-Cookie":
                                  f"avs_office={token}; HttpOnly; SameSite=Strict; Path=/"})
            cookie = SimpleCookie(self.headers.get("Cookie", "")).get("avs_office")
            if not cookie or not secrets.compare_digest(cookie.value, token):
                return self._send(401, "Abra o endereço completo impresso no terminal (com ?t=...).")
            if url.path != "/":
                return self._send(404, "Não encontrado")
            if time.monotonic() - cache["t"] > ttl:
                cache["html"] = render(snap_fn(company_id), company_name)
                cache["t"] = time.monotonic()
            return self._send(200, cache["html"])

        def do_POST(self):
            return self._send(405, "Somente leitura")

    return Handler


def serve(port: int = 8780) -> int:
    env_file = Path(__file__).resolve().parent.parent / ".company.env"
    if not env_file.exists():
        print("Rode o bootstrap antes (scripts/bootstrap-company.py): falta .company.env")
        return 2
    company_id = next(line.split("=", 1)[1].strip() for line in env_file.read_text().splitlines()
                      if line.startswith("COMPANY_ID="))
    name = os.environ.get("COMPANY_NAME", "Autonomous Venture Studio")
    token = load_token()
    srv = ThreadingHTTPServer(("127.0.0.1", port), make_handler(token, port, company_id, name))
    print(f"Escritório: http://127.0.0.1:{port}/?t={token}", flush=True)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    return 0
