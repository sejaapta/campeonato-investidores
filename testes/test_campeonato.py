import json
import tempfile
import unittest
from datetime import date, datetime
from pathlib import Path

from apoio import mercado_de_brinquedo, parado
import campeonato as camp
import dados
from humor import Humor
from motor import Compra, simular
from test_motor import Roteiro


class HumorSoReduzRisco(unittest.TestCase):
    def test_estados(self):
        h = Humor()
        self.assertEqual(h.estado(2500, 2500, 0), "normal")
        self.assertEqual(h.estado(2375, 2500, 0), "alerta")         # 5% abaixo do pico
        for _ in range(2):
            h.registrar_venda(-1, 0)
        self.assertEqual(h.fator(2500, 2500, 0), 0.5)
        h.registrar_venda(-1, 0)
        self.assertEqual([h.estado(2500, 2500, d) for d in (0, 1, 2)], ["descanso", "descanso", "alerta"])
        h.registrar_venda(5, 2)
        self.assertEqual(h.estado(2500, 2500, 2), "normal")

    def test_nunca_passa_de_um(self):
        h = Humor()
        for i in range(50):
            h.registrar_venda(100, i)
            self.assertLessEqual(h.fator(9999, 9999, i), 1.0)

    def test_alerta_corta_a_compra_pela_metade(self):
        dias = parado(100.0)
        dias[0][1] = (100.0, 100.0, 94.0, 94.0)
        dias[0][2] = (94.0,) * 4
        dias[1] = dias[2] = [(94.0,) * 4] * 3
        ordens = {0: [Compra("XYZ", 0.9, None, "t")], 2: [Compra("ABC", 0.095, None, "t")]}
        def compra_abc(**k):
            r = simular(mercado_de_brinquedo({"XYZ": dias, "ABC": parado(10.0)}), Roteiro(ordens, exige_stop=False), **k)
            return [o["custo"] for o in r.operacoes if o["ativo"] == "ABC"]
        (inteiro,), (metade,) = compra_abc(), compra_abc(com_humor=True)
        self.assertGreater(inteiro, 200)
        self.assertAlmostEqual(metade, inteiro / 2, delta=1)


class Temporada(unittest.TestCase):
    def test_comeca_do_zero_no_dia_marcado(self):
        m = mercado_de_brinquedo({"XYZ": parado(100.0)})
        r = simular(m, Roteiro({0: [Compra("XYZ", 0.5, 0.02, "t")]}), inicio="2026-01-06", encerrar=False)
        self.assertEqual(r.dias, ["2026-01-06", "2026-01-07"])
        self.assertEqual((len(r.operacoes), r.abertas[0]["desde"]), (0, "2026-01-06"))

    def test_semanas_e_turnos(self):
        dias = ["2026-12-29", "2026-12-31", "2027-01-04", "2027-01-25"]
        s = camp.dividir_em_semanas(dias, "2026-12-29")
        self.assertEqual([(x["numero"], x["ultimo"]) for x in s], [(1, 1), (2, 2), (5, 3)])
        saldos, retornos = camp._semanal([2500, 2600, 2470, 2717], s)
        self.assertEqual(saldos, [2600, 2470, 2717])
        self.assertAlmostEqual(retornos[1], -0.05)
        um, dois = camp._turnos([2500, 2600, 2470, 2717], s)
        self.assertAlmostEqual(um, 2470 / 2500 - 1)
        self.assertAlmostEqual(dois, 0.10)

    def test_registro_e_feito_antes_e_nao_muda(self):
        with tempfile.TemporaryDirectory() as pasta:
            arquivo = Path(pasta) / "c.json"
            t = camp.abrir_registro(date(2026, 12, 27), "2026-12-24", arquivo)["temporadas"]
            self.assertEqual((t[0]["inicio"], t[0]["fim"]), ("2026-12-28", "2027-02-19"))
            antes = arquivo.read_bytes()
            camp.abrir_registro(date(2027, 2, 1), "2027-01-29", arquivo)
            self.assertEqual(arquivo.read_bytes(), antes)
            t = camp.abrir_registro(date(2027, 2, 20), "2027-02-19", arquivo)["temporadas"]
            self.assertEqual([x["inicio"] for x in t], ["2026-12-28", "2027-02-22"])
            json.loads(arquivo.read_text(encoding="utf-8"))

    def test_temporada_nunca_comeca_hoje(self):
        with tempfile.TemporaryDirectory() as pasta:
            t = camp.abrir_registro(date(2026, 12, 28), "2026-12-24", Path(pasta) / "c.json")["temporadas"]
            self.assertEqual((t[0]["inicio"], t[0]["fim"]), ("2026-12-29", "2027-02-19"))

    def test_avisa_se_o_passado_mudar(self):
        temporada = {"semanas_fechadas": {}}
        def tabela(saldo):
            return {"semanas": [{"indice": 0, "de": "2026-12-28", "ate": "2027-01-01"}],
                    "investidores": [{"nome": "X", "saldos_semanais": [saldo]}]}
        aberta = camp.conferir_semanas_fechadas(temporada, tabela(2500), date(2026, 12, 30))
        self.assertEqual((aberta, temporada["semanas_fechadas"]), ([], {}))
        self.assertEqual(camp.conferir_semanas_fechadas(temporada, tabela(2500), date(2027, 1, 2)), [])
        self.assertEqual(len(camp.conferir_semanas_fechadas(temporada, tabela(2510), date(2027, 1, 9))), 1)

    def test_ligas_nao_se_misturam(self):
        nomes = [c.nome for liga in camp.LIGAS for c in liga.investidores]
        self.assertEqual(len(nomes), len(set(nomes)))
        self.assertEqual(len({liga.registro for liga in camp.LIGAS}), len(camp.LIGAS))
        # Mexer em um novato não pode invalidar a temporada dos veteranos.
        self.assertNotIn("perfis_novatos.py", camp.VETERANOS.arquivos)
        self.assertIn("perfis_novatos.py", camp.LIGA_NOVATOS.arquivos)

    def test_mudar_as_regras_invalida_a_temporada(self):
        t = {"regras": camp.impressao_digital(), "criterios": list(camp.CRITERIOS)}
        self.assertFalse(camp._regras_mudaram(t))
        self.assertTrue(camp._regras_mudaram(t | {"regras": "outra"}))
        self.assertTrue(camp._regras_mudaram(t | {"criterios": ["mais fácil"]}))

    def test_dia_em_andamento_fica_de_fora(self):
        horas = {"XYZ": {("2026-12-28", "09:30"): 1, ("2026-12-29", "09:30"): 1}}
        def dias(*hora):
            return [k[0] for k in dados.so_pregoes_encerrados(horas, datetime(2026, 12, 29, *hora))["XYZ"]]
        self.assertEqual(dias(12, 0), ["2026-12-28"])
        self.assertEqual(dias(16, 15), ["2026-12-28", "2026-12-29"])


if __name__ == "__main__":
    unittest.main()
