"""Governança lida de governance/policy.toml. Nenhum agente escreve aqui: o arquivo só muda por commit."""
from __future__ import annotations

import os
import tomllib
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

_DEFAULT_POLICY = Path(__file__).resolve().parent.parent / "governance" / "policy.toml"
POLICY_FILE = Path(os.environ.get("AVS_POLICY_FILE", _DEFAULT_POLICY))
CLASSES = ("green", "yellow", "red")


class PolicyError(ValueError):
    pass


@dataclass(frozen=True)
class Criterion:
    name: str
    weight: float
    invert: bool


@lru_cache(maxsize=4)
def load(path: Path = POLICY_FILE) -> dict:
    with open(path, "rb") as f:
        data = tomllib.load(f)
    validate(data)
    return data


def validate(data: dict) -> None:
    ap = data.get("approvals", {})
    seen: dict[str, str] = {}
    for cls in CLASSES:
        actions = ap.get(cls)
        if not isinstance(actions, list) or not actions:
            raise PolicyError(f"approvals.{cls} precisa ser uma lista não vazia")
        for a in actions:
            if a in seen:
                raise PolicyError(f"ação '{a}' aparece em {seen[a]} e em {cls}")
            seen[a] = cls
    for a in ap.get("always_forbidden", []):
        if a in seen:
            raise PolicyError(f"ação proibida '{a}' também está liberável em {seen[a]}")
    for chan in ap.get("yellow_authorized", {}):
        if seen.get(chan) != "yellow":
            raise PolicyError(f"yellow_authorized.{chan} não é uma ação amarela")
    weights = data.get("opportunity", {}).get("weights", {})
    if not weights:
        raise PolicyError("opportunity.weights vazio")
    for name, w in weights.items():
        if not isinstance(w.get("weight"), (int, float)) or w["weight"] <= 0:
            raise PolicyError(f"peso inválido para '{name}': use número positivo e invert=true para critério negativo")
    fin = data.get("finance", {})
    if fin.get("additional_budget_brl") != 0:
        raise PolicyError("orçamento adicional precisa ser 0 (restrição inegociável)")
    if fin.get("reinvestment_auto_execute") is not False:
        raise PolicyError("reinvestimento nunca executa automaticamente")
    overlap = set(fin.get("revenue_types", [])) & set(fin.get("non_revenue_types", []))
    if overlap:
        raise PolicyError(f"tipo ao mesmo tempo receita e não receita: {overlap}")


def approval_class(action: str, data: dict | None = None) -> str:
    data = data or load()
    ap = data["approvals"]
    if action in ap.get("always_forbidden", []):
        raise PolicyError(f"ação sempre proibida: {action}")
    for cls in CLASSES:
        if action in ap[cls]:
            return cls
    raise PolicyError(f"ação desconhecida: {action} (cadastre em governance/policy.toml)")


def needs_approval(action: str, channel: str | None = None, data: dict | None = None) -> bool:
    data = data or load()
    cls = approval_class(action, data)
    if cls == "green":
        return False
    if cls == "yellow":
        authorized = data["approvals"].get("yellow_authorized", {}).get(action, [])
        return channel is None or channel not in authorized
    return True


def criteria(data: dict | None = None) -> list[Criterion]:
    data = data or load()
    return [Criterion(n, float(w["weight"]), bool(w.get("invert", False)))
            for n, w in data["opportunity"]["weights"].items()]


def kill_signals(data: dict | None = None) -> dict:
    return dict((data or load())["opportunity"]["kill_signals"])


def finance(data: dict | None = None) -> dict:
    return dict((data or load())["finance"])


def forbidden_env(data: dict | None = None) -> list[str]:
    return list((data or load())["billing_guard"]["forbidden_env"])
