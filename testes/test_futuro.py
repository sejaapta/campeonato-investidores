"""Com preços reais: estragar o futuro não pode mudar nenhuma decisão do passado."""
import unittest

import apoio  # noqa: F401
import dados
from mercado import Mercado
from motor import simular
from perfis import INVESTIDORES, REFERENCIAS, Aleatorio
from perfis_novatos import NOVATOS

DIAS, CORTE = 30, 20


@unittest.skipUnless((dados.PASTA / "SPY_5m.csv").exists(), "rode antes: python rodar.py baixar")
class FuturoNaoMudaOPassado(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        horas, diarios = dados.carregar()
        dias = sorted({d for d, _ in horas["SPY"]})[-DIAS:]
        corte = dias[CORTE]
        horas = {a: {k: b for k, b in h.items() if k[0] >= dias[0]} for a, h in horas.items()}
        cls.normal = Mercado(horas, diarios)
        cls.estragado = Mercado(
            {a: {k: (b if k[0] < corte else tuple(v * 3 for v in b)) for k, b in h.items()} for a, h in horas.items()},
            {a: [(d, f if d < corte else f * 3) for d, f in s] for a, s in diarios.items()})
        cls.corte = corte

    def test_nenhum_perfil_ve_o_futuro(self):
        for classe in INVESTIDORES + NOVATOS + REFERENCIAS + [Aleatorio]:
            with self.subTest(perfil=classe.nome):
                a, b = (simular(m, classe(), com_humor=True) for m in (self.normal, self.estragado))
                self.assertEqual(a.humores[:CORTE], b.humores[:CORTE])
                self.assertEqual(a.curva[:CORTE], b.curva[:CORTE])
                self.assertEqual([o for o in a.operacoes if o["dia_venda"] < self.corte],
                                 [o for o in b.operacoes if o["dia_venda"] < self.corte])

    def test_contas_fecham_com_precos_reais(self):
        for classe in INVESTIDORES + NOVATOS + REFERENCIAS:
            with self.subTest(perfil=classe.nome):
                r = simular(self.normal, classe())
                self.assertEqual(2500 + sum(o["lucro"] for o in r.operacoes), r.curva[-1])
                if classe.fecha_no_dia:
                    self.assertTrue(all(o["dia_compra"] == o["dia_venda"] for o in r.operacoes))


if __name__ == "__main__":
    unittest.main()
