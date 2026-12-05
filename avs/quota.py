"""Classifica falhas das CLIs de IA: cota esgotada, login expirado ou erro comum.

Diferente de procurar a palavra "quota" em toda a saída (falso positivo quando o agente apenas
escreve sobre cotas), aqui:
- só se classifica execução que FALHOU (código de saída diferente de zero);
- só se olha o fim da saída (as últimas linhas, onde a CLI imprime o motivo);
- os padrões são os das mensagens de cada CLI, ancorados em frases completas.
Mensagens das CLIs mudam com as versões: os padrões ficam aqui, num lugar só, com testes.
"""
from __future__ import annotations

import datetime as dt
import re
from dataclasses import dataclass

TAIL_LINES = 25

_QUOTA = {
    "claude": [
        r"claude (ai )?usage limit reached",
        r"you've (hit|reached) your (usage )?limit",
        r"\b5-hour limit reached\b",
        r"weekly limit reached",
    ],
    "codex": [
        r"you've hit your usage limit",
        r"\busage_limit_reached\b",
        r"usage limit (has been )?reached",
        r"\brate_limit_exceeded\b",
    ],
    # Texto exato do Grok Build não confirmado: só sinais inequívocos (menção ao grok/xai ou HTTP 429).
    "grok": [
        r"\b(grok|xai)\b[^\n]{0,80}\b(usage|rate) limit (reached|exceeded)\b",
        r"\bweekly (usage )?pool (is )?(exhausted|used up)\b",
        r"\bhttp 429\b|\bstatus(code)?[ :=]+429\b",
    ],
}
_AUTH = [
    r"\b(not logged in|please (log ?in|sign in)|invalid api key|authentication (failed|required)|token (has )?expired)\b",
    r"\b401 unauthorized\b",
]
_RESET_EPOCH = re.compile(r"limit reached\|(\d{10})")
_RESET_CLOCK = re.compile(r"resets? (?:at )?(\d{1,2})(?::(\d{2}))?\s*(am|pm)?", re.I)

_COMPILED = {p: [re.compile(x, re.I) for x in pats] for p, pats in _QUOTA.items()}
_AUTH_RX = [re.compile(x, re.I) for x in _AUTH]
ADAPTER_PROVIDER = {"claude_local": "claude", "codex_local": "codex", "grok_local": "grok"}


@dataclass(frozen=True)
class Verdict:
    kind: str                      # ok | quota | auth | fail
    reset_at: dt.datetime | None = None


def _tail(text: str) -> str:
    return "\n".join((text or "").splitlines()[-TAIL_LINES:])


def classify(provider: str, exit_code: int | None, output: str, *, now: dt.datetime | None = None) -> Verdict:
    if exit_code == 0:
        return Verdict("ok")
    tail = _tail(output)
    if any(rx.search(tail) for rx in _COMPILED.get(provider, [])):
        return Verdict("quota", reset_time(tail, now))
    if any(rx.search(tail) for rx in _AUTH_RX):
        return Verdict("auth")
    return Verdict("fail")


def reset_time(text: str, now: dt.datetime | None = None) -> dt.datetime | None:
    m = _RESET_EPOCH.search(text)
    if m:
        return dt.datetime.fromtimestamp(int(m.group(1)), dt.timezone.utc)
    m = _RESET_CLOCK.search(text)
    if not m or now is None:
        return None
    hour, minute, ampm = int(m.group(1)), int(m.group(2) or 0), (m.group(3) or "").lower()
    if ampm == "pm" and hour < 12:
        hour += 12
    if ampm == "am" and hour == 12:
        hour = 0
    if hour > 23 or minute > 59:
        return None
    local = now.astimezone()
    cand = local.replace(hour=hour, minute=minute, second=0, microsecond=0)
    if cand <= local:
        cand += dt.timedelta(days=1)
    return cand.astimezone(dt.timezone.utc)


def stalled_by_quota(runs: list[dict], issues: list[dict], now: dt.datetime,
                     fallback_hours: float = 5.0) -> list[dict]:
    """Tarefas abertas cuja última execução falhou por cota. ready=True se a cota já deve ter voltado."""
    open_ids = {i["id"]: i for i in issues if i.get("status") not in ("done", "cancelled")}
    last: dict[str, dict] = {}
    for r in sorted(runs, key=lambda r: r.get("startedAt") or r.get("createdAt") or ""):
        if r.get("contextIssueId"):
            last[r["contextIssueId"]] = r
    out = []
    for iid, r in last.items():
        provider = ADAPTER_PROVIDER.get(r.get("adapterType", ""))
        if iid not in open_ids or r.get("status") != "failed" or not provider:
            continue
        rj = r.get("resultJson") or {}
        text = "\n".join(str(x) for x in (r.get("error"), rj.get("stderr"), rj.get("stdout")) if x)
        v = classify(provider, 1, text, now=now)
        if v.kind != "quota":
            continue
        finished = r.get("finishedAt") or r.get("startedAt")
        base = dt.datetime.fromisoformat(finished.replace("Z", "+00:00")) if finished else now
        reset = v.reset_at or base + dt.timedelta(hours=fallback_hours)
        out.append({"issue": open_ids[iid], "agentId": r.get("agentId"), "provider": provider,
                    "reset_at": reset, "ready": now >= reset})
    return out
