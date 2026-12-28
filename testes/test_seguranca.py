"""Garante que o simulador continua sem nenhum caminho para dinheiro real."""
import ast
import unittest
from datetime import datetime, timezone
from pathlib import Path

import apoio  # noqa: F401
import dados

PASTA = Path(__file__).parent.parent
REDE = {"urllib", "http", "socket", "requests", "aiohttp", "httpx", "websocket", "websockets", "ftplib"}


def importados(arquivo):
    for no in ast.walk(ast.parse(arquivo.read_text(encoding="utf-8"))):
        if isinstance(no, ast.Import):
            yield from (n.name.split(".")[0] for n in no.names)
        elif isinstance(no, ast.ImportFrom) and no.module:
            yield no.module.split(".")[0]


class SemDinheiroReal(unittest.TestCase):
    def test_so_dados_py_usa_internet(self):
        com_rede = [a.name for a in PASTA.glob("*.py") if REDE & set(importados(a))]
        self.assertEqual(com_rede, ["dados.py"])

    def test_publicar_so_envia_a_pagina(self):
        texto = (PASTA / "publicar.py").read_text(encoding="utf-8")
        self.assertIn('PAGINA / "index.html"', texto)
        self.assertNotIn('"add", "-A", pasta=PASTA', texto)
        ignorados = (PASTA / ".gitignore").read_text(encoding="utf-8").split()
        self.assertTrue({"dados/", "resultados/", ".pagina/"} <= set(ignorados))

    def test_endereco_e_so_de_consulta_de_precos(self):
        self.assertTrue(dados.ENDERECO.startswith("https://query1.finance.yahoo.com/v8/finance/chart/"))
        texto = (PASTA / "dados.py").read_text(encoding="utf-8")
        self.assertEqual(texto.count("https://"), 1)
        self.assertNotIn("data=", texto)        # sem corpo no pedido: só leitura


class Relogio(unittest.TestCase):
    def test_horario_de_verao_dos_eua(self):
        def ny(*a):
            return dados.hora_de_nova_york(datetime(*a, tzinfo=timezone.utc).timestamp()).strftime("%d %H:%M")
        self.assertEqual(ny(2026, 1, 5, 14, 30), "05 09:30")
        self.assertEqual(ny(2026, 7, 6, 13, 30), "06 09:30")
        self.assertEqual(ny(2026, 3, 8, 6, 59), "08 01:59")     # último minuto antes do horário de verão
        self.assertEqual(ny(2026, 3, 8, 7, 0), "08 03:00")
        self.assertEqual(ny(2026, 11, 1, 5, 59), "01 01:59")
        self.assertEqual(ny(2026, 11, 1, 6, 0), "01 01:00")


if __name__ == "__main__":
    unittest.main()
