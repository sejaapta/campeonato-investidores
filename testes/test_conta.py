import unittest
from decimal import Decimal

import apoio  # noqa: F401
import configuracao as cfg
from conta import Conta, OrdemRecusada, taxas_da_venda


class ContaCentavoACentavo(unittest.TestCase):
    def test_exemplo_feito_a_mao(self):
        # US$ 10,00 de uma ação a US$ 100: com 0,05% de derrapagem, paga US$ 100,05.
        # 10 / 100,05 = 0,099950 ação (cortado em 6 casas). Custo: 0,099950 x 100,05 = US$ 9,9999 -> US$ 10,00.
        c = Conta()
        p = c.comprar("XYZ", 1000, 100.0, "2026-01-05")
        self.assertEqual(p.quantidade, Decimal("0.099950"))
        self.assertEqual(p.custo, 1000)
        self.assertEqual(c.disponivel, 1500)
        # Vende a US$ 110: recebe 109,945 por ação. 0,099950 x 109,945 = US$ 10,989 -> US$ 10,98.
        # Taxas: SEC 1 centavo + FINRA 1 centavo. Líquido: US$ 10,96.
        recebido, liquido, taxas = c.vender("XYZ", 110.0, "2026-01-05")
        self.assertAlmostEqual(recebido, 109.945)
        self.assertEqual((liquido, taxas), (1096, 2))
        self.assertEqual(c.patrimonio({}), 2596)

    def test_comprar_e_vender_no_mesmo_preco_da_prejuizo(self):
        c = Conta()
        c.comprar("XYZ", 2500, 50.0, "2026-01-05")
        c.vender("XYZ", 50.0, "2026-01-05")
        # 25 dólares: cerca de 2,5 centavos de derrapagem e 2 de taxas.
        self.assertEqual(c.patrimonio({}), 2495)

    def test_taxas_arredondam_para_cima(self):
        self.assertEqual(taxas_da_venda(2500, Decimal("0.5")), 2)
        # US$ 10.000 e 1.000 ações: SEC 20,6 -> 21 centavos; FINRA 19,5 -> 20 centavos.
        self.assertEqual(taxas_da_venda(1_000_000, Decimal(1000)), 41)

    def test_teto_da_taxa_finra(self):
        self.assertEqual(taxas_da_venda(0, Decimal(10_000_000)), cfg.TETO_TAF)


class RegrasDaContaAVista(unittest.TestCase):
    def test_dinheiro_da_venda_so_libera_no_dia_seguinte(self):
        c = Conta()
        c.comprar("XYZ", 2500, 100.0, "2026-01-05")
        c.vender("XYZ", 100.0, "2026-01-05")
        self.assertLess(c.disponivel, 100)
        c.novo_dia("2026-01-05")
        with self.assertRaises(OrdemRecusada):
            c.comprar("ABC", 1000, 10.0, "2026-01-05")
        c.novo_dia("2026-01-06")
        c.comprar("ABC", 1000, 10.0, "2026-01-06")

    def test_nao_gasta_mais_do_que_tem(self):
        with self.assertRaises(OrdemRecusada):
            Conta().comprar("XYZ", 2501, 10.0, "2026-01-05")

    def test_nao_vende_o_que_nao_tem(self):
        with self.assertRaises(OrdemRecusada):
            Conta().vender("XYZ", 10.0, "2026-01-05")

    def test_ordem_minima_e_posicao_repetida(self):
        c = Conta()
        with self.assertRaises(OrdemRecusada):
            c.comprar("XYZ", 99, 10.0, "2026-01-05")
        c.comprar("XYZ", 500, 10.0, "2026-01-05")
        with self.assertRaises(OrdemRecusada):
            c.comprar("XYZ", 500, 10.0, "2026-01-05")


if __name__ == "__main__":
    unittest.main()
