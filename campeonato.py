"""Campeonato entre investidores simulados, com dinheiro fictício e preços que ainda não existiam
quando as regras foram escritas.

Cada temporada tem 8 semanas, divididas em 2 turnos de 4. Todos começam com US$ 25.
São 8 porque a fonte gratuita só guarda 60 pregões de preços de 5 minutos.
Como as regras são fixas, dá para atualizar quando quiser: o programa recupera os dias perdidos.
"""

import hashlib
import json
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from statistics import median

import configuracao as cfg
from analise import maior_queda, retorno
from motor import simular
from perfis import INVESTIDORES, Aleatorio, ComprarESegurar
from perfis_novatos import NOVATOS

PASTA = Path(__file__).parent
REGISTRO = PASTA / "campeonato.json"
SEMANAS = 8
GANHO_MINIMO_DA_SEMANA = 0.001       # 0,1%: ganhar 1 centavo não vale título
CRITERIOS = ["Terminou no lucro", "Melhor que o SPY no 1º turno", "Melhor que o SPY no 2º turno",
             "Melhor que 95% dos operadores aleatórios", "Queda máxima menor que 15%"]
ARQUIVOS_DE_REGRAS = ["configuracao.py", "conta.py", "humor.py", "mercado.py", "motor.py", "perfis.py"]


# ------------------------------------------------------------ Registro das temporadas

def impressao_digital(arquivos=ARQUIVOS_DE_REGRAS):
    """Muda se qualquer regra do jogo mudar."""
    resumo = hashlib.sha256()
    for nome in arquivos:
        resumo.update((PASTA / nome).read_bytes().replace(b"\r\n", b"\n"))
    return resumo.hexdigest()[:16]


def _regras_mudaram(temporada, arquivos=ARQUIVOS_DE_REGRAS):
    return temporada["regras"] != impressao_digital(arquivos) or temporada["criterios"] != CRITERIOS


def proximo_dia_util(dia):
    dia += timedelta(days=1)
    while dia.weekday() >= 5:
        dia += timedelta(days=1)
    return dia


def segunda_da_semana(dia):
    return dia - timedelta(days=dia.weekday())


def fim_da_temporada(inicio):
    return segunda_da_semana(inicio) + timedelta(days=SEMANAS * 7 - 3)      # sexta-feira da última semana


def abrir_registro(hoje, ultimo_pregao, caminho=REGISTRO, arquivos=ARQUIVOS_DE_REGRAS):
    """Lê o registro. Cria a próxima temporada quando não há nenhuma em andamento."""
    registro = json.loads(caminho.read_text(encoding="utf-8")) if caminho.exists() else {"temporadas": []}
    temporadas = registro["temporadas"]
    ultima = temporadas[-1] if temporadas else None
    if ultima and hoje.isoformat() < ultima["inicio"] and _regras_mudaram(ultima, arquivos):
        # Ainda não começou, ninguém viu nenhum preço: pode registrar as regras novas.
        ultima |= {"regras": impressao_digital(arquivos), "criterios": CRITERIOS,
                   "registrada_em": datetime.now(timezone.utc).isoformat(timespec="seconds")}
        salvar_registro(registro, caminho)
    if not temporadas or ultimo_pregao >= temporadas[-1]["fim"] or hoje.isoformat() > temporadas[-1]["fim"]:
        # Só começa em um dia que ainda não chegou: assim ninguém conhece os preços.
        inicio = proximo_dia_util(hoje)
        temporadas.append({
            "numero": len(temporadas) + 1, "inicio": inicio.isoformat(), "fim": fim_da_temporada(inicio).isoformat(),
            "registrada_em": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "regras": impressao_digital(arquivos), "criterios": CRITERIOS, "semanas_fechadas": {},
        })
        salvar_registro(registro, caminho)
    return registro


