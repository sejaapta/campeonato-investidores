"""Transforma as simulações em números e aplica os critérios definidos antes do teste."""

from statistics import mean, stdev

import configuracao as cfg

# Para 20 perfis, com 80% de chance de detectar uma vantagem real (ver o relatório, seção 10).
Z_VINTE_PERFIS = 3.023 + 0.842


def retorno(curva, inicio=None):
    return curva[-1] / (cfg.CAPITAL_INICIAL if inicio is None else inicio) - 1


def maior_queda(curva):
    pico, pior = cfg.CAPITAL_INICIAL, 0.0
    for valor in curva:
        pico = max(pico, valor)
        pior = max(pior, 1 - valor / pico)
    return pior


def metades(curva):
    meio = len(curva) // 2
    return retorno(curva[:meio]), retorno(curva[meio:], curva[meio - 1])


def operacoes_necessarias(lucros):
    """Quantas operações seriam precisas para confiar na vantagem observada."""
    if len(lucros) < 2 or mean(lucros) <= 0 or stdev(lucros) == 0:
        return None
    return round((Z_VINTE_PERFIS / (mean(lucros) / stdev(lucros))) ** 2)


def resumir(resultado, descricao, percentil_gemeos=None):
    lucros = [op["lucro"] for op in resultado.operacoes]
    a, b = metades(resultado.curva)
    # Derrapagem: 0,05% na compra e 0,05% na venda.
    derrapagem = sum(op["custo"] + op["custo"] + op["lucro"] + op["taxas"] for op in resultado.operacoes) * cfg.DERRAPAGEM
    return {
        "nome": resultado.nome, "descricao": descricao,
        "saldo_final": round(resultado.curva[-1]), "retorno": retorno(resultado.curva),
        "metade_1": a, "metade_2": b, "maior_queda": maior_queda(resultado.curva),
        "operacoes": len(lucros), "acertos": sum(l > 0 for l in lucros) / len(lucros) if lucros else None,
        "taxas": resultado.taxas, "derrapagem": round(derrapagem), "congelado_em": resultado.congelado_em,
        "gemeos": percentil_gemeos, "operacoes_necessarias": operacoes_necessarias(lucros),
    }


def avaliar(perfil, spy, aleatorios):
    """Devolve a lista de critérios com verdadeiro ou falso. Precisa passar em todos."""
    abaixo = sum(r < perfil["retorno"] for r in aleatorios)
    perfil["contas_aleatorias"] = 100 * abaixo / len(aleatorios)
    necessarias = perfil["operacoes_necessarias"]
    criterios = {
        "Ganhou do SPY na 1ª metade": perfil["metade_1"] > spy["metade_1"],
        "Ganhou do SPY na 2ª metade": perfil["metade_2"] > spy["metade_2"],
        "Ganhou de 95% das escolhas sorteadas": (perfil["gemeos"] if perfil["gemeos"] is not None else 0) >= 95,
        "Queda máxima menor que 15%": perfil["maior_queda"] < 0.15,
        "Operações suficientes": necessarias is not None and perfil["operacoes"] >= necessarias,
    }
    perfil["criterios"] = criterios
    perfil["aprovado"] = all(criterios.values())
    return perfil
