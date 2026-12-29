"""Acompanha o pregão de verdade enquanto ele acontece, com dinheiro fictício.

Os investidores decidem a cada 5 minutos, quando uma barra de preços se completa.
A ordem sai na abertura da barra seguinte. No meio dela, só o stop pode agir.
Depois do fechamento, o placar oficial é recalculado com os preços finais.
"""

import time
from datetime import date, datetime, timedelta, timezone

import campeonato
import dados
import publicar
from escritorio import montar
from mercado import Mercado

INTERVALO = 5 * 60              # segundos entre atualizações
INTERVALO_NUVEM = 10 * 60       # a página do GitHub aceita cerca de 10 publicações por hora
ESPERA_MAXIMA = 2 * 60 * 60     # na nuvem, quem chega até 2 horas antes espera a abertura
FOLGA = timedelta(minutes=1)    # espera o último preço dos 5 minutos chegar antes de decidir


def agora_em_nova_york():
    return dados.hora_de_nova_york(time.time())


def em_brasilia(momento):
    """Converte de Nova York para Brasília (UTC-3)."""
    base = momento.replace(tzinfo=timezone.utc).timestamp()
    for diferenca in (4, 5):
        if dados.hora_de_nova_york(base + diferenca * 3600) == momento:
            return momento + timedelta(hours=diferenca - 3)
    return momento + timedelta(hours=2)


def aparar(horas, inicio, antes_de):
    """Fica só com o necessário: a temporada e alguns dias antes, para comparar volume."""
    corte = (date.fromisoformat(inicio) - timedelta(days=25)).isoformat()
    return {a: {k: b for k, b in barras.items() if corte <= k[0] < antes_de} for a, barras in horas.items()}


def mercado_agora(historico, diarios, pregao, agora):
    hoje = pregao.barras(ate=agora)
    juntos = {a: {**barras, **hoje[a]} for a, barras in historico.items()}
    horarios = sorted(next(iter(hoje.values())))
    if agora >= pregao.fecha + FOLGA or not horarios:
        return Mercado(juntos, diarios)                 # o dia já está completo
    fim_da_barra = datetime.fromisoformat(" ".join(horarios[-1])) + timedelta(minutes=5)
    andamento = (pregao.dia, len(horarios) - 1) if agora < fim_da_barra + FOLGA else None
    return Mercado(juntos, diarios, {pregao.dia: max(pregao.barras_previstas, len(horarios) + 1)}, andamento)


def acontecimentos(tabela, pregao, horarios):
    """Tudo o que os investidores fizeram hoje, do mais recente para o mais antigo."""
    def hora(barra, quando="abertura"):
        if quando == "fechamento":
            return em_brasilia(pregao.fecha)
        return em_brasilia(datetime.fromisoformat(f"{pregao.dia} {horarios[barra]}"))

    lista = []
    for p in tabela["investidores"]:
        compras = [(o["ativo"], o["barra_compra"], o["custo"], o["motivo_compra"]) for o in p["operacoes"] if o["dia_compra"] == pregao.dia]
        compras += [(a["ativo"], a["barra"], a["custo"], a["motivo"]) for a in p["abertas"] if a["desde"] == pregao.dia]
        for ativo, barra, custo, motivo in compras:
            lista.append({"ordem": (barra, 0), "hora": hora(barra).strftime("%H:%M"), "quem": p["nome"], "tipo": "comprou",
                          "ativo": ativo, "valor": custo, "motivo": motivo})
        for o in p["operacoes"]:
            if o["dia_venda"] == pregao.dia:
                lista.append({"ordem": (o["barra_venda"], {"abertura": 0, "stop": 1, "fechamento": 2}[o["quando_venda"]]),
                              "hora": hora(o["barra_venda"], o["quando_venda"]).strftime("%H:%M"), "quem": p["nome"],
                              "tipo": "vendeu", "ativo": o["ativo"], "lucro": o["lucro"], "motivo": o["motivo_venda"]})
    lista.sort(key=lambda e: e.pop("ordem"), reverse=True)
    return lista


