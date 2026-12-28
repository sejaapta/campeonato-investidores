"""A turma dos novatos: 12 estratégias em uma liga própria, também de 5 em 5 minutos.

Assim como os originais, foram escritas antes de ver qualquer resultado.
"""

from datetime import date, timedelta
from statistics import pstdev

import configuracao as cfg
from mercado import ABERTURA, FECHAMENTO, MAXIMA
from motor import Compra, Venda
from perfis import BARRAS_POR_DIA, MEIA_HORA, Continuo, DayTrader, Perfil, alta_recente, media, rsi


def oscilacao(fechamentos):
    """Quanto o preço costuma variar por dia."""
    return pstdev(b / a - 1 for a, b in zip(fechamentos, fechamentos[1:]))


# ---------------------------------------------------------------- Day traders

class Rompedor(DayTrader):
    nome = "Rompedor"
    descricao = "Compra quando a ação passa da máxima da primeira meia hora"
    comeca = MEIA_HORA
    stop = 0.012

    def entrar(self, v, a):
        hoje = v.hoje(a)
        teto = max(b[MAXIMA] for b in hoje[:MEIA_HORA])
        if v.preco(a) > teto and hoje[-2][FECHAMENTO] <= teto:
            volume = v.volume_relativo(a)
            if volume >= 1.3:
                return volume, f"passou da máxima da primeira meia hora com volume {volume:.1f} vezes o normal"


class Relampago(DayTrader):
    nome = "Relâmpago"
    descricao = "Busca lucros pequenos: sai com 0,6% de ganho ou depois de 30 minutos"
    vagas, peso, stop = 1, 1.0, 0.005

    def entrar(self, v, a):
        medio = v.preco_medio_do_dia(a)
        if v.hoje(a)[-2][FECHAMENTO] <= medio < v.preco(a):
            volume = v.volume_relativo(a)
            if volume >= 1.3:
                return volume, "cruzou a média do dia para cima com volume alto"

    def sair(self, v, a, posicao):
        if v.preco(a) >= posicao.preco_entrada * 1.006:
            return "chegou no lucro planejado"
        if v.instante - posicao.instante >= MEIA_HORA:
            return "passou o tempo limite de 30 minutos"


class Elastico(DayTrader):
    nome = "Elástico"
    descricao = "Compra o que esticou demais para baixo e vende quando volta à média do dia"
    comeca = MEIA_HORA

    def entrar(self, v, a):
        distancia = v.preco(a) / v.preco_medio_do_dia(a) - 1
        if distancia <= -0.012 and alta_recente(v, a, 1) > 0:
            return -distancia, f"está {-distancia:.1%} abaixo da média do dia e parou de cair"

    def sair(self, v, a, posicao):
        if v.preco(a) >= v.preco_medio_do_dia(a):
            return "voltou à média do dia"


class Madrugador(DayTrader):
    nome = "Madrugador"
    descricao = "Só compra na primeira hora, ações que abriram em alta e seguraram"

    def entrar(self, v, a):
        if v.numero_da_barra > 12:
            return None
        abertura = v.hoje(a)[0][ABERTURA]
        salto = v.variacao_no_dia(a) - (v.preco(a) / abertura - 1)
        if salto >= 0.01 and v.preco(a) > abertura:
            return salto, f"abriu {salto:.1%} acima de ontem e continua subindo"


class Paciente(DayTrader):
    nome = "Paciente"
    descricao = "Espera a tarde e só então compra as mais fortes do dia, até o fechamento"
    comeca = 54             # 14h em Nova York

    def entrar(self, v, a):
        alta = v.variacao_no_dia(a)
        if alta >= 0.01 and v.preco(a) > v.preco_medio_do_dia(a) and v.preco(a) > v.hoje(a)[0][ABERTURA]:
            return alta, f"chegou à tarde com {alta:.1%} de alta"


# -------------------------------- Podem ficar com a ação de um dia para o outro

class Coruja(Perfil):
    nome = "Coruja"
    descricao = "Compra o índice no fim da tarde, dorme comprada e vende de manhã"

    def decidir(self, v):
        if v.ultima_barra:
            return [Venda(a, "vende na abertura") for a in v.posicoes]
        if v.numero_da_barra == BARRAS_POR_DIA - 3 and not v.posicoes:
            return [Compra("SPY", 0.5, 0.02, "compra para passar a noite")]
        return []


class Semanal(Continuo):
    """Mantém as 5 melhores ações de uma lista. Só troca no primeiro dia da semana."""
    motivo = ""

    def __init__(self):
        super().__init__()
        self._ordem, self._feita_em = [], None

    def ordenar(self, v):
        return []

    def avaliar(self, v):
        saem = []
        if v.primeiro_dia_da_semana and self._feita_em != v.dia:
            self._ordem, self._feita_em = self.ordenar(v), v.dia
            saem = [a for a in v.posicoes if a not in self._ordem[:10]]     # tolerância: só sai quem deixou os 10 primeiros
        vagas = 5 - (len(v.posicoes) - len(saem))
        entram = [a for a in self._ordem[:5] if a not in v.posicoes][:max(0, vagas)]
        return [Venda(a, "saiu do grupo das 10 primeiras") for a in saem] + [Compra(a, 0.2, 0.05, self.motivo) for a in entram]


