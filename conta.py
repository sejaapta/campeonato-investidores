"""Conta fictícia à vista: sem empréstimo, sem apostar na queda, sem corretora."""

from dataclasses import dataclass
from decimal import ROUND_CEILING, ROUND_DOWN, ROUND_HALF_UP, Decimal

import configuracao as cfg

SEIS_CASAS = Decimal("0.000001")


class OrdemRecusada(Exception):
    """A conta não permite a operação."""


@dataclass
class Posicao:
    quantidade: Decimal
    custo: int              # centavos pagos
    preco_entrada: float
    stop: float | None      # preço que dispara a venda de proteção
    dia: str
    instante: int           # número da barra, para saber há quanto tempo está aberta
    motivo: str


def _decimal(numero):
    return Decimal(str(numero))


def taxas_da_venda(valor_centavos, quantidade):
    """Cada taxa é arredondada para cima, até o próximo centavo."""
    sec = (_decimal(valor_centavos) * _decimal(cfg.TAXA_SEC_POR_DOLAR)).to_integral_value(ROUND_CEILING)
    taf = (quantidade * _decimal(cfg.TAXA_TAF_POR_ACAO) * 100).to_integral_value(ROUND_CEILING)
    return int(sec) + min(int(taf), cfg.TETO_TAF)


class Conta:
    def __init__(self, capital=None):
        self.disponivel = cfg.CAPITAL_INICIAL if capital is None else capital
        self.a_receber = {}     # dia da venda -> centavos que só liberam no pregão seguinte
        self.posicoes = {}
        self.taxas_pagas = 0

    def novo_dia(self, dia):
        """O dinheiro das vendas de dias anteriores fica livre para usar."""
        for dia_da_venda in [d for d in self.a_receber if d < dia]:
            self.disponivel += self.a_receber.pop(dia_da_venda)

    def comprar(self, ativo, valor, preco, dia, instante=0, stop_pct=None, motivo=""):
        if ativo in self.posicoes:
            raise OrdemRecusada(f"já existe posição em {ativo}")
        if valor < cfg.ORDEM_MINIMA:
            raise OrdemRecusada("abaixo do valor mínimo")
        if valor > self.disponivel:
            raise OrdemRecusada("dinheiro disponível insuficiente")
        pago = preco * (1 + cfg.DERRAPAGEM)
        quantidade = (_decimal(valor) / 100 / _decimal(pago)).quantize(SEIS_CASAS, ROUND_DOWN)
        custo = int((quantidade * _decimal(pago) * 100).to_integral_value(ROUND_HALF_UP))
        if quantidade <= 0:
            raise OrdemRecusada("quantidade zero")
        self.disponivel -= custo
        stop = pago * (1 - stop_pct) if stop_pct else None
        self.posicoes[ativo] = Posicao(quantidade, custo, pago, stop, dia, instante, motivo)
        return self.posicoes[ativo]

    def vender(self, ativo, preco, dia):
        """Vende a posição inteira. Devolve (preço recebido, valor líquido, taxas)."""
        if ativo not in self.posicoes:
            raise OrdemRecusada(f"não há {ativo} para vender")
        posicao = self.posicoes.pop(ativo)
        recebido = preco * (1 - cfg.DERRAPAGEM)
        bruto = int((posicao.quantidade * _decimal(recebido) * 100).to_integral_value(ROUND_DOWN))
        taxas = taxas_da_venda(bruto, posicao.quantidade)
        self.taxas_pagas += taxas
        self.a_receber[dia] = self.a_receber.get(dia, 0) + bruto - taxas
        return recebido, bruto - taxas, taxas

    def investido(self, precos):
        return sum(float(p.quantidade) * precos[a] * 100 for a, p in self.posicoes.items())

    def patrimonio(self, precos):
        return self.disponivel + sum(self.a_receber.values()) + self.investido(precos)
