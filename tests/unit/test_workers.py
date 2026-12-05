"""Testes unitários dos workers (sem Paperclip, sem rede). Rodar: python3 -m unittest discover -s tests/unit"""
import datetime as dt
import io
import os
import sys
import tempfile
import unittest
from decimal import Decimal
from pathlib import Path

WORKERS = Path(__file__).resolve().parents[2] / "company" / "workers"
sys.path.insert(0, str(WORKERS))

import analyst  # noqa: E402
import cfo  # noqa: E402
import coo  # noqa: E402
import pc  # noqa: E402
import writer  # noqa: E402

HEADER = "oportunidade," + ",".join(analyst.PESOS)


def row(nome="X", **over):
    base = {k: "5" for k in analyst.PESOS}
    base.update({k: str(v) for k, v in over.items()})
    return {"oportunidade": nome, **base}


class SafeDataPath(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.base = Path(self.tmp.name).resolve() / "data"
        self.base.mkdir()
        (self.base / "ok.csv").write_text("x")
        (Path(self.tmp.name) / "segredo.txt").write_text("não pode")

    def tearDown(self):
        self.tmp.cleanup()

    def test_arquivo_dentro_da_pasta(self):
        self.assertEqual(pc.safe_data_path("ok.csv", self.base), self.base / "ok.csv")

    def test_recusa_subir_pasta(self):
        with self.assertRaises(pc.TaskInputError):
            pc.safe_data_path("../segredo.txt", self.base)

    def test_recusa_absoluto_fora(self):
        with self.assertRaises(pc.TaskInputError):
            pc.safe_data_path("/etc/passwd", self.base)

    def test_recusa_link_para_fora(self):
        (self.base / "atalho.csv").symlink_to(Path(self.tmp.name) / "segredo.txt")
        with self.assertRaises(pc.TaskInputError):
            pc.safe_data_path("atalho.csv", self.base)

    def test_recusa_vazio_e_inexistente(self):
        for ref in ("", "   ", "nao-existe.csv"):
            with self.assertRaises(pc.TaskInputError):
                pc.safe_data_path(ref, self.base)


class FieldFromDescription(unittest.TestCase):
    def test_le_campo(self):
        self.assertEqual(pc.field_from_description("Pontuar\ncsv: a.csv extra", "csv"), "a.csv")

    def test_sem_campo_ou_vazio(self):
        for desc in (None, "", "sem campo", "csv:   "):
            with self.assertRaises(pc.TaskInputError):
                pc.field_from_description(desc, "csv")


class Analyst(unittest.TestCase):
    def test_nota_neutra_da_5(self):
        self.assertEqual(analyst.score(analyst.validate_row(row(), 2)), 5.0)

    def test_criterio_negativo_inverte(self):
        bom = analyst.validate_row(row(risco=0), 2)
        ruim = analyst.validate_row(row(risco=10), 2)
        self.assertGreater(analyst.score(bom), analyst.score(ruim))

    def test_valida_faixa_e_numero(self):
        for bad in ({"demanda": 11}, {"demanda": -1}, {"demanda": "alto"}):
            with self.assertRaises(pc.TaskInputError):
                analyst.validate_row(row(**bad), 3)

    def test_aceita_virgula_decimal(self):
        self.assertEqual(analyst.validate_row(row(demanda="7,5"), 2)["demanda"], 7.5)

    def test_sinais_de_encerramento(self):
        r = analyst.validate_row(row(pagamento=1, risco=9), 2)
        flags = analyst.kill_flags(r, analyst.score(r))
        self.assertIn("pouca disposição a pagar", flags)
        self.assertIn("risco alto", flags)
        self.assertEqual(analyst.kill_flags(analyst.validate_row(row(), 2), 5.0), [])
        md = analyst.ranking_markdown([(3.0, "X")], "a.csv", {"X": ["risco alto"]})
        self.assertIn("Sinais de encerramento", md)
        self.assertEqual(writer.parse_ranking(md), [(1, "X", 3.0)])

    def test_csv_sem_coluna_ou_vazio(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "a.csv"
            p.write_text("oportunidade,demanda\nX,5\n")
            with self.assertRaises(pc.TaskInputError):
                analyst.load_rows(p)
            p.write_text(HEADER + "\n")
            with self.assertRaises(pc.TaskInputError):
                analyst.load_rows(p)

    def test_exemplo_do_repositorio_ranqueia(self):
        rows = analyst.load_rows(WORKERS.parent / "data" / "exemplo-oportunidades.csv")
        ranked = analyst.rank(rows)
        self.assertEqual(len(ranked), 5)
        self.assertEqual([s for s, _ in ranked], sorted((s for s, _ in ranked), reverse=True))

    def test_markdown_ida_e_volta_com_redator(self):
        ranked = [(7.5, "A | B"), (6.0, "C")]
        rows = writer.parse_ranking(analyst.ranking_markdown(ranked, "x.csv"))
        self.assertEqual(rows, [(1, "A / B", 7.5), (2, "C", 6.0)])


class Writer(unittest.TestCase):
    def test_sem_tabela(self):
        with self.assertRaises(pc.TaskInputError):
            writer.parse_ranking("# vazio")

    def test_memo_top3_e_resto(self):
        rows = [(i, f"O{i}", 10 - i) for i in range(1, 6)]
        memo = writer.memo_markdown(rows)
        self.assertIn("1. O1", memo)
        self.assertIn("3. O3", memo)
        self.assertNotIn("4. O4", memo)
        self.assertIn("outros 2 itens", memo)

    def test_memo_sem_resto(self):
        self.assertNotIn("outros", writer.memo_markdown([(1, "A", 9.0)]))


class Coo(unittest.TestCase):
    NOW = dt.datetime(2026, 12, 10, 12, tzinfo=dt.UTC)

    def issue(self, ident, status="todo", horas=1, dono=True):
        t = (self.NOW - dt.timedelta(hours=horas)).isoformat().replace("+00:00", "Z")
        return {"id": ident, "identifier": ident, "title": ident, "status": status, "updatedAt": t,
                "assigneeAgentId": "a" if dono else None}

    def test_contagens(self):
        issues = [self.issue("A", horas=50), self.issue("B", "blocked"), self.issue("C", dono=False),
                  self.issue("D", "done", horas=100), self.issue("EU")]
        md, s = coo.queue_report(issues, self.NOW, exclude_id="EU")
        self.assertEqual((s["abertas"], s["concluidas"]), (3, 1))
        self.assertEqual(s["Paradas há mais de 48 h"], 1)
        self.assertEqual(s["Bloqueadas"], 1)
        self.assertEqual(s["Sem responsável"], 1)
        self.assertNotIn("EU", md)

    def test_secao_de_cota(self):
        parada = {"issue": {"identifier": "X-9"}, "provider": "codex", "ready": False,
                  "reset_at": self.NOW + dt.timedelta(hours=2), "agentId": "a"}
        md, s = coo.queue_report([], self.NOW, stalled=[parada])
        self.assertEqual(s["paradas_por_cota"], 1)
        self.assertIn("X-9 (codex): volta após 10/12 14:00 UTC", md)


class Cfo(unittest.TestCase):
    def ledger(self, body):
        return cfo.parse_ledger(io.StringIO("data,unidade,tipo,valor_brl,descricao\n" + body))

    def test_projecao_e_pendente_nao_sao_receita(self):
        s = cfo.summarize(self.ledger("2026-12-01,u,recebido,19.90,x\n2026-12-01,u,taxa,2.50,x\n"
                                      "2026-12-01,u,pendente,19.90,x\n2026-12-01,v,projecao,500,x\n"))
        self.assertEqual(s["lucro"], Decimal("17.40"))
        self.assertEqual(s["vendas"], 1)
        self.assertEqual(s["unidades"]["v"]["recebido"], Decimal("0"))

    def test_sem_erro_de_ponto_flutuante(self):
        s = cfo.summarize(self.ledger("2026-12-01,u,recebido,0.10,x\n2026-12-01,u,recebido,0.20,x\n"))
        self.assertEqual(s["lucro"], Decimal("0.30"))

    def test_rejeita_tipo_valor_e_negativo(self):
        for linha in ("2026-12-01,u,venda,10,x\n", "2026-12-01,u,recebido,dez,x\n", "2026-12-01,u,custo,-5,x\n"):
            with self.assertRaises(pc.TaskInputError):
                self.ledger(linha)

    def test_marcos_e_reinvestimento(self):
        s = cfo.summarize(self.ledger("2026-11-03,u,recebido,150,x\n2026-12-02,u,recebido,2100,x\n"
                                      "2026-12-02,u,taxa,50,x\n"))
        marcos = dict(s["marcos"])
        self.assertTrue(marcos["Primeira venda recebida"])
        self.assertTrue(marcos["R$ 1.000 recebidos (acumulado)"])
        self.assertFalse(marcos["R$ 3.000 recebidos num mês"])
        self.assertEqual(s["ultimo_mes"], "2026-12")
        self.assertEqual(s["lucro_ultimo_mes"], Decimal("2050"))
        self.assertTrue(s["pode_propor_reinvestimento"])
        self.assertIn("propor", cfo.report_markdown(s))

    def test_sem_vendas_nenhum_marco(self):
        s = cfo.summarize(self.ledger("2026-12-01,u,projecao,9000,x\n"))
        self.assertFalse(any(ok for _, ok in s["marcos"]))
        self.assertFalse(s["pode_propor_reinvestimento"])

    def test_formato_brl(self):
        self.assertEqual(cfo.brl(Decimal("1234567.5")), "1.234.567,50")

    def test_relatorio_tem_linhas_principais(self):
        md = cfo.report_markdown(cfo.summarize(self.ledger("2026-12-01,u,recebido,10,x\n")))
        self.assertIn("**10,00**", md)
        self.assertIn("Projeção (não é receita) | 0,00", md)


class ApiBase(unittest.TestCase):
    def test_so_loopback_http(self):
        orig = os.environ.get("PAPERCLIP_API_URL")
        try:
            for ok in ("http://127.0.0.1:3100", "http://localhost:3100/"):
                os.environ["PAPERCLIP_API_URL"] = ok
                self.assertTrue(pc.api_base().startswith("http"))
            for bad in ("file:///etc/passwd", "http://evil.example:3100", "ftp://127.0.0.1"):
                os.environ["PAPERCLIP_API_URL"] = bad
                with self.assertRaises(pc.PaperclipError):
                    pc.api_base()
        finally:
            if orig is None:
                os.environ.pop("PAPERCLIP_API_URL", None)
            else:
                os.environ["PAPERCLIP_API_URL"] = orig


class Block(unittest.TestCase):
    def test_payload_tem_dono_do_desbloqueio(self):
        p = pc.block_payload("arquivo fora da pasta", "ag-1")
        self.assertEqual(p["status"], "blocked")
        self.assertEqual(p["unblockDescriptor"]["owner"], {"agentId": "ag-1"})
        self.assertIn("arquivo fora da pasta", p["comment"])


class PutDocumentLimpa(unittest.TestCase):
    def test_arquivo_temporario_removido_mesmo_com_erro(self):
        criados = []
        orig_cli, orig_mk = pc.cli, pc.tempfile.mkstemp

        def mk(**kw):
            fd, p = orig_mk(**kw)
            criados.append(p)
            return fd, p

        def cli(*args, parse=True):
            if args[1] == "document:get":
                raise pc.PaperclipError("sem documento")
            raise pc.PaperclipError("falha simulada")

        pc.cli, pc.tempfile.mkstemp = cli, mk
        try:
            with self.assertRaises(pc.PaperclipError):
                pc.put_document("i", "k", "t", "corpo")
        finally:
            pc.cli, pc.tempfile.mkstemp = orig_cli, orig_mk
        self.assertTrue(criados)
        self.assertFalse(any(os.path.exists(p) for p in criados))


if __name__ == "__main__":
    unittest.main()
