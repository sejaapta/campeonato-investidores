"""Faz o tempo andar, executa ordens e aplica os limites de risco."""

from dataclasses import dataclass, field

import configuracao as cfg
from conta import Conta
from humor import Humor
from mercado import ABERTURA, FECHAMENTO, MINIMA, Visao


@dataclass
class Compra:
    ativo: str
    peso: float             # parte do patrimônio desejada (0 a 1)
    stop_pct: float | None
    motivo: str


@dataclass
class Venda:
    ativo: str
    motivo: str


@dataclass
class Resultado:
    nome: str
    operacoes: list = field(default_factory=list)
    curva: list = field(default_factory=list)       # patrimônio em centavos no fim de cada dia
    taxas: int = 0
    congelado_em: str | None = None
    recusadas: int = 0
    dias: list = field(default_factory=list)
    humores: list = field(default_factory=list)     # humor no fim de cada dia
    abertas: list = field(default_factory=list)     # posições ainda em carteira
    pendentes: list = field(default_factory=list)   # ordens que saem na abertura da próxima barra


def tamanho_da_compra(ordem, conta, precos, perfil):
    """O motor decide o tamanho. O perfil pede, mas não passa dos limites."""
    patrimonio = conta.patrimonio(precos)
    limites = [
        ordem.peso * patrimonio,
        perfil.exposicao_maxima * patrimonio - conta.investido(precos),
        conta.disponivel,
    ]
    if ordem.stop_pct:
        limites.append(cfg.RISCO_POR_OPERACAO * patrimonio / ordem.stop_pct)
    elif perfil.exige_stop:
        return 0
    return int(max(0, min(limites)))


