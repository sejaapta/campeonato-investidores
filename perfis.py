"""Os 8 investidores originais e as referências. Todos olham o mercado a cada 5 minutos.

As regras foram escritas ANTES de ver qualquer resultado. Se você mudar uma regra
depois de ver o resultado, teste em dados novos: senão está só decorando o passado.
"""

import random

import configuracao as cfg
from mercado import ABERTURA, FECHAMENTO, MAXIMA
from motor import Compra, Venda

# Cada barra vale 5 minutos.
BARRAS_POR_DIA = 78
MEIA_HORA = 6
ULTIMA_ENTRADA = BARRAS_POR_DIA - 7     # day trade não abre operação na última meia hora
ESPERA = 3                              # ninguém compra nos primeiros 15 minutos, os mais confusos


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

class DayTrader(Perfil):
    """Compra e vende no mesmo dia. Cada um define quando entra e quando sai."""
    fecha_no_dia = True
    comeca = ESPERA
    vagas = 2
    peso = 0.5
    stop = 0.01

    def decidir(self, v):
        ordens = [Venda(a, motivo) for a, p in v.posicoes.items() if (motivo := self.sair(v, a, p))]
        livres = self.vagas - len(v.posicoes)
        if livres <= 0 or not self.comeca <= v.numero_da_barra <= ULTIMA_ENTRADA:
            return ordens
        sinais = [(*sinal, a) for a in cfg.ACOES if a not in v.posicoes and (sinal := self.entrar(v, a))]
        return ordens + [Compra(a, self.peso, self.stop, motivo) for _, motivo, a in sorted(sinais, reverse=True)[:livres]]

    def entrar(self, v, a):
        """Devolve (força do sinal, motivo) ou nada."""

    def sair(self, v, a, posicao):
        """Devolve o motivo da venda ou nada."""


def alta_recente(v, a, barras):
    hoje = v.hoje(a)
    return v.preco(a) / hoje[-min(barras, len(hoje))][ABERTURA] - 1


class Performance(DayTrader):
    nome = "Performance"
    descricao = "Compra as ações mais fortes do dia assim que passam de 2% de alta"
    stop = 0.015

    def entrar(self, v, a):
        alta = v.variacao_no_dia(a)
        if alta >= 0.02 and v.preco(a) >= max(b[MAXIMA] for b in v.hoje(a)) * 0.998:
            return alta, f"sobe {alta:.1%} no dia e está perto da máxima"


class Atencioso(DayTrader):
    nome = "Atencioso"
    descricao = "Compra com volume alto e preço acima da média do dia; sai se perder a média"
    exposicao_maxima = 0.7
    peso = 0.35
    stop = 0.015

    def entrar(self, v, a):
        if v.variacao_no_dia(a) >= 0.005 and v.preco(a) > v.preco_medio_do_dia(a):
            volume = v.volume_relativo(a)
            if volume >= 1.5:
                return volume, f"volume {volume:.1f} vezes o normal e preço acima da média do dia"

    def sair(self, v, a, posicao):
        if v.preco(a) < v.preco_medio_do_dia(a) * 0.999:
            return "perdeu o preço médio do dia"


class Ansioso(DayTrader):
    nome = "Ansioso"
    descricao = "Compra o que disparou nos últimos 15 minutos e vende no primeiro susto"
    vagas, peso = 1, 1.0

    def entrar(self, v, a):
        alta = alta_recente(v, a, 3)
        if alta >= 0.008:
            return alta, f"subiu {alta:.1%} em 15 minutos"

    def sair(self, v, a, posicao):
        if alta_recente(v, a, 2) <= -0.002:
            return "levou um susto: caiu nos últimos 10 minutos"


# -------------------------------- Podem ficar com a ação de um dia para o outro

class Continuo(Perfil):
    """Confere as regras a cada 5 minutos e não recompra no mesmo dia o que acabou de vender."""

    def __init__(self):
        self._dia, self._vendidas = None, set()

    def decidir(self, v):
        if v.dia != self._dia:
            self._dia, self._vendidas = v.dia, set()
        if v.numero_da_barra < ESPERA:
            return []
        ordens = [o for o in self.avaliar(v) if isinstance(o, Venda) or o.ativo not in self._vendidas]
        self._vendidas |= {o.ativo for o in ordens if isinstance(o, Venda)}
        return ordens

    def avaliar(self, v):
        return []


class Conservador(Continuo):
    nome = "Conservador"
    descricao = "Só fundos de índice em alta, no máximo metade do dinheiro"
    exposicao_maxima = 0.5

    def avaliar(self, v):
        ordens = []
        for a in cfg.INDICES:
            f = v.fechamentos(a, 100)
            if a in v.posicoes and f[-1] < media(f) * 0.995:
                ordens.append(Venda(a, "índice abaixo da média de 100 dias"))
            elif a not in v.posicoes and f[-1] > media(f):
                ordens.append(Compra(a, 0.25, 0.04, "índice acima da média de 100 dias"))
        return ordens


