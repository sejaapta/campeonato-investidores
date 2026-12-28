"""Organiza os preços e garante que nenhum perfil veja o futuro."""

from bisect import bisect_left

ABERTURA, MAXIMA, MINIMA, FECHAMENTO, VOLUME = range(5)


class Mercado:
    """Guarda só os horários em que TODOS os ativos têm preço.

    Para um pregão ao vivo:
      previstas = {dia: quantas barras o pregão completo terá}
      em_andamento = (dia, número da barra que ainda não fechou)
    """

    def __init__(self, horas, diarios, previstas=None, em_andamento=None):
        self._previstas = previstas or {}
        self.em_andamento = em_andamento
        self.ativos = list(horas)
        comuns = sorted(set.intersection(*(set(h) for h in horas.values())))
        self.dias = sorted({dia for dia, _ in comuns})
        self.horarios = {dia: [] for dia in self.dias}
        for dia, hora in comuns:
            self.horarios[dia].append(hora)
        self.barras = {a: {dia: [horas[a][(dia, h)] for h in self.horarios[dia]] for dia in self.dias} for a in self.ativos}
        self._datas = {a: [d for d, _ in diarios[a]] for a in self.ativos}
        self._fechamentos = {a: [f for _, f in diarios[a]] for a in self.ativos}

    def ultima_barra_do_dia(self, dia):
        return self._previstas.get(dia, len(self.horarios[dia])) - 1

    def fechamentos_antes(self, ativo, dia, quantos):
        fim = bisect_left(self._datas[ativo], dia)      # só dias ANTERIORES
        return self._fechamentos[ativo][max(0, fim - quantos):fim]


class Visao:
    """O que um perfil enxerga em um instante: o passado e a barra que acabou de fechar."""

    def __init__(self, mercado, indice_dia, indice_barra, instante, conta):
        self._mercado = mercado
        self._i = indice_dia
        self._j = indice_barra
        self.dia = mercado.dias[indice_dia]
        self.instante = instante
        self.posicoes = dict(conta.posicoes)
        self.numero_da_barra = indice_barra
        self.ultima_barra = indice_barra == mercado.ultima_barra_do_dia(self.dia)
        self.primeiro_dia_da_semana = indice_dia == 0 or _semana(self.dia) != _semana(mercado.dias[indice_dia - 1])

    def hoje(self, ativo):
        return self._mercado.barras[ativo][self.dia][: self._j + 1]

    def preco(self, ativo):
        return self._mercado.barras[ativo][self.dia][self._j][FECHAMENTO]

    def fechamentos(self, ativo, quantos):
        """Fechamentos diários de dias passados, terminando no preço de agora."""
        return self._mercado.fechamentos_antes(ativo, self.dia, quantos - 1) + [self.preco(ativo)]

    def variacao_no_dia(self, ativo):
        ontem = self._mercado.fechamentos_antes(ativo, self.dia, 1)
        return self.preco(ativo) / ontem[0] - 1 if ontem else 0.0

    def volume_relativo(self, ativo, dias=10):
        """Volume de hoje até agora, comparado com a média no mesmo horário."""
        anteriores = [self._mercado.barras[ativo][d][: self._j + 1] for d in self._mercado.dias[max(0, self._i - dias): self._i]]
        if not anteriores:
            return 0.0
        media = sum(sum(b[VOLUME] for b in barras) for barras in anteriores) / len(anteriores)
        return sum(b[VOLUME] for b in self.hoje(ativo)) / media if media else 0.0

    def preco_medio_do_dia(self, ativo):
        """Preço médio ponderado pelo volume (os traders chamam de VWAP)."""
        barras = self.hoje(ativo)
        volume = sum(b[VOLUME] for b in barras)
        if not volume:
            return self.preco(ativo)
        return sum((b[MAXIMA] + b[MINIMA] + b[FECHAMENTO]) / 3 * b[VOLUME] for b in barras) / volume


def _semana(dia):
    from datetime import date
    return date.fromisoformat(dia).isocalendar()[:2]
