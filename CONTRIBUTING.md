# Como contribuir

1. Um branch por mudança, um commit por ideia, mensagem dizendo **o porquê**.
2. Antes de abrir o PR, rode localmente:
   ```bash
   ruff check .
   python3 -m unittest discover -s tests/unit
   bash scripts/check-no-paid-keys.sh
   bash tests/integration/test_handoff.sh   # precisa do Paperclip rodando (scripts/start.sh)
   ```
3. Regra nova de governança vai em `governance/policy.toml` (nunca no código) e ganha teste em
   `tests/unit/test_policy.py`.
4. Nada de dependência fora da biblioteca padrão sem discussão: o projeto roda com Python 3.11+ puro.
5. Nunca versione credenciais. O CI roda gitleaks no histórico inteiro.