class CacaCampeas(Semanal):
    nome = "Caça-campeãs"
    descricao = "Toda semana, fica com as 5 ações que mais subiram em 6 meses"
    motivo = "entre as que mais subiram em 6 meses"

    def ordenar(self, v):
        alta = {a: v.preco(a) / v.fechamentos(a, 126)[0] for a in cfg.ACOES}
        return sorted(cfg.ACOES, key=lambda a: -alta[a])


class Tranquilo(Semanal):
    nome = "Tranquilo"
    descricao = "Toda semana, fica com as 5 ações que menos balançam"
    motivo = "entre as que menos oscilam"

    def ordenar(self, v):
        balanco = {a: oscilacao(v.fechamentos(a, 60)) for a in cfg.ACOES}
        return sorted(cfg.ACOES, key=lambda a: balanco[a])


class Meteorologista(Continuo):
    nome = "Meteorologista"
    descricao = "Só investe no índice com tempo bom: mercado calmo e em alta"

    def avaliar(self, v):
        f = v.fechamentos("SPY", 50)
        agitacao = oscilacao(f[-21:])
        if v.posicoes:
            fechou = f[-1] < media(f) * 0.995 or agitacao > 0.010
            return [Venda(a, "o tempo fechou: mercado agitado ou em queda") for a in v.posicoes] if fechou else []
        if f[-1] > media(f) and agitacao < 0.009:
            return [Compra(a, 0.5, 0.02, "mercado calmo e em alta") for a in cfg.INDICES]
        return []


class Assalariado(Continuo):
    nome = "Assalariado"
    descricao = "Compra o índice na virada do mês, quando os salários viram investimento"

    @staticmethod
    def dias_uteis_ate_o_fim(dia):
        hoje = date.fromisoformat(dia)
        cursor, quantos = hoje + timedelta(days=1), 0
        while cursor.month == hoje.month:
            quantos += cursor.weekday() < 5
            cursor += timedelta(days=1)
        return quantos

    def avaliar(self, v):
        if v.posicoes:
            return [Venda(a, "passou a virada do mês") for a in v.posicoes] if 5 <= int(v.dia[8:]) <= 20 else []
        if self.dias_uteis_ate_o_fim(v.dia) <= 1:
            return [Compra(a, 0.5, 0.02, "virada do mês chegando") for a in cfg.INDICES]
        return []


class MariaVai(Continuo):
    nome = "Maria vai"
    descricao = "Vai com as outras: compra o que todo mundo está comprando na semana"
    exposicao_maxima = 0.6

    def avaliar(self, v):
        ordens = [Venda(a, "a moda passou: já faz 3 dias") for a, p in v.posicoes.items() if v.instante - p.instante >= 3 * BARRAS_POR_DIA]
        vagas = 2 - len(v.posicoes)
        if vagas <= 0:
            return ordens
        sinais = []
        for a in cfg.ACOES:
            alta = v.preco(a) / v.fechamentos(a, 6)[0] - 1
            if a not in v.posicoes and alta >= 0.04 and v.volume_relativo(a) >= 1.2:
                sinais.append((alta, a))
        return ordens + [Compra(a, 0.3, 0.033, f"subiu {alta:.1%} em 5 dias com volume alto") for alta, a in sorted(sinais, reverse=True)[:vagas]]


class Conselheiro(Continuo):
    nome = "Conselheiro"
    descricao = "Junta 6 opiniões e só compra quando pelo menos 5 concordam"
    exposicao_maxima = 0.8

    def avaliar(self, v):
        indice = v.fechamentos("SPY", 50)
        mercado_bom = indice[-1] > media(indice)
        historico = {a: v.fechamentos(a, 200) for a in cfg.ACOES}
        forca = {a: f[-1] / f[-126] for a, f in historico.items()}
        mais_fortes = set(sorted(cfg.ACOES, key=lambda a: -forca[a])[:10])

        def votos(a):
            f = historico[a]
            return sum([
                mercado_bom,                            # o mercado ajuda
                media(f[-50:]) > media(f),              # tendência longa de alta
                f[-1] > media(f[-20:]),                 # tendência curta de alta
                a in mais_fortes,                       # entre as mais fortes em 6 meses
                v.volume_relativo(a) >= 1.2,            # tem gente comprando
                rsi(f) < 80,                            # não subiu demais nos últimos dias
            ])

        ordens = [Venda(a, "perdeu o apoio da maioria") for a in v.posicoes if votos(a) <= 2]
        vagas = 4 - len(v.posicoes)
        if vagas <= 0:
            return ordens
        sinais = sorted(((n, forca[a], a) for a in cfg.ACOES if a not in v.posicoes and (n := votos(a)) >= 5), reverse=True)
        return ordens + [Compra(a, 0.2, 0.05, f"{n} de 6 opiniões a favor") for n, _, a in sinais[:vagas]]


NOVATOS = [Rompedor, Relampago, Elastico, Madrugador, Paciente, Coruja,
           CacaCampeas, Tranquilo, Meteorologista, Assalariado, MariaVai, Conselheiro]
