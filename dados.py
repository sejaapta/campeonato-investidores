"""Baixa preços públicos e guarda em arquivos. É o único arquivo que usa a internet."""

import csv
import json
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from pathlib import Path

import configuracao as cfg

PASTA = Path(__file__).parent / "dados"
ENDERECO = "https://query1.finance.yahoo.com/v8/finance/chart/{}?interval={}&range={}&includePrePost=false"
COLUNAS = ["dia", "hora", "abertura", "maxima", "minima", "fechamento", "volume"]
ATIVOS = cfg.INDICES + cfg.ACOES


def hora_de_nova_york(instante):
    """Horário de verão dos EUA: do 2º domingo de março ao 1º domingo de novembro."""
    utc = datetime.fromtimestamp(instante, timezone.utc).replace(tzinfo=None)

    def domingo(mes, qual):
        primeiro = datetime(utc.year, mes, 1)
        return primeiro + timedelta(days=(6 - primeiro.weekday()) % 7 + 7 * (qual - 1))

    verao = domingo(3, 2) + timedelta(hours=7) <= utc < domingo(11, 1) + timedelta(hours=6)
    return utc - timedelta(hours=4 if verao else 5)


# ------------------------------------------------------------ Internet

def _consultar(tarefa):
    """Devolve (ativo, linhas, informações do pregão). Cada linha: (momento, abertura, máxima, mínima, fechamento, volume)."""
    ativo, intervalo, periodo = tarefa
    pedido = urllib.request.Request(ENDERECO.format(ativo, intervalo, periodo), headers={"User-Agent": "Mozilla/5.0"})
    for tentativa in range(3):
        try:
            with urllib.request.urlopen(pedido, timeout=30) as resposta:
                resultado = json.load(resposta)["chart"]["result"][0]
            break
        except Exception:
            if tentativa == 2:
                raise
            time.sleep(2 * (tentativa + 1))
    precos, linhas = resultado["indicators"]["quote"][0], []
    for i, instante in enumerate(resultado.get("timestamp", [])):
        valores = [precos[c][i] for c in ("open", "high", "low", "close")]
        if all(valores):
            a, mx, mn, f = valores
            linhas.append((hora_de_nova_york(instante), a, max(mx, a, f), min(mn, a, f), f, precos["volume"][i] or 0))
    return ativo, linhas, resultado["meta"]


def _consultar_todos(intervalo, periodo):
    with ThreadPoolExecutor(4) as grupo:        # 4 por vez, para não sobrecarregar o site
        return list(grupo.map(_consultar, [(a, intervalo, periodo) for a in ATIVOS]))


# ------------------------------------------------------------ Barras de 5 minutos

def completar(linhas_por_ativo):
    """Deixa todos os ativos com os mesmos horários: {ativo: {(dia, hora): barra}}.

    Quando um ativo não teve negócio em um intervalo de 5 minutos, repete o último preço.
    """
    juntas, contagem = {}, {}
    for ativo, linhas in linhas_por_ativo.items():
        barras = juntas[ativo] = {}
        for momento, a, mx, mn, f, v in linhas:
            minuto = momento.minute - momento.minute % 5
            chave = (momento.strftime("%Y-%m-%d"), f"{momento.hour:02d}:{minuto:02d}")
            b = barras.get(chave)
            barras[chave] = (a, mx, mn, f, v) if b is None else (b[0], max(b[1], mx), min(b[2], mn), f, b[4] + v)
        for chave in barras:
            contagem[chave] = contagem.get(chave, 0) + 1
    # Vale o horário em que pelo menos metade dos ativos negociou.
    horarios = sorted(c for c, n in contagem.items() if n * 2 >= len(juntas))
    completas = {}
    for ativo, barras in juntas.items():
        ultimo = next((barras[c][0] for c in horarios if c in barras), None)
        if ultimo is None and horarios:
            raise ValueError(f"A fonte não trouxe preços de {ativo}")
        completas[ativo] = {}
        for chave in horarios:
            completas[ativo][chave] = barras.get(chave) or (ultimo, ultimo, ultimo, ultimo, 0)
            ultimo = completas[ativo][chave][3]
    return completas


class Pregao:
    """O pregão de hoje, com preços de 5 minutos."""

    def __init__(self, abre, fecha, ultimo_preco, linhas):
        self.abre, self.fecha, self.ultimo_preco, self.linhas = abre, fecha, ultimo_preco, linhas
        self.dia = abre.strftime("%Y-%m-%d")
        self.barras_previstas = int((fecha - abre).total_seconds()) // 300

    def barras(self, ate=None):
        limite = min(ate or self.fecha, self.fecha)
        return completar({a: [x for x in linhas if self.abre <= x[0] < limite] for a, linhas in self.linhas.items()})