def salvar_registro(registro, caminho=REGISTRO):
    provisorio = caminho.with_suffix(".tmp")
    provisorio.write_text(json.dumps(registro, ensure_ascii=False, indent=1), encoding="utf-8")
    provisorio.replace(caminho)


def conferir_semanas_fechadas(temporada, tabela, hoje):
    """Guarda as semanas encerradas e avisa se o passado mudou (a fonte às vezes corrige preços)."""
    mudancas = []
    for semana in tabela["semanas"]:
        if semana["ate"] >= hoje.isoformat():
            continue
        saldos = {p["nome"]: p["saldos_semanais"][semana["indice"]] for p in tabela["investidores"]}
        guardado = temporada["semanas_fechadas"].setdefault(semana["de"], saldos)
        mudancas += [f"{nome}, semana de {semana['de']}: era {guardado[nome]}, agora {valor}"
                     for nome, valor in saldos.items() if abs(guardado.get(nome, valor) - valor) > 2]
    return mudancas


# ------------------------------------------------------------ Placar

def dividir_em_semanas(dias, inicio):
    semanas, primeira = [], segunda_da_semana(date.fromisoformat(inicio))
    for posicao, dia in enumerate(dias):
        numero = (date.fromisoformat(dia) - primeira).days // 7
        if not semanas or semanas[-1]["numero"] != numero + 1:
            segunda = primeira + timedelta(days=7 * numero)
            semanas.append({"indice": len(semanas), "numero": numero + 1, "de": segunda.isoformat(),
                            "ate": (segunda + timedelta(days=4)).isoformat()})
        semanas[-1]["ultimo"] = posicao
    return semanas


def _semanal(curva, semanas):
    saldos = [round(curva[s["ultimo"]]) for s in semanas]
    anteriores = [cfg.CAPITAL_INICIAL] + saldos[:-1]
    return saldos, [atual / antes - 1 for atual, antes in zip(saldos, anteriores)]


