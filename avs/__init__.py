"""Autonomous Venture Studio: código próprio que roda ao lado do Paperclip.

Só biblioteca padrão (Python 3.11+). Módulos:
- policy: governança lida de governance/policy.toml
- approvals: aprovações travadas pelo SHA-256 do material (SQLite)
- guard: trava de cobrança e remoção de segredos
- untrusted: conteúdo externo marcado como dado
- quota: classificação de falhas por cota
- office: escritório local ao vivo (lê o Paperclip)
"""

__version__ = "0.3.0"
