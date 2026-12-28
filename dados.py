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


def hora_de_nova_york(instante):
    """Horário de verão dos EUA: do 2º domingo de março ao 1º domingo de novembro."""
    utc = datetime.fromtimestamp(instante, timezone.utc).replace(tzinfo=None)

    def domingo(mes, qual):
        primeiro = datetime(utc.year, mes, 1)
        return primeiro + timedelta(days=(6 - primeiro.weekday()) % 7 + 7 * (qual - 1))

    verao = domingo(3, 2) + timedelta(hours=7) <= utc < domingo(11, 1) + timedelta(hours=6)
    return utc - timedelta(hours=4 if verao else 5)


def _baixar(ativo, intervalo, periodo):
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
    precos = resultado["indicators"]["quote"][0]
    linhas = []
    for i, instante in enumerate(resultado["timestamp"]):
        valores = [precos[c][i] for c in ("open", "high", "low", "close")]
        if any(v is None or v <= 0 for v in valores):
            continue
        momento = hora_de_nova_york(instante)
        hora = momento.strftime("%H:%M")
        # As barras de uma hora começam às 9h30, 10h30... Outras são sobras do fechamento.
        if intervalo == "60m" and (momento.minute != 30 or not "09:30" <= hora <= "15:30"):
            continue
        a, mx, mn, f = valores
        linhas.append([momento.strftime("%Y-%m-%d"), hora, a, max(mx, a, f), min(mn, a, f), f, precos["volume"][i] or 0])
    return linhas


def _salvar(tarefa):
    ativo, intervalo, periodo = tarefa
    linhas = _baixar(ativo, intervalo, periodo)
    destino = PASTA / f"{ativo}_{intervalo}.csv"
    provisorio = destino.with_suffix(".tmp")
    with open(provisorio, "w", newline="", encoding="utf-8") as arquivo:
        escritor = csv.writer(arquivo)
        escritor.writerow(COLUNAS)
        escritor.writerows(linhas)
    provisorio.replace(destino)
    return f"{ativo} {intervalo}: {len(linhas)} linhas"


def baixar_tudo():
    PASTA.mkdir(exist_ok=True)
    ativos = cfg.INDICES + cfg.ACOES
    tarefas = [(a, "60m", "730d") for a in ativos] + [(a, "1d", "5y") for a in ativos]
    with ThreadPoolExecutor(4) as grupo:        # 4 por vez, para não sobrecarregar o site
        return list(grupo.map(_salvar, tarefas))


def _ler(ativo, intervalo):
    caminho = PASTA / f"{ativo}_{intervalo}.csv"
    if not caminho.exists():
        raise SystemExit("Faltam os preços. Rode primeiro: python rodar.py baixar")
    with open(caminho, encoding="utf-8") as arquivo:
        for linha in csv.DictReader(arquivo):
            yield (linha["dia"], linha["hora"], float(linha["abertura"]), float(linha["maxima"]),
                   float(linha["minima"]), float(linha["fechamento"]), float(linha["volume"]))


class Pregao:
    """O pregão mais recente, com preços de 5 minutos."""

    def __init__(self, abre, fecha, ultimo_preco, linhas):
        self.abre, self.fecha, self.ultimo_preco, self.linhas = abre, fecha, ultimo_preco, linhas
        self.dia = abre.strftime("%Y-%m-%d")
        # Pregão normal: 7 barras (a última tem meia hora). Em dias curtos, a fonte por hora
        # não traz a meia hora final, então ela também fica de fora aqui.
        minutos = int((fecha - abre).total_seconds()) // 60
        self.barras_previstas = 7 if minutos >= 390 else minutos // 60

    def em_horas(self, ate=None):
        """Junta os 5 minutos em barras de uma hora: {ativo: {(dia, hora): barra}}."""
        horas = {}
        for ativo, linhas in self.linhas.items():
            barras = horas[ativo] = {}
            for momento, a, mx, mn, f, v in linhas:
                if not self.abre <= momento < self.fecha or (ate and momento >= ate):
                    continue
                numero = int((momento - self.abre).total_seconds()) // 3600
                if numero >= self.barras_previstas:
                    continue
                inicio = self.abre + timedelta(hours=numero)
                chave = (self.dia, inicio.strftime("%H:%M"))
                b = barras.get(chave)
                barras[chave] = (a, mx, mn, f, v) if b is None else (b[0], max(b[1], mx), min(b[2], mn), f, b[4] + v)
        return horas


