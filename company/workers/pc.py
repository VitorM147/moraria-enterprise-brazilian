"""Biblioteca comum dos workers determinísticos.

- Fala com o Paperclip pela CLI oficial. Credenciais do run (PAPERCLIP_API_URL, PAPERCLIP_API_KEY,
  PAPERCLIP_RUN_ID) chegam por variável de ambiente e NUNCA vão para a linha de comando, onde
  apareceriam em `ps` para outros processos.
- Só lê arquivos de dados dentro de DATA_DIR (company/data por padrão).
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:  # torna o pacote avs/ importável pelos workers
    sys.path.insert(0, str(REPO_ROOT))

DATA_DIR = Path(os.environ.get("AVS_DATA_DIR", Path(__file__).resolve().parent.parent / "data")).resolve()
OPEN_STATUSES = ("todo", "backlog", "in_progress")


class TaskInputError(ValueError):
    """Entrada da tarefa inválida: o agente registra o motivo na tarefa em vez de tentar de novo."""


class PaperclipError(RuntimeError):
    """A CLI do Paperclip devolveu erro."""


def safe_data_path(ref: str, base: Path = DATA_DIR) -> Path:
    """Resolve `ref` dentro de `base`. Recusa caminhos que saiam dela (../, absolutos, links)."""
    ref = (ref or "").strip()
    if not ref:
        raise TaskInputError("nenhum arquivo informado")
    candidate = (base / ref).resolve()
    if candidate != base and base not in candidate.parents:
        raise TaskInputError(f"arquivo fora da pasta de dados autorizada: {ref}")
    if not candidate.is_file():
        raise TaskInputError(f"arquivo não encontrado na pasta de dados: {ref}")
    return candidate


def field_from_description(description: str | None, key: str) -> str:
    """Lê `key: valor` numa linha da descrição da tarefa. Ex.: 'csv: oportunidades.csv'."""
    for line in (description or "").splitlines():
        name, sep, value = line.partition(":")
        if sep and name.strip().lower() == key:
            value = value.strip()
            if value:
                return value.split()[0]
    raise TaskInputError(f"a descrição da tarefa precisa de uma linha '{key}: <valor>'")


def cli(*args: str, parse: bool = True):
    cmd = ["paperclipai", *args] + (["--json"] if parse else [])
    out = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
    if out.returncode != 0:
        raise PaperclipError(f"{' '.join(args[:2])}: {out.stderr.strip()[:500]}")
    if not parse:
        return out.stdout
    return json.loads(out.stdout) if out.stdout.strip() else {}


def _items(data):
    return data if isinstance(data, list) else data.get("items", data.get("issues", []))


def inbox() -> list[dict]:
    return [i for i in _items(cli("agent", "inbox")) if i.get("status") in OPEN_STATUSES]


def list_issues() -> list[dict]:
    return _items(cli("issue", "list", "-C", os.environ["PAPERCLIP_COMPANY_ID"]))


def checkout(issue_id: str) -> None:
    cli("issue", "checkout", issue_id, "--agent-id", os.environ["PAPERCLIP_AGENT_ID"],
        "--expected-statuses", ",".join(OPEN_STATUSES))


def put_document(issue_id: str, key: str, title: str, body: str, summary: str = "") -> None:
    """Cria ou atualiza o documento. Idempotente: em nova tentativa, grava sobre a revisão atual."""
    try:
        rev = cli("issue", "document:get", issue_id, key).get("latestRevisionId")
    except PaperclipError:
        rev = None
    fd, tmp = tempfile.mkstemp(suffix=".md")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(body)
        args = ["issue", "document:put", issue_id, key, "--title", title, "--body-file", tmp]
        if summary:
            args += ["--change-summary", summary]
        if rev:
            args += ["--base-revision-id", rev]
        cli(*args)
    finally:
        os.unlink(tmp)


def finish(issue_id: str, comment: str) -> None:
    cli("issue", "update", issue_id, "--status", "done", "--comment", comment)


def api_base() -> str:
    """URL da API do Paperclip, só http(s) e só na própria máquina (nunca file:// nem host externo)."""
    base = os.environ["PAPERCLIP_API_URL"].rstrip("/")
    parsed = urllib.parse.urlparse(base)
    if parsed.scheme not in ("http", "https") or parsed.hostname not in ("127.0.0.1", "localhost", "::1"):
        raise PaperclipError(f"PAPERCLIP_API_URL recusada: {base!r} (esperado http://127.0.0.1:porta)")
    return base


def api_patch(path: str, payload: dict) -> dict:
    """PATCH direto na API, para campos que a CLI não expõe. Mesmas credenciais do run, por cabeçalho."""
    req = urllib.request.Request(  # noqa: S310 - esquema e host validados em api_base()
        api_base() + path, method="PATCH",
        data=json.dumps(payload).encode(),
        headers={"content-type": "application/json",
                 "authorization": "Bearer " + os.environ["PAPERCLIP_API_KEY"],
                 "x-paperclip-run-id": os.environ.get("PAPERCLIP_RUN_ID", "")})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:  # noqa: S310 - validado em api_base()
            return json.loads(r.read() or b"{}")
    except urllib.error.HTTPError as e:
        raise PaperclipError(f"PATCH {path}: {e.code} {e.read()[:300]!r}") from None


def block_payload(reason: str, agent_id: str) -> dict:
    """O Paperclip só aceita 'blocked' dizendo quem desbloqueia, e um agente só pode nomear a si mesmo.
    O agente fica como dono, e a ação descrita é esperar a correção humana: ele não altera a entrada sozinho."""
    return {"status": "blocked",
            "unblockDescriptor": {"owner": {"agentId": agent_id},
                                  "action": "Aguardar o presidente corrigir a descrição da tarefa "
                                            "e voltar o status para todo."},
            "comment": f"Bloqueado pelo worker: {reason}. Corrija a descrição e volte a tarefa para 'todo'."}


def block(issue_id: str, reason: str) -> None:
    """Entrada inválida: bloqueia a tarefa com o motivo, para um humano corrigir. Não relança."""
    api_patch(f"/api/issues/{issue_id}", block_payload(reason, os.environ["PAPERCLIP_AGENT_ID"]))


def run(handle) -> int:
    """Laço padrão: processa cada tarefa aberta; erro de entrada bloqueia só aquela tarefa."""
    items = inbox()
    if not items:
        print("Sem trabalho: ocioso, nenhuma chamada a modelo.")
        return 0
    failures = 0
    for issue in items:
        iid = issue["id"]
        checkout(iid)
        full = cli("issue", "get", iid)
        try:
            print(handle(full))
        except TaskInputError as e:
            try:
                block(iid, str(e))
                print(f"BLOQUEADO {issue.get('identifier')}: {e}")
            except PaperclipError as err:
                failures += 1
                print(f"ERRO ao bloquear {issue.get('identifier')} ({e}): {err}")
        except PaperclipError as e:
            failures += 1
            print(f"ERRO {issue.get('identifier')}: {e}")
    return 1 if failures else 0
