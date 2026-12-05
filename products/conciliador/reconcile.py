"""Conciliador de CSV: compara vendas com extrato bancário por referência única.

Produto da Autonomous Venture Studio (ideia trazida do Moraria-Works, que conciliava dois
arquivos fixos no código). Aqui os arquivos são os do cliente:
- separador detectado (vírgula, ponto e vírgula ou tab), com ou sem BOM
- valores no formato brasileiro (1.234,56, R$ 19,90, 1.234) ou americano (1234.56, 1,234.56)
- vírgula sozinha é sempre decimal: "19,999" é recusado (3 casas), nunca vira 19.999 reais
- colunas escolhidas por nome (--id-col, --valor-col)
- erros apontam a linha exata; referência duplicada é erro, não sobrescreve

Uso: python3 reconcile.py vendas.csv extrato.csv [--id-col id] [--valor-col valor] [--formato json|md|csv]
"""
from __future__ import annotations

import argparse
import csv
import io
import json
import re
import sys
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from pathlib import Path

MAX_LINHAS = 200_000
_NUM = re.compile(r"^-?\d+(\.\d{1,2})?$")      # no máximo centavos: nada é arredondado em silêncio
_MILHAR_PONTO = re.compile(r"^-?\d{1,3}(\.\d{3})+$")    # 1.234 ou 12.345.678 (milhar brasileiro)


class EntradaInvalida(ValueError):
    pass


def parse_valor(raw: str, linha: int) -> Decimal:
    s = (raw or "").strip().replace("R$", "").replace(" ", "").replace(" ", "")
    negativo = s.startswith("(") and s.endswith(")")
    s = s.strip("()")
    if "," in s and "." in s:
        s = s.replace(".", "").replace(",", ".") if s.rfind(",") > s.rfind(".") else s.replace(",", "")
    elif _MILHAR_PONTO.match(s):
        s = s.replace(".", "")
    elif "," in s:
        s = s.replace(",", ".")
    if not _NUM.match(s):
        raise EntradaInvalida(f"linha {linha}: valor inválido {raw!r} (use até 2 casas decimais)")
    try:
        v = Decimal(s)
    except InvalidOperation:
        raise EntradaInvalida(f"linha {linha}: valor inválido {raw!r}") from None
    if abs(v) >= Decimal("1e15"):
        raise EntradaInvalida(f"linha {linha}: valor grande demais {raw!r}")
    return -v if negativo else v


def load(texto: str, id_col: str = "id", valor_col: str = "valor", nome: str = "arquivo") -> dict[str, Decimal]:
    texto = texto.lstrip("﻿")
    if not texto.strip():
        raise EntradaInvalida(f"{nome}: arquivo vazio")
    try:
        dialect = csv.Sniffer().sniff(texto.splitlines()[0], delimiters=",;\t")
    except csv.Error:
        dialect = csv.excel
    reader = csv.DictReader(io.StringIO(texto), dialect=dialect)
    campos = [c.strip() for c in (reader.fieldnames or [])]
    reader.fieldnames = campos
    for col in (id_col, valor_col):
        if col not in campos:
            raise EntradaInvalida(f"{nome}: coluna '{col}' não encontrada (colunas: {', '.join(campos)})")
    out: dict[str, Decimal] = {}
    for n, row in enumerate(reader, start=2):
        if n - 1 > MAX_LINHAS:
            raise EntradaInvalida(f"{nome}: mais de {MAX_LINHAS} linhas")
        if not any((v or "").strip() for v in row.values() if isinstance(v, str)):
            continue  # linha em branco
        ref = (row.get(id_col) or "").strip()
        if not ref:
            raise EntradaInvalida(f"{nome} linha {n}: referência vazia")
        if ref in out:
            raise EntradaInvalida(f"{nome} linha {n}: referência '{ref}' repetida")
        out[ref] = parse_valor(row.get(valor_col), n)
    return out


@dataclass
class Resultado:
    linhas: list[dict]

    def contagem(self) -> dict[str, int]:
        c = {"confere": 0, "divergente": 0, "somente_vendas": 0, "somente_extrato": 0}
        for r in self.linhas:
            c[r["resultado"]] += 1
        return c

    def diferenca_total(self) -> Decimal:
        return sum((Decimal(r["diferenca"]) for r in self.linhas if r["diferenca"] is not None), Decimal(0))


def compare(vendas: dict[str, Decimal], extrato: dict[str, Decimal]) -> Resultado:
    linhas = []
    for ref in sorted(vendas.keys() | extrato.keys()):
        a, b = vendas.get(ref), extrato.get(ref)
        estado = ("somente_extrato" if a is None else "somente_vendas" if b is None
                  else "confere" if a == b else "divergente")
        linhas.append({"id": ref, "vendas": None if a is None else str(a), "extrato": None if b is None else str(b),
                       "diferenca": None if a is None or b is None else str(b - a), "resultado": estado})
    return Resultado(linhas)


def brl(v: Decimal | str | None) -> str:
    if v is None:
        return "—"
    return f"{Decimal(v):,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def to_markdown(r: Resultado, titulo: str = "Conciliação") -> str:
    c = r.contagem()
    md = [f"# {titulo}", "",
          f"- Conferem: {c['confere']} | Divergentes: {c['divergente']} | Só nas vendas: {c['somente_vendas']} "
          f"| Só no extrato: {c['somente_extrato']}",
          f"- Diferença líquida nas divergentes (extrato − vendas): R$ {brl(r.diferenca_total())}", ""]
    problemas = [x for x in r.linhas if x["resultado"] != "confere"]
    if problemas:
        md += ["| Referência | Vendas (R$) | Extrato (R$) | Diferença | Situação |", "|---|---:|---:|---:|---|"]
        md += [f"| {x['id'].replace('|', '/')} | {brl(x['vendas'])} | {brl(x['extrato'])} | {brl(x['diferenca'])} | "
               f"{x['resultado'].replace('_', ' ')} |" for x in problemas]
    else:
        md.append("Tudo confere.")
    return "\n".join(md) + "\n"


def to_csv(r: Resultado) -> str:
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=["id", "vendas", "extrato", "diferenca", "resultado"], delimiter=";")
    w.writeheader()
    w.writerows(r.linhas)
    return buf.getvalue()


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("vendas")
    ap.add_argument("extrato")
    ap.add_argument("--id-col", default="id")
    ap.add_argument("--valor-col", default="valor")
    ap.add_argument("--formato", choices=["json", "md", "csv"], default="md")
    a = ap.parse_args(argv)
    try:
        v = load(Path(a.vendas).read_text(encoding="utf-8-sig"), a.id_col, a.valor_col, "vendas")
        e = load(Path(a.extrato).read_text(encoding="utf-8-sig"), a.id_col, a.valor_col, "extrato")
    except (EntradaInvalida, OSError, UnicodeDecodeError) as err:
        print(f"ERRO: {err}", file=sys.stderr)
        return 2
    r = compare(v, e)
    print({"json": lambda: json.dumps(r.linhas, ensure_ascii=False, indent=2),
           "md": lambda: to_markdown(r), "csv": lambda: to_csv(r)}[a.formato]())
    return 0


if __name__ == "__main__":
    sys.exit(main())
