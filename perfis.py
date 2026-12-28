"""Os 8 tipos de investidor e as 4 referências, como regras fixas (ainda sem IA).

As regras foram escritas ANTES de ver qualquer resultado. Se você mudar uma regra
depois de ver o resultado, teste em dados novos: senão está só decorando o passado.
"""

import random

import configuracao as cfg
from mercado import ABERTURA, FECHAMENTO, MAXIMA
from motor import Compra, Venda


def media(valores):
    return sum(valores) / len(valores)


def rsi(fechamentos, periodo=2):
    """Termômetro de 0 a 100: perto de 0, caiu demais; perto de 100, subiu demais."""
    mudancas = [b - a for a, b in zip(fechamentos[-periodo - 1:], fechamentos[-periodo:])]
    altas = sum(m for m in mudancas if m > 0)
    quedas = -sum(m for m in mudancas if m < 0)
    return 50.0 if altas + quedas == 0 else 100 * altas / (altas + quedas)


class Perfil:
    nome = ""
    descricao = ""
    exposicao_maxima = 1.0
    fecha_no_dia = False
    exige_stop = True

    def decidir(self, visao):
        return []


# ---------------------------------------------------------------- Day traders

class Performance(Perfil):
    nome = "Performance"
    descricao = "A cada hora, compra as ações mais fortes do dia"
    fecha_no_dia = True

    def decidir(self, v):
        vagas = 2 - len(v.posicoes)
        if vagas <= 0 or v.numero_da_barra < 1:
            return []
        fortes = []
        for a in cfg.ACOES:
            alta = v.variacao_no_dia(a)
            maxima = max(b[MAXIMA] for b in v.hoje(a))
            if a not in v.posicoes and alta >= 0.02 and v.preco(a) >= maxima * 0.997:
                fortes.append((alta, a))
        return [Compra(a, 0.5, 0.015, f"sobe {alta:.1%} no dia e está perto da máxima")
                for alta, a in sorted(fortes, reverse=True)[:vagas]]


class Atencioso(Perfil):
    nome = "Atencioso"
    descricao = "Olha tudo a cada hora; opera só com volume alto, até 2 compras por dia"
    exposicao_maxima = 0.7
    fecha_no_dia = True

    def __init__(self):
        self._dia, self._compras = None, 0

    def decidir(self, v):
        if v.dia != self._dia:
            self._dia, self._compras = v.dia, 0
        ordens = [Venda(a, "perdeu o preço médio do dia") for a in v.posicoes if v.preco(a) < v.preco_medio_do_dia(a)]
        vagas = 2 - self._compras
        if vagas <= 0 or v.numero_da_barra < 1:
            return ordens
        sinais = []
        for a in cfg.ACOES:
            if a in v.posicoes or v.variacao_no_dia(a) < 0.005 or v.preco(a) <= v.preco_medio_do_dia(a):
                continue
            volume = v.volume_relativo(a)
            if volume >= 1.5:
                sinais.append((volume, a))
        for volume, a in sorted(sinais, reverse=True)[:vagas]:
            ordens.append(Compra(a, 0.35, 0.015, f"volume {volume:.1f} vezes o normal e preço acima da média do dia"))
            self._compras += 1
        return ordens


class Ansioso(Perfil):
    nome = "Ansioso"
    descricao = "Compra o que acabou de subir e vende no primeiro susto"
    fecha_no_dia = True

    def decidir(self, v):
        def ultima_hora(a):
            barra = v.hoje(a)[-1]
            return barra[FECHAMENTO] / barra[ABERTURA] - 1

        if v.posicoes:
            return [Venda(a, "levou um susto: caiu na última hora") for a in v.posicoes if ultima_hora(a) < 0]
        alta, a = max((ultima_hora(a), a) for a in cfg.ACOES)
        return [Compra(a, 1.0, 0.01, f"subiu {alta:.1%} na última hora")] if alta >= 0.008 else []


# ------------------------------------------------- Decidem uma vez por dia

class Diario(Perfil):
    """Decide no fim do pregão; a ordem sai na abertura do dia seguinte."""

    def decidir(self, v):
        return self.decidir_no_dia(v) if v.ultima_barra else []


class Conservador(Diario):
    nome = "Conservador"
    descricao = "Só fundos de índice, no máximo metade do dinheiro"
    exposicao_maxima = 0.5

    def decidir_no_dia(self, v):
        ordens = []
        for a in cfg.INDICES:
            f = v.fechamentos(a, 100)
            acima = f[-1] > media(f)
            if a in v.posicoes and not acima:
                ordens.append(Venda(a, "índice abaixo da média de 100 dias"))
            elif a not in v.posicoes and acima:
                ordens.append(Compra(a, 0.25, 0.04, "índice acima da média de 100 dias"))
        return ordens


class Preguicoso(Diario):
    nome = "Preguiçoso"
    descricao = "Uma vez por semana, compra fundos de índice e não mexe mais"
    exige_stop = False      # única exceção ao stop: a graça é não mexer

    def decidir_no_dia(self, v):
        if not v.primeiro_dia_da_semana:
            return []
        faltam = [a for a in ("SPY", "QQQ") if a not in v.posicoes]
        if not faltam:
            return []
        return [Compra(faltam[0], 0.5 if len(faltam) == 2 else 1.0, None, "compra semanal de índice")]