def simular(mercado, perfil, congelar=True, com_humor=False, inicio=None, fim=None, encerrar=True):
    """Roda um perfil entre os dias inicio e fim (os dois entram).

    congelar=False serve só para medir o efeito da trava de queda.
    encerrar=False mantém as posições abertas: a temporada continua amanhã.
    """
    humor = Humor() if com_humor else None
    conta = Conta()
    resultado = Resultado(perfil.nome)
    pendentes = []
    pico = conta.disponivel
    instante = 0

    def vender(ativo, preco, dia, j, quando, motivo):
        posicao = conta.posicoes[ativo]
        recebido, liquido, taxas = conta.vender(ativo, preco, dia)
        if humor:
            humor.registrar_venda(liquido - posicao.custo, i)
        resultado.operacoes.append({
            "ativo": ativo, "dia_compra": posicao.dia, "barra_compra": posicao.instante - inicio_do_dia[posicao.dia],
            "preco_compra": round(posicao.preco_entrada, 4), "motivo_compra": posicao.motivo,
            "dia_venda": dia, "barra_venda": j, "quando_venda": quando, "preco_venda": round(recebido, 4),
            "motivo_venda": motivo, "quantidade": str(posicao.quantidade), "custo": posicao.custo,
            "taxas": taxas, "lucro": liquido - posicao.custo,
        })

    inicio_do_dia = {}
    for i, dia in enumerate(mercado.dias):
        if (inicio and dia < inicio) or (fim and dia > fim):
            continue
        conta.novo_dia(dia)
        inicio_do_dia[dia] = instante
        ultima = mercado.ultima_barra_do_dia(dia)
        patrimonio_inicial = None

        for j in range(len(mercado.horarios[dia])):
            barra = {a: mercado.barras[a][dia][j] for a in mercado.ativos}
            aberturas = {a: b[ABERTURA] for a, b in barra.items()}
            fechamentos = {a: b[FECHAMENTO] for a, b in barra.items()}
            if patrimonio_inicial is None:
                patrimonio_inicial = conta.patrimonio(aberturas)

            # 1. Ordens decididas na barra anterior são executadas na abertura desta.
            for ordem in pendentes:
                if isinstance(ordem, Venda):
                    if ordem.ativo in conta.posicoes:
                        vender(ordem.ativo, aberturas[ordem.ativo], dia, j, "abertura", ordem.motivo)
            for ordem in pendentes:
                if isinstance(ordem, Compra) and resultado.congelado_em is None:
                    if conta.patrimonio(aberturas) <= patrimonio_inicial * (1 - cfg.PERDA_MAXIMA_DO_DIA):
                        resultado.recusadas += 1
                        continue
                    valor = tamanho_da_compra(ordem, conta, aberturas, perfil)
                    if humor:
                        valor = int(valor * humor.fator(conta.patrimonio(aberturas), pico, i))
                    if valor < cfg.ORDEM_MINIMA or ordem.ativo in conta.posicoes:
                        resultado.recusadas += 1
                        continue
                    conta.comprar(ordem.ativo, valor, aberturas[ordem.ativo], dia, instante, ordem.stop_pct, ordem.motivo)
            pendentes = []

            # 2. Stop: se o preço furou o limite, vende. Se já abriu abaixo, vende na abertura (pior).
            for ativo, posicao in list(conta.posicoes.items()):
                if posicao.stop and barra[ativo][MINIMA] <= posicao.stop:
                    vender(ativo, min(posicao.stop, barra[ativo][ABERTURA]), dia, j, "stop", "stop de proteção")

            # Ao vivo: a barra ainda não fechou. Só os passos acima podem acontecer no meio dela.
            if mercado.em_andamento == (dia, j):
                break

            # 3. Day trade termina no dia, com venda já agendada para o fechamento.
            if perfil.fecha_no_dia and j == ultima:
                for ativo in list(conta.posicoes):
                    vender(ativo, fechamentos[ativo], dia, j, "fechamento", "fim do dia")

            # 4. Limite de queda total.
            patrimonio = conta.patrimonio(fechamentos)
            pico = max(pico, patrimonio)
            if congelar and resultado.congelado_em is None and patrimonio <= pico * (1 - cfg.QUEDA_QUE_CONGELA):
                resultado.congelado_em = dia
                pendentes = [Venda(a, "perfil congelado") for a in conta.posicoes]

            # 5. O perfil olha a barra que acabou de fechar e decide para a próxima.
            if resultado.congelado_em is None:
                ordens = perfil.decidir(Visao(mercado, i, j, instante, conta))
                if conta.disponivel < cfg.ORDEM_MINIMA:
                    ordens = [o for o in ordens if isinstance(o, Venda)]    # sem dinheiro livre, nem tenta
                if perfil.fecha_no_dia and j >= ultima - 1:
                    ordens = [o for o in ordens if isinstance(o, Venda)]    # não abre no fim do dia
                pendentes = ordens
            instante += 1

        resultado.curva.append(conta.patrimonio(fechamentos))
        resultado.dias.append(dia)
        if humor:
            parou = resultado.congelado_em is not None
            resultado.humores.append("fora" if parou else humor.estado(resultado.curva[-1], pico, i))

    # Fim do período: o que sobrou é vendido, para a comparação ser justa.
    if encerrar and resultado.dias:
        for ativo in list(conta.posicoes):
            vender(ativo, fechamentos[ativo], resultado.dias[-1], ultima, "fechamento", "fim da simulação")
        resultado.curva[-1] = conta.patrimonio(fechamentos)
    for ativo, posicao in conta.posicoes.items():
        valor = round(float(posicao.quantidade) * fechamentos[ativo] * 100)
        resultado.abertas.append({"ativo": ativo, "desde": posicao.dia, "barra": posicao.instante - inicio_do_dia[posicao.dia], "custo": posicao.custo, "valor": valor, "motivo": posicao.motivo})
    resultado.pendentes = [{"tipo": "venda" if isinstance(o, Venda) else "compra", "ativo": o.ativo, "motivo": o.motivo} for o in pendentes]
    resultado.taxas = conta.taxas_pagas
    return resultado