def baixar_pregao(periodo="1d"):
    respostas = _consultar_todos("5m", periodo)
    meta = respostas[0][2]
    horario = meta["currentTradingPeriod"]["regular"]
    return Pregao(hora_de_nova_york(horario["start"]), hora_de_nova_york(horario["end"]),
                  hora_de_nova_york(meta["regularMarketTime"]), {a: linhas for a, linhas, _ in respostas})


# ------------------------------------------------------------ Arquivos

def _salvar(nome, linhas):
    provisorio = PASTA / f"{nome}.tmp"
    with open(provisorio, "w", newline="", encoding="utf-8") as arquivo:
        escritor = csv.writer(arquivo)
        escritor.writerow(COLUNAS)
        escritor.writerows(linhas)
    provisorio.replace(PASTA / f"{nome}.csv")


def _dentro_do_pregao(linhas):
    """Tira o registro extra que a fonte coloca no minuto do fechamento (16h, ou 13h em dia curto)."""
    ultimo = {}
    for x in linhas:
        ultimo[x[0].date()] = x[0].strftime("%H:%M")
    return [x for x in linhas if "09:30" <= x[0].strftime("%H:%M") < ("13:00" if ultimo[x[0].date()] <= "13:00" else "16:00")]


def baixar_tudo():
    """Últimos 60 pregões de 5 em 5 minutos (o máximo gratuito) e 5 anos de preços diários."""
    PASTA.mkdir(exist_ok=True)
    cinco = completar({a: _dentro_do_pregao(linhas) for a, linhas, _ in _consultar_todos("5m", "60d")})
    for ativo, barras in cinco.items():
        _salvar(f"{ativo}_5m", [[*chave, *barra] for chave, barra in barras.items()])
    for ativo, linhas, _ in _consultar_todos("1d", "5y"):
        _salvar(f"{ativo}_1d", [[x[0].strftime("%Y-%m-%d"), "", *x[1:]] for x in linhas])
    return len(ATIVOS) * 2


def _ler(ativo, intervalo):
    caminho = PASTA / f"{ativo}_{intervalo}.csv"
    if not caminho.exists():
        raise SystemExit("Faltam os preços. Rode primeiro: python rodar.py baixar")
    with open(caminho, encoding="utf-8") as arquivo:
        linhas = csv.reader(arquivo)
        next(linhas)
        for dia, hora, *numeros in linhas:
            yield dia, hora, tuple(map(float, numeros))


def carregar():
    """Devolve (barras de 5 minutos, fechamentos diários) no formato usado pelo Mercado."""
    barras = {a: {(dia, hora): b for dia, hora, b in _ler(a, "5m")} for a in ATIVOS}
    diarios = {a: [(dia, b[3]) for dia, _, b in _ler(a, "1d")] for a in ATIVOS}
    return barras, diarios


def so_pregoes_encerrados(barras, agora):
    """Tira o dia de hoje enquanto a bolsa não fechou (16h15 em Nova York, com folga)."""
    hoje = agora.strftime("%Y-%m-%d")
    if agora.strftime("%H:%M") >= "16:15":
        return barras
    return {a: {k: b for k, b in linhas.items() if k[0] < hoje} for a, linhas in barras.items()}


def conferir():
    """Procura buracos e preços incoerentes. Devolve uma lista de linhas para mostrar."""
    from mercado import FECHAMENTO, Mercado

    barras, diarios = carregar()
    mercado = Mercado(barras, diarios)
    curtos = [f"{d} ({len(mercado.horarios[d])})" for d in mercado.dias if len(mercado.horarios[d]) < 78]
    anteriores = min(sum(d < mercado.dias[0] for d, _ in diarios[a]) for a in mercado.ativos)
    divergentes = []
    for ativo in mercado.ativos:
        oficial = dict(diarios[ativo])
        for dia in mercado.dias:
            ultimo = mercado.barras[ativo][dia][-1][FECHAMENTO]
            if dia in oficial and abs(ultimo / oficial[dia] - 1) > 0.02:
                divergentes.append(f"{ativo} {dia}: {ultimo:.2f} nos 5 minutos, {oficial[dia]:.2f} no dia")
    return [
        f"{len(mercado.dias)} pregões, de {mercado.dias[0]} a {mercado.dias[-1]}",
        f"{len(curtos)} pregões com menos de 78 barras: {', '.join(curtos)}",
        f"{anteriores} dias de histórico antes do primeiro pregão (precisa de pelo menos 200)",
        f"{len(divergentes)} divergências acima de 2% entre preço de 5 minutos e preço diário",
    ] + divergentes[:20]
