"""Classificação de cota sem falso positivo."""
import datetime as dt
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from avs import quota  # noqa: E402

NOW = dt.datetime(2026, 12, 5, 15, 0, tzinfo=dt.timezone.utc)


class Classificar(unittest.TestCase):
    def test_sucesso_que_fala_de_cota_nao_e_cota(self):
        texto = "Analisei a cota de importação e o rate limit da API do cliente. Usage limit reached no fornecedor."
        self.assertEqual(quota.classify("claude", 0, texto).kind, "ok")

    def test_falha_comum_que_menciona_quota(self):
        self.assertEqual(quota.classify("claude", 1, "Erro: quota de disco do projeto excedida").kind, "fail")

    def test_claude_limite_com_epoch(self):
        v = quota.classify("claude", 1, "Claude AI usage limit reached|1764954000")
        self.assertEqual(v.kind, "quota")
        self.assertEqual(v.reset_at, dt.datetime.fromtimestamp(1764954000, dt.timezone.utc))

    def test_claude_limite_com_horario(self):
        v = quota.classify("claude", 1, "You've hit your limit · resets 11pm", now=NOW)
        self.assertEqual(v.kind, "quota")
        self.assertIsNotNone(v.reset_at)
        self.assertGreater(v.reset_at, NOW)

    def test_codex(self):
        self.assertEqual(quota.classify("codex", 1, "ERROR: You've hit your usage limit. Try again later.").kind, "quota")
        self.assertEqual(quota.classify("codex", 1, '{"code":"usage_limit_reached"}').kind, "quota")

    def test_padrao_de_outro_provedor_nao_vale(self):
        self.assertEqual(quota.classify("grok", 1, "Claude AI usage limit reached|1764954000").kind, "fail")

    def test_so_olha_o_fim_da_saida(self):
        texto = "You've hit your usage limit\n" + "\n".join(f"linha {i}" for i in range(40)) + "\nTraceback: KeyError"
        self.assertEqual(quota.classify("codex", 1, texto).kind, "fail")

    def test_grok_com_contexto(self):
        self.assertEqual(quota.classify("grok", 1, "grok: rate limit exceeded, try later").kind, "quota")
        self.assertEqual(quota.classify("grok", 1, "HTTP 429 Too Many Requests").kind, "quota")

    def test_login(self):
        self.assertEqual(quota.classify("claude", 1, "Not logged in. Please run /login").kind, "auth")

    def test_horario_invalido_ignorado(self):
        self.assertIsNone(quota.reset_time("resets 27:99", NOW))


class TarefasParadas(unittest.TestCase):
    def run_(self, issue, status="failed", adapter="claude_local", err="", t="2026-12-05T08:00:00Z"):
        return {"contextIssueId": issue, "status": status, "adapterType": adapter, "agentId": "ag",
                "error": err, "startedAt": t, "finishedAt": t}

    def test_so_ultima_execucao_e_so_tarefa_aberta(self):
        issues = [{"id": "A", "status": "in_progress"}, {"id": "B", "status": "done"}, {"id": "C", "status": "todo"}]
        runs = [self.run_("A", err="Claude AI usage limit reached|1764900000", t="2026-12-05T07:00:00Z"),
                self.run_("A", status="succeeded", t="2026-12-05T09:00:00Z"),
                self.run_("B", err="Claude AI usage limit reached|1764900000"),
                self.run_("C", adapter="codex_local", err="You've hit your usage limit")]
        out = quota.stalled_by_quota(runs, issues, NOW)
        self.assertEqual([o["issue"]["id"] for o in out], ["C"])
        self.assertTrue(out[0]["ready"])  # 08:00 + 5 h de reserva < 15:00

    def test_ainda_nao_resetou(self):
        issues = [{"id": "A", "status": "in_progress"}]
        runs = [self.run_("A", err="Claude AI usage limit reached|1796518800")]  # 2026-12-06 01:00 UTC
        out = quota.stalled_by_quota(runs, issues, NOW)
        self.assertFalse(out[0]["ready"])

    def test_adaptador_de_codigo_ignorado(self):
        issues = [{"id": "A", "status": "todo"}]
        runs = [self.run_("A", adapter="process", err="usage limit reached")]
        self.assertEqual(quota.stalled_by_quota(runs, issues, NOW), [])


if __name__ == "__main__":
    unittest.main()
