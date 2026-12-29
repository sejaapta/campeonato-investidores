import unittest
from datetime import datetime, timedelta
from unittest import mock

from apoio import mercado_de_brinquedo, parado
import aovivo
import campeonato as camp
from dados import Pregao, completar
from mercado import Mercado
from motor import Compra, Venda, simular
from test_motor import Roteiro

ABRE = datetime(2026, 1, 7, 9, 30)


def pregao(minutos, preco=100.0, fecha=390):
    linhas = [(ABRE + timedelta(minutes=5 * i), preco + i, preco + i + 2, preco + i - 1, preco + i + 1, 10) for i in range(minutos // 5)]
    return Pregao(ABRE, ABRE + timedelta(minutes=fecha), ABRE, {"XYZ": linhas})


class BarrasDeHoje(unittest.TestCase):
    def test_barras_de_5_minutos(self):
        b = pregao(15).barras()["XYZ"]
        self.assertEqual(list(b), [("2026-01-07", h) for h in ("09:30", "09:35", "09:40")])
        self.assertEqual(b[("2026-01-07", "09:35")], (101.0, 103.0, 100.0, 102.0, 10))

    def test_sem_negocio_repete_o_ultimo_preco(self):
        def linha(minuto, preco):
            return (ABRE + timedelta(minutes=minuto), preco, preco, preco, preco, 5)
        b = completar({"A": [linha(0, 10.0), linha(5, 11.0), linha(10, 12.0)], "B": [linha(0, 50.0), linha(10, 52.0)]})
        self.assertEqual(b["B"][("2026-01-07", "09:35")], (50.0, 50.0, 50.0, 50.0, 0))
        self.assertEqual(list(b["A"]), list(b["B"]))

    def test_pregao_curto_tem_menos_barras(self):
        self.assertEqual((pregao(5).barras_previstas, pregao(5, fecha=210).barras_previstas), (78, 42))

    def test_barra_so_fecha_com_folga(self):
        horas = {"XYZ": {("2026-01-06", "09:30"): (100.0, 100.0, 100.0, 100.0, 1.0)}}
        def mercado(minuto):
            return aovivo.mercado_agora(horas, {"XYZ": [("2026-01-06", 100.0)]}, pregao(minuto), ABRE + timedelta(minutes=minuto))
        self.assertEqual(mercado(5).em_andamento, ("2026-01-07", 0))        # a barra das 9h30 acabou de terminar
        m = mercado(10)
        self.assertEqual((m.em_andamento, m.ultima_barra_do_dia("2026-01-07")), (("2026-01-07", 1), 77))

    def test_depois_do_fechamento_o_dia_esta_completo(self):
        horas = {"XYZ": {("2026-01-06", "09:30"): (100.0, 100.0, 100.0, 100.0, 1.0)}}
        m = aovivo.mercado_agora(horas, {"XYZ": [("2026-01-06", 100.0)]}, pregao(390), ABRE + timedelta(minutes=392))
        self.assertEqual((m.em_andamento, m.ultima_barra_do_dia("2026-01-07")), (None, 77))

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


class Plantao(unittest.TestCase):
    """Na nuvem: quanto esperar até a próxima visita. Zero encerra o dia."""

    def visitar(self, agora, dia_da_fonte="2026-01-07", sempre=False):
        abre = datetime.fromisoformat(dia_da_fonte + " 09:30")
        fonte = Pregao(abre, abre + timedelta(minutes=390), abre, {})
        self.oficial = mock.Mock()
        with mock.patch.object(aovivo, "agora_em_nova_york", return_value=datetime.fromisoformat(agora)), \
             mock.patch.object(aovivo.dados, "baixar_tudo"), mock.patch.object(aovivo.dados, "carregar", return_value=({}, {})), \
             mock.patch.object(aovivo.dados, "baixar_pregao", return_value=fonte), \
             mock.patch.object(aovivo, "fotografar", return_value=([], [])), mock.patch("builtins.print"):
            return aovivo.uma_vez("x", self.oficial, sempre)

    def test_espera_a_abertura_so_se_estiver_perto(self):
        self.assertEqual(self.visitar("2026-01-07 09:00"), (False, 31 * 60 + 31))
        self.assertEqual(self.visitar("2026-01-07 07:00"), (False, 0))
        self.assertEqual(self.visitar("2026-01-10 11:00"), (False, 0))       # sábado

    def test_volta_a_cada_10_minutos_ate_o_placar_oficial(self):
        self.assertEqual(self.visitar("2026-01-07 09:32"), (True, 600))
        self.assertEqual(self.visitar("2026-01-07 16:14"), (True, 600))
        self.oficial.assert_not_called()
        self.assertEqual(self.visitar("2026-01-07 16:15"), (True, 0))
        self.oficial.assert_called_once()

    def test_fonte_atrasada_e_feriado(self):
        self.assertEqual(self.visitar("2026-01-07 09:35", "2026-01-06"), (False, 60))
        self.assertEqual(self.visitar("2026-01-07 09:50", "2026-01-06"), (True, 0))

    def test_pedido_manual_sempre_atualiza(self):
        self.assertEqual(self.visitar("2026-01-10 11:00", sempre=True), (True, 0))
        self.oficial.assert_called_once()
        self.assertEqual(self.visitar("2026-01-07 09:00", "2026-01-06", sempre=True), (True, 31 * 60 + 31))


if __name__ == "__main__":
    unittest.main()