class Preguicoso(Continuo):
    nome = "Preguiçoso"
    descricao = "Compra fundos de índice no começo da semana e não mexe mais"
    exige_stop = False      # única exceção ao stop: a graça é não mexer

    def avaliar(self, v):
        faltam = [a for a in cfg.INDICES if a not in v.posicoes]
        if not faltam or not v.primeiro_dia_da_semana:
            return []
        return [Compra(faltam[0], 0.5 if len(faltam) == 2 else 1.0, None, "compra semanal de índice")]


class Disciplinado(Continuo):
    nome = "Disciplinado"
    descricao = "Segue a tendência: compra na máxima de 20 dias, vende ao perder a média de 50"
    exposicao_maxima = 0.8

    def avaliar(self, v):
        ordens, sinais = [], []
        for a in cfg.ACOES:
            f = v.fechamentos(a, 50)
            if a in v.posicoes:
                if f[-1] < media(f):
                    ordens.append(Venda(a, "caiu abaixo da média de 50 dias"))
            elif f[-1] >= max(f[-20:]) and media(f[-20:]) > media(f):
                sinais.append((f[-1] / media(f), a))
        vagas = 4 - len(v.posicoes)
        return ordens + [Compra(a, 0.2, 0.05, "máxima de 20 dias em tendência de alta") for _, a in sorted(sinais, reverse=True)[:vagas]]


class DoContra(Continuo):
    nome = "Do contra"
    descricao = "Compra ações boas que caíram demais e espera a volta"
    exposicao_maxima = 0.6

    def avaliar(self, v):
        ordens, sinais = [], []
        for a in cfg.ACOES:
            f = v.fechamentos(a, 200)
            termometro = rsi(f)
            if a in v.posicoes:
                if termometro > 60:
                    ordens.append(Venda(a, "já se recuperou"))
                elif v.instante - v.posicoes[a].instante >= 5 * BARRAS_POR_DIA:
                    ordens.append(Venda(a, "não se recuperou em 5 dias"))
            elif termometro < 10 and f[-1] > media(f):
                sinais.append((termometro, a))
        vagas = 2 - len(v.posicoes)
        return ordens + [Compra(a, 0.3, 0.033, f"queda exagerada (termômetro em {t:.0f})") for t, a in sorted(sinais)[:vagas]]


class Cetico(Continuo):
    nome = "Cético"
    descricao = "Só compra com três sinais a favor; pode passar semanas parado"
    exposicao_maxima = 0.5

    def avaliar(self, v):
        ordens, sinais = [], []
        indice = v.fechamentos("SPY", 50)
        mercado_bom = indice[-1] > media(indice)
        for a in cfg.ACOES:
            if a in v.posicoes:
                f = v.fechamentos(a, 20)
                if f[-1] < media(f):
                    ordens.append(Venda(a, "perdeu a média de 20 dias"))
                continue
            if not mercado_bom or v.variacao_no_dia(a) <= 0:
                continue
            volume = v.volume_relativo(a)
            if volume < 1.5:
                continue
            f = v.fechamentos(a, 200)
            if media(f[-50:]) > media(f) and f[-1] > media(f[-50:]) and f[-1] > media(f[-20:]):
                sinais.append((volume, a))
        vagas = 2 - len(v.posicoes)
        return ordens + [Compra(a, 0.25, 0.04, f"mercado em alta, ação em alta e volume {vol:.1f} vezes o normal")
                         for vol, a in sorted(sinais, reverse=True)[:vagas]]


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


class TendenciaSemIA(Continuo):
    nome = "Tendência no SPY"
    descricao = "Fica no índice enquanto ele está acima da média de 200 dias"
    exige_stop = False

    def avaliar(self, v):
        f = v.fechamentos("SPY", 200)
        if "SPY" in v.posicoes:
            return [Venda("SPY", "índice abaixo da média de 200 dias")] if f[-1] < media(f) * 0.995 else []
        return [Compra("SPY", 1.0, None, "índice acima da média de 200 dias")] if f[-1] > media(f) else []


class Aleatorio(Perfil):
    nome = "Aleatório"
    descricao = "Todo dia sorteia uma ação e um horário"
    fecha_no_dia = True

    def __init__(self, semente=0):
        self._sorteio = random.Random(semente)
        self._dia = self._ativo = self._barra = None

    def decidir(self, v):
        if v.dia != self._dia:
            self._dia, self._ativo = v.dia, self._sorteio.choice(cfg.ACOES)
            self._barra = self._sorteio.randrange(ULTIMA_ENTRADA)
        return [Compra(self._ativo, 1.0, 0.015, "sorteio")] if v.numero_da_barra == self._barra else []


INVESTIDORES = [Performance, Atencioso, Conservador, Preguicoso, Disciplinado, DoContra, Cetico, Ansioso]
REFERENCIAS = [ComprarESegurar, Caixa, TendenciaSemIA]
