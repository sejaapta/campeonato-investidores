import unittest
from datetime import datetime, timedelta

from apoio import mercado_de_brinquedo, parado
import aovivo
import campeonato as camp
from dados import Pregao
from mercado import Mercado
from motor import Compra, Venda, simular
from test_motor import Roteiro

ABRE = datetime(2026, 1, 7, 9, 30)


def pregao(minutos, preco=100.0, fecha=390):
    linhas = [(ABRE + timedelta(minutes=5 * i), preco + i, preco + i + 2, preco + i - 1, preco + i + 1, 10) for i in range(minutos // 5)]
    return Pregao(ABRE, ABRE + timedelta(minutes=fecha), ABRE, {"XYZ": linhas})


class BarrasDeHoje(unittest.TestCase):
    def test_junta_5_minutos_em_horas(self):
        b = pregao(75).em_horas()["XYZ"]
        self.assertEqual(b[("2026-01-07", "09:30")], (100.0, 113.0, 99.0, 112.0, 120))
        self.assertEqual(b[("2026-01-07", "10:30")], (112.0, 116.0, 111.0, 115.0, 30))

    def test_pregao_curto_tem_menos_barras(self):
        self.assertEqual((pregao(5).barras_previstas, pregao(5, fecha=210).barras_previstas), (7, 3))

    def test_hora_so_fecha_com_folga(self):
        m = mercado_de_brinquedo({"XYZ": parado(100.0, 2)})
        horas = {"XYZ": {(d, h): (100.0, 100.0, 100.0, 100.0, 1.0) for d in m.dias for h in m.horarios[d]}}
        def andamento(minuto, dados_ate=None):
            agora = ABRE + timedelta(minutes=minuto)
            return aovivo.mercado_agora(horas, {"XYZ": [("2026-01-06", 100.0)]}, pregao(dados_ate or minuto), agora).em_andamento
        self.assertEqual(andamento(30), ("2026-01-07", 0))
        self.assertEqual(andamento(61, 60), ("2026-01-07", 0))
        self.assertIsNone(andamento(63, 60))
        self.assertEqual(andamento(65), ("2026-01-07", 1))

    def test_relogio_de_brasilia(self):
        self.assertEqual(aovivo.em_brasilia(datetime(2026, 12, 28, 9, 30)).strftime("%H:%M"), "11:30")
        self.assertEqual(aovivo.em_brasilia(datetime(2027, 3, 15, 9, 30)).strftime("%H:%M"), "10:30")

    def test_fim_de_semana_espera_segunda(self):
        self.assertEqual(aovivo.proxima_abertura(datetime(2026, 12, 25, 17, 0)), datetime(2026, 12, 28, 9, 30))
        self.assertEqual(aovivo.proxima_abertura(datetime(2026, 12, 28, 8, 0)), datetime(2026, 12, 28, 9, 30))


class BarraEmAndamento(unittest.TestCase):
    def rodar(self, barras_hoje, em_andamento):
        dias = parado(100.0, 2) + [barras_hoje]
        m = mercado_de_brinquedo({"XYZ": dias})
        horas = {"XYZ": {(d, h): m.barras["XYZ"][d][j] for d in m.dias for j, h in enumerate(m.horarios[d])}}
        diarios = {"XYZ": [("2026-01-02", 100.0)]}
        vivo = Mercado(horas, diarios, {"2026-01-07": 3}, em_andamento)
        return simular(vivo, Roteiro({6: [Compra("XYZ", 0.5, 0.05, "t")], 7: [Venda("XYZ", "t")]}, fecha_no_dia=True), encerrar=False)

    def test_nao_decide_no_meio_da_hora(self):
        meio = self.rodar([(100.0,) * 4], ("2026-01-07", 0))
        self.assertEqual((meio.pendentes, meio.abertas), ([], []))
        fechou = self.rodar([(100.0,) * 4], None)
        self.assertEqual([p["ativo"] for p in fechou.pendentes], ["XYZ"])

    def test_nao_encerra_o_day_trade_antes_da_hora(self):
        r = self.rodar([(100.0,) * 4, (100.0,) * 4], ("2026-01-07", 1))
        self.assertEqual((len(r.abertas), r.operacoes), (1, []))

    def test_stop_funciona_no_meio_da_hora(self):
        r = self.rodar([(100.0,) * 4, (100.0, 100.0, 90.0, 92.0)], ("2026-01-07", 1))
        self.assertEqual([o["quando_venda"] for o in r.operacoes], ["stop"])


if __name__ == "__main__":
    unittest.main()