class Disciplinado(Diario):
    nome = "Disciplinado"
    descricao = "Segue a tendência: compra na máxima de 20 dias, vende ao perder a média de 50"
    exposicao_maxima = 0.8

    def decidir_no_dia(self, v):
        ordens, sinais = [], []
        for a in cfg.ACOES:
            f = v.fechamentos(a, 50)
            if a in v.posicoes:
                if f[-1] < media(f):
                    ordens.append(Venda(a, "caiu abaixo da média de 50 dias"))
            elif f[-1] >= max(f[-20:]) and media(f[-20:]) > media(f):
                sinais.append((f[-1] / media(f), a))
        vagas = 4 - len(v.posicoes)
        ordens += [Compra(a, 0.2, 0.05, "máxima de 20 dias em tendência de alta") for _, a in sorted(sinais, reverse=True)[:vagas]]
        return ordens


class DoContra(Diario):
    nome = "Do contra"
    descricao = "Compra ações boas que caíram demais e espera a volta"
    exposicao_maxima = 0.6

    def decidir_no_dia(self, v):
        ordens, sinais = [], []
        for a in cfg.ACOES:
            f = v.fechamentos(a, 200)
            termometro = rsi(f)
            if a in v.posicoes:
                if termometro > 60:
                    ordens.append(Venda(a, "já se recuperou"))
                elif v.instante - v.posicoes[a].instante >= 34:     # cerca de 5 pregões
                    ordens.append(Venda(a, "não se recuperou em 5 dias"))
            elif f[-1] > media(f) and termometro < 10:
                sinais.append((termometro, a))
        vagas = 2 - len(v.posicoes)
        ordens += [Compra(a, 0.3, 0.033, f"queda exagerada (termômetro em {t:.0f})") for t, a in sorted(sinais)[:vagas]]
        return ordens


class Cetico(Diario):
    nome = "Cético"
    descricao = "Só compra com três sinais a favor; pode passar semanas parado"
    exposicao_maxima = 0.5

    def decidir_no_dia(self, v):
        ordens, sinais = [], []
        indice = v.fechamentos("SPY", 50)
        mercado_bom = indice[-1] > media(indice)
        for a in cfg.ACOES:
            f = v.fechamentos(a, 200)
            if a in v.posicoes:
                if f[-1] < media(f[-20:]):
                    ordens.append(Venda(a, "perdeu a média de 20 dias"))
                continue
            tendencia = media(f[-50:]) > media(f) and f[-1] > media(f[-50:])
            if mercado_bom and tendencia and f[-1] > media(f[-20:]) and v.variacao_no_dia(a) > 0:
                volume = v.volume_relativo(a)
                if volume >= 1.5:
                    sinais.append((volume, a))
        vagas = 2 - len(v.posicoes)
        ordens += [Compra(a, 0.25, 0.04, f"mercado em alta, ação em alta e volume {vol:.1f} vezes o normal")
                   for vol, a in sorted(sinais, reverse=True)[:vagas]]
        return ordens


# --------------------------------------------------------------- Referências

class ComprarESegurar(Perfil):
    nome = "Comprar e segurar SPY"
    descricao = "Compra o índice S&P 500 no primeiro dia e não faz mais nada"
    exige_stop = False

    def decidir(self, v):
        return [] if v.posicoes else [Compra("SPY", 1.0, None, "primeira compra")]


class Caixa(Perfil):
    nome = "Ficar em caixa"
    descricao = "Não faz nada"


class TendenciaSemIA(Diario):
    nome = "Tendência no SPY"
    descricao = "Fica no índice enquanto ele está acima da média de 200 dias"
    exige_stop = False

    def decidir_no_dia(self, v):
        f = v.fechamentos("SPY", 200)
        acima = f[-1] > media(f)
        if "SPY" in v.posicoes:
            return [] if acima else [Venda("SPY", "índice abaixo da média de 200 dias")]
        return [Compra("SPY", 1.0, None, "índice acima da média de 200 dias")] if acima else []


class Aleatorio(Perfil):
    nome = "Aleatório"
    descricao = "Todo dia sorteia uma ação e um horário"
    fecha_no_dia = True

    def __init__(self, semente=0):
        self._sorteio = random.Random(semente)
        self._dia = self._ativo = self._barra = None

    def decidir(self, v):
        if v.dia != self._dia:
            self._dia = v.dia
            self._ativo = self._sorteio.choice(cfg.ACOES)
            self._barra = self._sorteio.randrange(5)
        if v.numero_da_barra == self._barra:
            return [Compra(self._ativo, 1.0, 0.015, "sorteio")]
        return []


INVESTIDORES = [Performance, Atencioso, Conservador, Preguicoso, Disciplinado, DoContra, Cetico, Ansioso]
REFERENCIAS = [ComprarESegurar, Caixa, TendenciaSemIA]
