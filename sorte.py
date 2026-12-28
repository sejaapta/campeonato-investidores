"""Mede se um perfil escolheu bem as ações ou se qualquer ação daria no mesmo."""

import random

import configuracao as cfg
from conta import taxas_da_venda, _decimal
from mercado import ABERTURA, FECHAMENTO


def _lucro_trocando_acao(mercado, op, ativo):
    """Mesma data, mesmo horário e mesmo dinheiro, mas com outra ação."""
    entrada = mercado.barras[ativo][op["dia_compra"]][op["barra_compra"]][ABERTURA] * (1 + cfg.DERRAPAGEM)
    campo = ABERTURA if op["quando_venda"] == "abertura" else FECHAMENTO
    saida = mercado.barras[ativo][op["dia_venda"]][op["barra_venda"]][campo] * (1 - cfg.DERRAPAGEM)
    quantidade = op["custo"] / 100 / entrada
    bruto = int(quantidade * saida * 100)
    return bruto - taxas_da_venda(bruto, _decimal(quantidade)) - op["custo"]


def comparar_com_gemeos(mercado, operacoes, semente=1):
    """Em quantos % dos sorteios o perfil foi melhor que o gêmeo aleatório."""
    if not operacoes or any(op["ativo"] in cfg.INDICES for op in operacoes):
        return None     # para fundos de índice, a comparação justa é com o próprio SPY
    tabela = [[_lucro_trocando_acao(mercado, op, a) for a in cfg.ACOES] for op in operacoes]
    sorteio = random.Random(semente)
    real = sum(op["lucro"] for op in operacoes)
    piores = sum(sum(sorteio.choice(linha) for linha in tabela) < real for _ in range(cfg.GEMEOS_POR_PERFIL))
    return 100 * piores / cfg.GEMEOS_POR_PERFIL
