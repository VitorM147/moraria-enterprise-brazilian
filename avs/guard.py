"""Trava de cobrança e remoção de segredos (ideias trazidas do autonomous-company-zero-cost).

Por que importa: se ANTHROPIC_API_KEY ou OPENAI_API_KEY estiver no ambiente, Claude Code e Codex
cobram por API em vez de usar a assinatura. `python -m avs doctor` recusa subir nesse caso, e
`scrubbed_env` remove essas variáveis do ambiente que vai para os agentes.
"""
from __future__ import annotations

import os
import re
from collections.abc import Mapping

from avs import policy

SECRET_PATTERNS = (
    re.compile(r"sk-(?:ant-|proj-)?[A-Za-z0-9_-]{16,}"),
    re.compile(r"xai-[A-Za-z0-9]{16,}"),
    re.compile(r"AKIA[0-9A-Z]{16}"),
    re.compile(r"gh[pousr]_[A-Za-z0-9]{30,}"),
    re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----[\s\S]*?-----END [A-Z ]*PRIVATE KEY-----"),
    re.compile(r"(?i)\b(bearer)\s+[A-Za-z0-9._~+/=-]{20,}"),
)


def billing_problems(env: Mapping[str, str] | None = None, data: dict | None = None) -> list[str]:
    env = os.environ if env is None else env
    return [f"{name} está definida: as CLIs cobrariam por API em vez de usar a assinatura. "
            f"Remova-a do ambiente (e do .env)."
            for name in policy.forbidden_env(data) if env.get(name, "").strip()]


def scrubbed_env(env: Mapping[str, str] | None = None, data: dict | None = None) -> dict[str, str]:
    env = os.environ if env is None else env
    forbidden = set(policy.forbidden_env(data))
    return {k: v for k, v in env.items() if k not in forbidden}


def redact(text: str) -> str:
    for pattern in SECRET_PATTERNS:
        text = pattern.sub(lambda m: (m.group(1) + " " if m.lastindex else "") + "[REMOVIDO]", text)
    return text
