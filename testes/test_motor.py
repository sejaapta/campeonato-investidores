import unittest

from apoio import mercado_de_brinquedo, parado
from mercado import Visao
from conta import Conta
from motor import Compra, Venda, simular
from perfis import Perfil


class Roteiro(Perfil):
    """Perfil de teste: segue ordens combinadas, por número da barra."""
    nome = "roteiro"

    def __init__(self, ordens, fecha_no_dia=False, exposicao_maxima=1.0, exige_stop=True):
        self.ordens, self.fecha_no_dia = ordens, fecha_no_dia
        self.exposicao_maxima, self.exige_stop = exposicao_maxima, exige_stop

    def decidir(self, v):
        return self.ordens.get(v.instante, [])


class Motor(unittest.TestCase):
    def test_compra_na_abertura_da_barra_seguinte(self):
        dias = parado(100.0)
        dias[0][1] = (102.0, 103.0, 101.5, 101.8)
        r = simular(mercado_de_brinquedo({"XYZ": dias}), Roteiro({0: [Compra("XYZ", 0.5, 0.05, "t")]}))
        self.assertEqual(r.operacoes[0]["barra_compra"], 1)
        self.assertAlmostEqual(r.operacoes[0]["preco_compra"], 102.0 * 1.0005, places=3)

    def test_risco_limita_o_tamanho(self):
        # Pede 100%, mas com stop de 5% o risco de 1% só permite 20% de US$ 25 = US$ 5.
        r = simular(mercado_de_brinquedo({"XYZ": parado(100.0)}), Roteiro({0: [Compra("XYZ", 1.0, 0.05, "t")]}))
        self.assertEqual(r.operacoes[0]["custo"], 500)

    def test_exposicao_maxima(self):
        r = simular(mercado_de_brinquedo({"XYZ": parado(100.0)}),
                    Roteiro({0: [Compra("XYZ", 1.0, 0.01, "t")]}, exposicao_maxima=0.4))
        self.assertEqual(r.operacoes[0]["custo"], 1000)

    def test_compra_sem_stop_e_recusada(self):
        r = simular(mercado_de_brinquedo({"XYZ": parado(100.0)}), Roteiro({0: [Compra("XYZ", 1.0, None, "t")]}))
        self.assertEqual((r.operacoes, r.recusadas), ([], 1))

    def test_stop_vende_no_preco_do_stop(self):
        dias = parado(100.0)
        dias[0][2] = (100.0, 100.0, 90.0, 99.0)
        r = simular(mercado_de_brinquedo({"XYZ": dias}), Roteiro({0: [Compra("XYZ", 1.0, 0.05, "t")]}))
        op = r.operacoes[0]
        self.assertEqual(op["quando_venda"], "stop")
        self.assertAlmostEqual(op["preco_venda"], 100.05 * 0.95 * 0.9995, places=3)

    def test_stop_com_abertura_abaixo_sai_pior(self):
        dias = parado(100.0)
        dias[1] = [(80.0, 81.0, 79.0, 80.0)] * 3
        r = simular(mercado_de_brinquedo({"XYZ": dias}), Roteiro({0: [Compra("XYZ", 1.0, 0.05, "t")]}))
        self.assertAlmostEqual(r.operacoes[0]["preco_venda"], 80.0 * 0.9995, places=3)

    def test_day_trade_nao_dorme_comprado(self):
        r = simular(mercado_de_brinquedo({"XYZ": parado(100.0)}),
                    Roteiro({0: [Compra("XYZ", 1.0, 0.05, "t")]}, fecha_no_dia=True))
        op = r.operacoes[0]
        self.assertEqual((op["dia_compra"], op["barra_venda"], op["motivo_venda"]), (op["dia_venda"], 2, "fim do dia"))

    def test_perda_do_dia_bloqueia_novas_compras(self):
        dias = parado(100.0)
        dias[0][1] = (100.0, 100.0, 90.0, 90.0)
        dias[0][2] = (90.0, 90.0, 90.0, 90.0)
        r = simular(mercado_de_brinquedo({"XYZ": dias, "ABC": parado(10.0)}), Roteiro(
            {0: [Compra("XYZ", 0.6, None, "t")], 1: [Compra("ABC", 0.2, None, "t")]}, exige_stop=False))
        self.assertEqual([o["ativo"] for o in r.operacoes], ["XYZ"])

    def test_queda_de_20_congela_e_vende_tudo(self):
        dias = parado(100.0)
        dias[1] = [(70.0,) * 4] * 3
        dias[2] = [(70.0,) * 4] * 3
        r = simular(mercado_de_brinquedo({"XYZ": dias, "ABC": parado(10.0)}), Roteiro(
            {0: [Compra("XYZ", 1.0, None, "t")], 6: [Compra("ABC", 1.0, None, "t")]}, exige_stop=False))
        self.assertEqual(r.congelado_em, "2026-01-06")
        self.assertEqual([(o["ativo"], o["motivo_venda"]) for o in r.operacoes], [("XYZ", "perfil congelado")])

    def test_soma_dos_lucros_bate_com_o_saldo(self):
        dias = parado(100.0)
        dias[1] = [(100.0, 110.0, 99.0, 108.0), (108.0, 112.0, 107.0, 111.0), (111.0, 111.0, 104.0, 105.0)]
        r = simular(mercado_de_brinquedo({"XYZ": dias, "ABC": parado(10.0)}), Roteiro(
            {0: [Compra("XYZ", 0.5, 0.02, "t")], 4: [Venda("XYZ", "t"), Compra("ABC", 0.3, 0.02, "t")]}))
        self.assertEqual(len(r.operacoes), 2)
        self.assertEqual(2500 + sum(o["lucro"] for o in r.operacoes), r.curva[-1])


class SemVerOFuturo(unittest.TestCase):
    def test_visao_so_mostra_ate_a_barra_atual(self):
        dias = [[(10.0 * i + j,) * 4 for j in (1, 2, 3)] for i in (1, 2, 3)]
        m = mercado_de_brinquedo({"XYZ": dias})
        v = Visao(m, 1, 1, 4, Conta())
        self.assertEqual([b[3] for b in v.hoje("XYZ")], [21.0, 22.0])
        self.assertEqual(v.fechamentos("XYZ", 50), [11.0, 13.0, 22.0])


if __name__ == "__main__":
    unittest.main()
