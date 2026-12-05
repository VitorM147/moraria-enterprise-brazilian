"""Aprovações do presidente travadas pelo SHA-256 do material (ideia trazida do Moraria-Works).

- Uma aprovação vale só para o material exato que foi aprovado. Mudou um byte, precisa aprovar de novo.
- Pedido novo para a mesma ação e o mesmo alvo com material diferente substitui o anterior (superseded).
- Transições em SQLite com BEGIN IMMEDIATE: duas decisões simultâneas não aprovam duas vezes.
- Ações verdes não geram pedido; ações sempre proibidas são recusadas (governance/policy.toml).
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import os
import sqlite3
from contextlib import contextmanager
from pathlib import Path

from avs import policy

STATE_DIR = Path(os.environ.get("AVS_STATE_DIR", Path.home() / ".avs"))
SCHEMA = """
CREATE TABLE IF NOT EXISTS approvals (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  action TEXT NOT NULL,
  channel TEXT,
  target TEXT NOT NULL,
  material_sha256 TEXT NOT NULL,
  reason TEXT NOT NULL DEFAULT '',
  requested_by TEXT NOT NULL,
  state TEXT NOT NULL CHECK (state IN ('pending','approved','rejected','superseded')),
  decided_by TEXT,
  decided_at TEXT,
  created_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS approvals_lookup ON approvals(action, target, state);
"""


class ApprovalError(RuntimeError):
    pass


def now() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")


def hash_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def hash_json(obj) -> str:
    return hash_bytes(json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode())


def hash_path(path: Path) -> str:
    """Arquivo: hash do conteúdo. Pasta: hash dos caminhos relativos e conteúdos, em ordem."""
    path = Path(path)
    if path.is_file():
        return hash_bytes(path.read_bytes())
    if path.is_dir():
        h = hashlib.sha256()
        for f in sorted(p for p in path.rglob("*") if p.is_file()):
            h.update(f.relative_to(path).as_posix().encode() + b"\0" + hash_bytes(f.read_bytes()).encode() + b"\n")
        return h.hexdigest()
    raise ApprovalError(f"material não encontrado: {path}")


def connect(db_path: Path | None = None) -> sqlite3.Connection:
    db_path = Path(db_path or STATE_DIR / "approvals.db")
    db_path.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(db_path, timeout=10, isolation_level=None)
    con.row_factory = sqlite3.Row
    con.executescript(SCHEMA)
    return con


@contextmanager
def tx(con: sqlite3.Connection):
    con.execute("BEGIN IMMEDIATE")
    try:
        yield con
        con.execute("COMMIT")
    except BaseException:
        con.execute("ROLLBACK")
        raise


def request(con, action: str, target: str, sha: str, *, requested_by: str, reason: str = "",
            channel: str | None = None, data: dict | None = None) -> dict:
    if not policy.needs_approval(action, channel, data):
        raise ApprovalError(f"'{action}' é verde (ou canal já autorizado): não precisa de aprovação")
    with tx(con):
        same = con.execute("SELECT * FROM approvals WHERE action=? AND target=? AND material_sha256=? "
                           "AND state IN ('pending','approved') ORDER BY id DESC LIMIT 1",
                           (action, target, sha)).fetchone()
        if same:
            return dict(same)
        con.execute("UPDATE approvals SET state='superseded', decided_at=? WHERE action=? AND target=? "
                    "AND state IN ('pending','approved')", (now(), action, target))
        cur = con.execute("INSERT INTO approvals(action, channel, target, material_sha256, reason, requested_by, "
                          "state, created_at) VALUES (?,?,?,?,?,?,'pending',?)",
                          (action, channel, target, sha, reason, requested_by, now()))
        return dict(con.execute("SELECT * FROM approvals WHERE id=?", (cur.lastrowid,)).fetchone())


def decide(con, approval_id: int, *, approve: bool, by: str, current_sha: str | None = None) -> dict:
    """Decide um pedido pendente. Se current_sha vier, recusa quando o material mudou desde o pedido."""
    with tx(con):
        row = con.execute("SELECT * FROM approvals WHERE id=?", (approval_id,)).fetchone()
        if not row:
            raise ApprovalError(f"pedido {approval_id} não existe")
        if row["state"] != "pending":
            raise ApprovalError(f"pedido {approval_id} já está '{row['state']}'")
        if approve and current_sha is not None and current_sha != row["material_sha256"]:
            raise ApprovalError(f"o material mudou desde o pedido {approval_id}; peça de novo")
        con.execute("UPDATE approvals SET state=?, decided_by=?, decided_at=? WHERE id=? AND state='pending'",
                    ("approved" if approve else "rejected", by, now(), approval_id))
        return dict(con.execute("SELECT * FROM approvals WHERE id=?", (approval_id,)).fetchone())


def check(con, action: str, target: str, sha: str, *, channel: str | None = None,
          approval_id: int | None = None, data: dict | None = None) -> tuple[bool, str]:
    """(True, motivo) se a ação pode seguir para exatamente este material."""
    if not policy.needs_approval(action, channel, data):
        return True, "ação verde ou canal autorizado"
    sql = "SELECT * FROM approvals WHERE action=? AND target=? AND state='approved'"
    args: list = [action, target]
    if approval_id is not None:
        sql += " AND id=?"
        args.append(approval_id)
    rows = con.execute(sql + " ORDER BY id DESC", args).fetchall()
    for r in rows:
        if r["material_sha256"] == sha:
            return True, f"aprovado no pedido {r['id']} por {r['decided_by']}"
    if rows:
        return False, "existe aprovação, mas o material mudou depois dela: precisa aprovar de novo"
    return False, "sem aprovação para este material"


def listing(con, state: str | None = None) -> list[dict]:
    sql, args = "SELECT * FROM approvals", []
    if state:
        sql, args = sql + " WHERE state=?", [state]
    return [dict(r) for r in con.execute(sql + " ORDER BY id DESC", args)]