def quadro(tabela, pregao, agora, recarregar, mercado):
    """Informações do pregão que o painel mostra."""
    return {"estado": "aberto" if agora < pregao.fecha else "encerrado", "dia": pregao.dia,
            "preco_de": em_brasilia(min(pregao.ultimo_preco, agora)).strftime("%H:%M"),
            "fecha": em_brasilia(pregao.fecha).strftime("%H:%M"), "recarregar": recarregar,
            "acontecimentos": acontecimentos(tabela, pregao, mercado.horarios[pregao.dia]) if pregao.dia in tabela["dias"] else []}


def proxima_abertura(agora):
    abre = agora.replace(hour=9, minute=30, second=0, microsecond=0)
    if agora >= abre:
        abre += timedelta(days=1)
    while abre.weekday() >= 5:
        abre += timedelta(days=1)
    return abre


def fotografar(destino, horas, diarios, pregao, agora, treinos=None, recarregar=60):
    """Calcula o placar deste instante, em todas as ligas, e desenha o painel."""
    hoje, ultimo = pregao.dia, max(k[0] for k in horas["SPY"] if k[0] < pregao.dia)
    inicios = [campeonato.abrir_registro(agora.date(), ultimo, liga.registro, liga.arquivos)["temporadas"][-1]["inicio"]
               for liga in campeonato.LIGAS]
    if treinos is None:     # temporadas antigas e treinos não mudam durante o dia
        completo = Mercado({a: {k: b for k, b in v.items() if k[0] < hoje} for a, v in horas.items()}, diarios)
        treinos = [campeonato.atualizar(completo, agora.date(), ao_vivo=True, liga=liga)["temporadas"][1:]
                   for liga in campeonato.LIGAS]
    mercado = mercado_agora(aparar(horas, min(*inicios, hoje), hoje), diarios, pregao, agora)
    pacotes = []
    for liga, treino in zip(campeonato.LIGAS, treinos):
        tabela = campeonato.atualizar(mercado, agora.date(), ao_vivo=True, treino=dict(treino[-1]), liga=liga)["temporadas"][0]
        if tabela["dias"]:
            tabela["ao_vivo"] = quadro(tabela, pregao, agora, recarregar, mercado)
        pacotes.append({"temporadas": [tabela] + treino})
    montar(campeonato.juntar(pacotes), destino)
    return [p["temporadas"][0] for p in pacotes], treinos


def uma_vez(destino, oficial, sempre=False):
    """Para a nuvem: atualiza uma vez. Devolve (o painel mudou?, segundos até a próxima visita).

    Zero segundos quer dizer que o trabalho do dia acabou.
    Erros aparecem de propósito: a tarefa tenta de novo e, se não passar, o GitHub avisa por e-mail.
    """
    agora = agora_em_nova_york()
    antes = agora.weekday() < 5 and agora.strftime("%H:%M") < "09:31"
    falta = (proxima_abertura(agora) + timedelta(seconds=90) - agora).total_seconds() if antes else 0
    espera = int(falta) + 1 if 0 < falta <= ESPERA_MAXIMA else 0
    if not sempre and (antes or agora.weekday() >= 5):
        print("Bolsa fechada: " + ("espero a abertura." if espera else "nada a fazer."), flush=True)
        return False, espera
    dados.baixar_tudo()
    pregao = dados.baixar_pregao()
    agora = agora_em_nova_york()
    hoje = agora.strftime("%Y-%m-%d")
    if pregao.dia == hoje and pregao.abre < agora < pregao.fecha + timedelta(minutes=15):
        horas, diarios = dados.carregar()
        for tabela in fotografar(destino, horas, diarios, pregao, agora, recarregar=300)[0]:
            resumir(tabela)
        return True, INTERVALO_NUVEM
    if not antes and agora.weekday() < 5 and pregao.dia != hoje and agora.strftime("%H:%M") < "09:50":
        print("A fonte ainda não mostra o pregão de hoje.", flush=True)
        return False, 60
    oficial(baixar=False)
    return True, espera


