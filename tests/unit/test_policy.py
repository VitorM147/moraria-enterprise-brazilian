"""A política real do repositório é válida, e o validador recusa políticas perigosas."""
import copy
import sys
import tomllib
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from avs import policy  # noqa: E402

REAL = tomllib.loads((ROOT / "governance" / "policy.toml").read_text(encoding="utf-8"))


class PoliticaReal(unittest.TestCase):
    def test_valida(self):
        policy.validate(REAL)

    def test_classes(self):
        self.assertEqual(policy.approval_class("pesquisa_publica", REAL), "green")
        self.assertEqual(policy.approval_class("publicacao_de_conteudo", REAL), "yellow")
        self.assertEqual(policy.approval_class("despesas", REAL), "red")

    def test_desconhecida_e_proibida(self):
        with self.assertRaises(policy.PolicyError):
            policy.approval_class("acao_inventada", REAL)
        with self.assertRaises(policy.PolicyError):
            policy.approval_class("spam", REAL)

    def test_quem_precisa_aprovar(self):
        self.assertFalse(policy.needs_approval("documentacao", data=REAL))
        self.assertTrue(policy.needs_approval("contratacao_de_novos_agentes", data=REAL))
        self.assertTrue(policy.needs_approval("publicacao_de_conteudo", "blog", data=REAL))
        liberada = copy.deepcopy(REAL)
        liberada["approvals"]["yellow_authorized"] = {"publicacao_de_conteudo": ["blog"]}
        policy.validate(liberada)
        self.assertFalse(policy.needs_approval("publicacao_de_conteudo", "blog", data=liberada))
        self.assertTrue(policy.needs_approval("publicacao_de_conteudo", "instagram", data=liberada))

    def test_criterios_batem_com_o_csv_de_exemplo(self):
        header = (ROOT / "company/data/exemplo-oportunidades.csv").read_text(encoding="utf-8").splitlines()[0]
        self.assertEqual(header.split(",")[1:], [c.name for c in policy.criteria(REAL)])


class ValidadorRecusa(unittest.TestCase):
    def broken(self, fn):
        d = copy.deepcopy(REAL)
        fn(d)
        with self.assertRaises(policy.PolicyError):
            policy.validate(d)

    def test_acao_em_duas_classes(self):
        self.broken(lambda d: d["approvals"]["green"].append("despesas"))

    def test_proibida_liberavel(self):
        self.broken(lambda d: d["approvals"]["green"].append("spam"))

    def test_orcamento_diferente_de_zero(self):
        self.broken(lambda d: d["finance"].update(additional_budget_brl=50))

    def test_reinvestimento_automatico(self):
        self.broken(lambda d: d["finance"].update(reinvestment_auto_execute=True))

    def test_projecao_como_receita(self):
        self.broken(lambda d: d["finance"]["revenue_types"].append("projecao"))

    def test_peso_negativo(self):
        self.broken(lambda d: d["opportunity"]["weights"]["risco"].update(weight=-1))

    def test_canal_amarelo_em_acao_vermelha(self):
        self.broken(lambda d: d["approvals"].update(yellow_authorized={"despesas": ["pix"]}))


if __name__ == "__main__":
    unittest.main()
