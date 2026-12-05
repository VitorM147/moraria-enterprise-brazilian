"""Conciliador de CSV: formatos brasileiros, erros por linha e resultado."""
import sys
import unittest
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from products.conciliador import reconcile as rc  # noqa: E402


class Valores(unittest.TestCase):
    def test_formatos(self):
        casos = {"1.234,56": "1234.56", "R$ 19,90": "19.90", "1234.56": "1234.56", "1,234.56": "1234.56",
                 "1.234": "1234", "12.345.678": "12345678", "0,5": "0.5", "-7,00": "-7.00",
                 "(10,00)": "-10.00", "R$ 300,00": "300.00", "15": "15"}
        for raw, esperado in casos.items():
            with self.subTest(raw=raw):
                self.assertEqual(rc.parse_valor(raw, 2), Decimal(esperado))

    def test_invalidos(self):
        for raw in ("", "abc", "1,2,3", "19,999", "1,234", "1e5", "--5", "1.2.3,4,5"):
            with self.subTest(raw=raw), self.assertRaises(rc.EntradaInvalida):
                rc.parse_valor(raw, 7)


class Carregar(unittest.TestCase):
    def test_ponto_e_virgula_bom_e_colunas(self):
        t = "﻿pedido;total;obs\nA;10,00;x\n\nB;R$ 1.000,50;y\n"
        self.assertEqual(rc.load(t, "pedido", "total"), {"A": Decimal("10.00"), "B": Decimal("1000.50")})

    def test_virgula(self):
        self.assertEqual(rc.load("id,valor\nA,19.90\n"), {"A": Decimal("19.90")})

    def test_erros_apontam_linha(self):
        for texto, trecho in (("id,valor\nA,1\nA,2\n", "linha 3"), ("id,valor\n,1\n", "linha 2"),
                              ("id,valor\nA,dez\n", "linha 2"), ("x,y\n1,2\n", "coluna 'id'"), ("", "vazio")):
            with self.subTest(texto=texto):
                with self.assertRaises(rc.EntradaInvalida) as ctx:
                    rc.load(texto, nome="vendas")
                self.assertIn(trecho, str(ctx.exception))


class Comparar(unittest.TestCase):
    def test_estados_e_diferenca(self):
        r = rc.compare({"A": Decimal("10"), "B": Decimal("20"), "C": Decimal("5")},
                       {"A": Decimal("10"), "B": Decimal("18.5"), "D": Decimal("1")})
        self.assertEqual(r.contagem(), {"confere": 1, "divergente": 1, "somente_vendas": 1, "somente_extrato": 1})
        self.assertEqual(r.diferenca_total(), Decimal("-1.5"))
        md = rc.to_markdown(r)
        self.assertIn("| B | 20,00 | 18,50 | -1,50 | divergente |", md)
        self.assertIn("A;10;10;0;confere", rc.to_csv(r))

    def test_tudo_confere(self):
        self.assertIn("Tudo confere.", rc.to_markdown(rc.compare({"A": Decimal(1)}, {"A": Decimal(1)})))

    def test_exemplos_do_produto(self):
        ex = ROOT / "company/data"
        r = rc.compare(rc.load((ex / "exemplo-vendas.csv").read_text("utf-8"), "pedido", "total"),
                       rc.load((ex / "exemplo-extrato.csv").read_text("utf-8"), "pedido", "total"))
        self.assertEqual(r.contagem(), {"confere": 2, "divergente": 1, "somente_vendas": 1, "somente_extrato": 1})

    def test_cli(self):
        ex = ROOT / "company/data"
        self.assertEqual(rc.main([str(ex / "exemplo-vendas.csv"), str(ex / "exemplo-extrato.csv"), "--id-col", "pedido",
                                  "--valor-col", "total", "--formato", "json"]), 0)
        sem_colunas = [str(ex / "exemplo-vendas.csv"), str(ex / "exemplo-extrato.csv")]
        self.assertEqual(rc.main(sem_colunas), 2)  # colunas padrão id/valor não existem nesses arquivos


if __name__ == "__main__":
    unittest.main()
