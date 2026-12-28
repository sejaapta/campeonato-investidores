"""Mercado de brinquedo, com preços inventados e fáceis de conferir à mão."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from mercado import Mercado  # noqa: E402

DIAS = ["2026-01-05", "2026-01-06", "2026-01-07"]
HORAS = ["09:30", "10:30", "11:30"]


def mercado_de_brinquedo(precos):
    """precos = {ativo: [[(abertura, maxima, minima, fechamento), ...] por dia]}"""
    horas, diarios = {}, {}
    for ativo, dias in precos.items():
        horas[ativo] = {(DIAS[i], HORAS[j]): (*b, 1000.0) for i, barras in enumerate(dias) for j, b in enumerate(barras)}
        diarios[ativo] = [("2026-01-02", dias[0][0][0])] + [(DIAS[i], barras[-1][3]) for i, barras in enumerate(dias)]
    return Mercado(horas, diarios)


def parado(preco, dias=3):
    return [[(preco,) * 4 for _ in HORAS] for _ in range(dias)]