def _cinco_minutos(tarefa):
    ativo, periodo = tarefa
    pedido = urllib.request.Request(ENDERECO.format(ativo, "5m", periodo), headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(pedido, timeout=20) as resposta:
        resultado = json.load(resposta)["chart"]["result"][0]
    precos, linhas = resultado["indicators"]["quote"][0], []
    for i, instante in enumerate(resultado.get("timestamp", [])):
        valores = [precos[c][i] for c in ("open", "high", "low", "close")]
        if all(valores):
            a, mx, mn, f = valores
            linhas.append((hora_de_nova_york(instante), a, max(mx, a, f), min(mn, a, f), f, precos["volume"][i] or 0))
    return ativo, linhas, resultado["meta"]


def baixar_pregao(periodo="1d"):
    ativos = cfg.INDICES + cfg.ACOES
    with ThreadPoolExecutor(4) as grupo:
        respostas = list(grupo.map(_cinco_minutos, [(a, periodo) for a in ativos]))
    meta = respostas[0][2]
    horario = meta["currentTradingPeriod"]["regular"]
    return Pregao(hora_de_nova_york(horario["start"]), hora_de_nova_york(horario["end"]),
                  hora_de_nova_york(meta["regularMarketTime"]), {a: linhas for a, linhas, _ in respostas})


def so_pregoes_encerrados(horas, agora):
    """Tira o dia de hoje enquanto a bolsa não fechou (16h15 em Nova York, com folga)."""
    hoje = agora.strftime("%Y-%m-%d")
    if agora.strftime("%H:%M") >= "16:15":
        return horas
    return {a: {k: b for k, b in barras.items() if k[0] < hoje} for a, barras in horas.items()}


def carregar():
    """Devolve (barras por hora, fechamentos diários) no formato usado pelo Mercado."""
    ativos = cfg.INDICES + cfg.ACOES
    horas = {a: {(b[0], b[1]): b[2:] for b in _ler(a, "60m")} for a in ativos}
    diarios = {a: [(b[0], b[5]) for b in _ler(a, "1d")] for a in ativos}
    return horas, diarios


def conferir():
    """Procura buracos e preços incoerentes. Devolve uma lista de linhas para mostrar."""
    from mercado import FECHAMENTO, Mercado

    horas, diarios = carregar()
    mercado = Mercado(horas, diarios)
    curtos = [d for d in mercado.dias if len(mercado.horarios[d]) < 7]
    anteriores = min(sum(d < mercado.dias[0] for d, _ in diarios[a]) for a in mercado.ativos)
    divergentes = []
    for ativo in mercado.ativos:
        oficial = dict(diarios[ativo])
        for dia in mercado.dias:
            ultimo = mercado.barras[ativo][dia][-1][FECHAMENTO]
            if dia in oficial and abs(ultimo / oficial[dia] - 1) > 0.03:
                divergentes.append(f"{ativo} {dia}: {ultimo:.2f} na hora, {oficial[dia]:.2f} no dia")
    return [
        f"{len(mercado.dias)} pregões, de {mercado.dias[0]} a {mercado.dias[-1]}",
        f"{len(curtos)} pregões com menos de 7 horas de dados: {', '.join(curtos)}",
        f"{anteriores} dias de histórico antes do primeiro pregão (precisa de pelo menos 200)",
        f"{len(divergentes)} divergências acima de 3% entre preço por hora e preço diário",
    ] + divergentes[:20]