def _turnos(curva, semanas):
    """Retorno na primeira e na segunda metade. Vazio se o turno ainda não começou."""
    ultimo_do_1 = [s["ultimo"] for s in semanas if s["numero"] <= SEMANAS // 2]
    corte = ultimo_do_1[-1] + 1 if ultimo_do_1 else 0
    primeiro = retorno(curva[:corte]) if corte else None
    segundo = retorno(curva[corte:], curva[corte - 1] if corte else None) if curva[corte:] else None
    return [primeiro, segundo]


def _linha(resultado, classe, semanas):
    saldos, retornos = _semanal(resultado.curva, semanas)
    return {
        "nome": resultado.nome, "descricao": classe.descricao, "saldo": round(resultado.curva[-1]),
        "retorno": retorno(resultado.curva), "maior_queda": maior_queda(resultado.curva),
        "humor": resultado.humores[-1] if resultado.humores else "normal", "congelado_em": resultado.congelado_em,
        "curva": [round(v) for v in resultado.curva], "saldos_semanais": saldos, "semanais": retornos,
        "turnos": _turnos(resultado.curva, semanas), "abertas": resultado.abertas, "pendentes": resultado.pendentes,
        "hoje": resultado.curva[-1] / (resultado.curva[-2] if len(resultado.curva) > 1 else cfg.CAPITAL_INICIAL) - 1,
        "taxas": resultado.taxas, "operacoes": resultado.operacoes, "titulos": 0,
    }


def jogar(mercado, inicio, fim, classes=INVESTIDORES):
    """Roda a temporada até o último pregão disponível e monta o placar."""
    def rodar(perfil):
        return simular(mercado, perfil, com_humor=True, inicio=inicio, fim=fim, encerrar=False)

    dias = [d for d in mercado.dias if inicio <= d <= fim]
    base = {"inicio": inicio, "fim": fim, "dias": dias, "semanas_no_total": SEMANAS}
    if not dias:
        return base | {"semanas": [], "sorte": None, "investidores": [
            {"nome": c.nome, "descricao": c.descricao, "saldo": cfg.CAPITAL_INICIAL, "humor": "normal"} for c in classes]}

    semanas = dividir_em_semanas(dias, inicio)
    investidores = [_linha(rodar(c()), c, semanas) for c in classes]
    spy = _linha(rodar(ComprarESegurar()), ComprarESegurar, semanas)
    chave = (inicio, fim)       # as ligas jogam nas mesmas datas: sorteia uma vez só
    memoria = mercado.__dict__.setdefault("_sorteios", {})
    if chave not in memoria:
        memoria[chave] = [retorno(rodar(Aleatorio(s)).curva) for s in range(cfg.CONTAS_ALEATORIAS)]
    sorteados = memoria[chave]

    for s in semanas:
        melhor = max(investidores, key=lambda p: p["semanais"][s["indice"]])
        ganho = melhor["semanais"][s["indice"]]
        s["campeao"] = melhor["nome"] if ganho >= GANHO_MINIMO_DA_SEMANA else None
        s["venceu_spy"] = ganho > spy["semanais"][s["indice"]]
        acabou = s is not semanas[-1] or dias[-1] >= s["ate"]
        if s["campeao"] and acabou:
            melhor["titulos"] += 1
    investidores.sort(key=lambda p: -p["retorno"])
    for p in investidores:
        p["melhor_que_sorteio"] = 100 * sum(r < p["retorno"] for r in sorteados) / len(sorteados)
        p["criterios"] = dict(zip(CRITERIOS, [
            p["retorno"] >= GANHO_MINIMO_DA_SEMANA,
            _maior(p["turnos"][0], spy["turnos"][0]),
            _maior(p["turnos"][1], spy["turnos"][1]),
            p["melhor_que_sorteio"] >= 95,
            p["maior_queda"] < 0.15,
        ]))
    n = len(classes)
    grupos = [max(sorteados[i:i + n]) for i in range(0, len(sorteados) - n + 1, n)]
    return base | {
        "semanas": semanas, "investidores": investidores, "spy": spy,
        "sorte": {"contas": len(sorteados), "mediana": median(sorteados), "melhor_do_grupo": median(grupos)},
    }


def _maior(a, b):
    return None if a is None or b is None else a > b


# ------------------------------------------------------------ Recado do gerente

def _pct(valor):
    if abs(valor) < 0.0005:
        return "0,0%"
    return f"{valor:+.1%}".replace(".", ",").replace("-", "−")


def recado(tabela):
    if not tabela["dias"]:
        return ["A equipe está pronta, cada um com US$ 25 fictícios. O placar abre depois do primeiro pregão."]
    lider, lanterna, spy = tabela["investidores"][0], tabela["investidores"][-1], tabela["spy"]
    frases = [f"{lider['nome']} lidera com {_pct(lider['retorno'])}. No mesmo período, comprar o índice e não mexer deu {_pct(spy['retorno'])}."]
    acima = sum(p["retorno"] > spy["retorno"] for p in tabela["investidores"])
    no_lucro = sum(p["retorno"] >= GANHO_MINIMO_DA_SEMANA for p in tabela["investidores"])
    frases.append(f"Dos {len(tabela['investidores'])}, {no_lucro or 'nenhum'} {'estão' if no_lucro > 1 else 'está'} no lucro "
                  f"e {acima or 'nenhum'} {'estão' if acima > 1 else 'está'} melhor que o índice.")
    sorte, quantos = tabela["sorte"]["melhor_do_grupo"], len(tabela["investidores"])
    if lider["retorno"] > sorte:
        frases.append(f"O melhor entre {quantos} operadores que só sorteiam costuma chegar a {_pct(sorte)}. O líder passou disso, o que é um bom sinal, mas ainda não é prova.")
    else:
        frases.append(f"O melhor entre {quantos} operadores que só sorteiam costuma chegar a {_pct(sorte)}. O líder não passou disso: pode ser só sorte.")
    for estado, texto in (("fora", "fora da temporada, por ter caído 20%"), ("descanso", "de descanso, depois de 3 perdas seguidas"),
                          ("alerta", "em alerta, com metade do risco")):
        nomes = [p["nome"] for p in tabela["investidores"] if p["humor"] == estado]
        if nomes:
            frases.append(f"{_lista(nomes)}: {texto}.")
    frases.append(f"{lanterna['nome']} está em último, com {_pct(lanterna['retorno'])}.")
    return frases


def _lista(nomes):
    return nomes[0] if len(nomes) == 1 else ", ".join(nomes[:-1]) + " e " + nomes[-1]


# ------------------------------------------------------------ Atualização completa

def atualizar(mercado, hoje, ao_vivo=False, treino=None, liga=None):
    """Monta as tabelas de uma liga: temporada atual, antigas e treino.

    ao_vivo=True mostra o pregão em andamento, sem gravar nada como oficial.
    """
    liga = liga or VETERANOS
    encerrados = [d for d in mercado.dias if not ao_vivo or d < hoje.isoformat()]
    registro = abrir_registro(hoje, encerrados[-1], liga.registro, liga.arquivos)
    atual = registro["temporadas"][-1]
    tabela = jogar(mercado, atual["inicio"], atual["fim"], liga.investidores)
    mudancas = []
    if tabela["dias"] and not ao_vivo:
        mudancas = conferir_semanas_fechadas(atual, tabela, hoje)
        salvar_registro(registro, liga.registro)

    # Treino: as 8 semanas anteriores à 1ª temporada. São preços passados e não valem título.
    primeira = date.fromisoformat(registro["temporadas"][0]["inicio"])
    segunda = segunda_da_semana(primeira)
    treino = treino or jogar(mercado, (segunda - timedelta(days=SEMANAS * 7)).isoformat(),
                             (primeira - timedelta(days=1)).isoformat(), liga.investidores)

    tabela |= {"titulo": liga.titulo(atual["numero"]), "treino": False, "recado": recado(tabela),
               "regras_mudaram": _regras_mudaram(atual, liga.arquivos), "precos_mudaram": mudancas,
               "registrada_em": atual["registrada_em"]}
    treino |= {"titulo": liga.titulo_do_treino, "treino": True, "recado": recado(treino), "regras_mudaram": False, "precos_mudaram": []}
    antigas = []
    for t in registro["temporadas"][:-1]:
        velha = jogar(mercado, t["inicio"], t["fim"], liga.investidores)
        antigas.append(velha | {"titulo": liga.titulo(t["numero"]), "treino": False, "recado": recado(velha),
                                "regras_mudaram": _regras_mudaram(t, liga.arquivos), "precos_mudaram": []})
    return {"temporadas": [tabela] + antigas[::-1] + [treino]}


def juntar(pacotes):
    """Temporadas atuais primeiro, depois as antigas e, por fim, os treinos."""
    return {"temporadas": [p["temporadas"][0] for p in pacotes]
            + [t for p in pacotes for t in p["temporadas"][1:-1]] + [p["temporadas"][-1] for p in pacotes]}


def atualizar_ligas(mercado, hoje):
    return juntar([atualizar(mercado, hoje, liga=liga) for liga in LIGAS])


# ------------------------------------------------------------ Ligas

@dataclass(frozen=True)
class Liga:
    nome: str
    titulo_do_treino: str
    registro: Path
    investidores: tuple
    arquivos: tuple

    def titulo(self, numero):
        return f"{self.nome} {numero}"


VETERANOS = Liga("Temporada", "Pré-temporada", REGISTRO, tuple(INVESTIDORES), tuple(ARQUIVOS_DE_REGRAS))
LIGA_NOVATOS = Liga("Novatos", "Treino dos novatos", PASTA / "campeonato_novatos.json", tuple(NOVATOS),
                    (*ARQUIVOS_DE_REGRAS, "perfis_novatos.py"))
LIGAS = [VETERANOS, LIGA_NOVATOS]