def acompanhar(destino, oficial):
    """Fica ligado até você apertar Ctrl+C. oficial() recalcula o placar depois do fechamento."""
    horas = diarios = treinos = None
    preparado_para = encerrado = None
    while True:
        agora = agora_em_nova_york()
        hoje = agora.strftime("%Y-%m-%d")
        fechado = agora.weekday() >= 5 or agora.strftime("%H:%M") < "09:31" or encerrado == hoje
        if fechado:
            abre = proxima_abertura(agora)
            quando = em_brasilia(abre)
            print(f"Bolsa fechada. Abre em {quando:%d/%m às %H:%M} de Brasília. Pode deixar ligado.", flush=True)
            while agora_em_nova_york() < abre + timedelta(seconds=90):     # em pedaços, caso o PC durma
                time.sleep(60)
            continue
        try:
            if preparado_para != hoje:
                print("Preparando o histórico...", flush=True)
                dados.baixar_tudo()
                horas, diarios = dados.carregar()
                preparado_para, treinos = hoje, None
            pregao = dados.baixar_pregao()
            agora = agora_em_nova_york()
            if pregao.dia != hoje:
                if agora.strftime("%H:%M") >= "09:50":
                    print("Hoje não tem pregão (feriado).", flush=True)
                    encerrado = hoje
                else:
                    time.sleep(60)
                continue
            if agora >= pregao.fecha + timedelta(minutes=15):
                print("Pregão encerrado. Calculando o placar oficial...", flush=True)
                oficial()
                publicar.enviar(destino, agora=True)
                encerrado = hoje
                continue
            tabelas, treinos = fotografar(destino, horas, diarios, pregao, agora, treinos)
            for tabela in tabelas:
                resumir(tabela)
            publicar.enviar(destino)
        except KeyboardInterrupt:
            raise
        except Exception as erro:      # internet caiu ou a fonte falhou: tenta de novo, sem perder nada
            print(f"Não consegui atualizar agora ({type(erro).__name__}). Tento de novo em 1 minuto.", flush=True)
            time.sleep(60)
            continue
        time.sleep(INTERVALO)


def resumir(tabela):
    vivo = tabela.get("ao_vivo")
    if not vivo:
        print(f"{tabela['titulo']}: começa em {tabela['inicio']}", flush=True)
        return
    lider = tabela["investidores"][0]
    comprados = sum(bool(p.get("abertas")) for p in tabela["investidores"])
    print(f"{tabela['titulo']}, {vivo['preco_de']} de Brasília | líder: {lider['nome']} (US$ {lider['saldo'] / 100:.2f}) | "
          f"{comprados} investidores com ações | {len(vivo['acontecimentos'])} compras e vendas hoje", flush=True)


def ensaiar(destino, passo=15, pausa=2.0, dia=None, ao_comecar=None):
    """Repete um pregão recente em velocidade rápida, como se fosse ao vivo."""
    recente = dados.baixar_pregao("5d")
    dias = sorted({linha[0].strftime("%Y-%m-%d") for linha in recente.linhas["SPY"]})
    completos = [d for d in dias if sum(l[0].strftime("%Y-%m-%d") == d for l in recente.linhas["SPY"]) >= 78]
    dia = dia or completos[-1]
    abre = datetime.fromisoformat(dia + " 09:30")
    pregao = dados.Pregao(abre, abre + timedelta(minutes=390), abre, recente.linhas)
    inicio = (date.fromisoformat(dia) - timedelta(days=date.fromisoformat(dia).weekday() + 14)).isoformat()
    fim = campeonato.fim_da_temporada(date.fromisoformat(inicio)).isoformat()
    horas, diarios = dados.carregar()
    horas = aparar(horas, inicio, dia)
    agora, limite = abre + timedelta(minutes=5), pregao.fecha + timedelta(minutes=5)
    tabelas = []
    while True:
        pregao.ultimo_preco = agora
        mercado = mercado_agora(horas, diarios, pregao, agora)
        tabela = campeonato.jogar(mercado, inicio, fim)
        acabou = agora >= limite
        tabela |= {"titulo": "Ensaio", "treino": False, "ensaio": True, "recado": campeonato.recado(tabela),
                   "regras_mudaram": False, "precos_mudaram": [], "ao_vivo": quadro(tabela, pregao, agora, 0 if acabou else 3, mercado)}
        montar({"temporadas": [tabela]}, destino)
        resumir(tabela)
        if ao_comecar and not tabelas:
            ao_comecar()
        tabelas.append(tabela)
        if acabou:
            return tabelas
        agora = min(agora + timedelta(minutes=passo), limite)
        time.sleep(pausa)
