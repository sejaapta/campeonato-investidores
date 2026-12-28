"""Acompanha o pregão de verdade enquanto ele acontece, com dinheiro fictício.

As decisões continuam sendo tomadas no fim de cada hora. No meio da hora, só podem
acontecer a compra ou venda já decidida (na abertura da hora) e o stop.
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
FOLGA = timedelta(minutes=2)    # espera o último preço da hora chegar antes de decidir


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


def mercado_agora(horas, diarios, pregao, agora):
    hoje = pregao.em_horas(ate=agora)
    juntos = {a: {**barras, **hoje[a]} for a, barras in horas.items()}
    inicios = sorted(set.intersection(*(set(b) for b in hoje.values())))
    andamento = None
    if inicios:
        numero = len(inicios) - 1
        fim_da_hora = min(pregao.abre + timedelta(hours=numero + 1), pregao.fecha)
        if agora < fim_da_hora + FOLGA:
            andamento = (pregao.dia, numero)
    return Mercado(juntos, diarios, {pregao.dia: pregao.barras_previstas}, andamento)


def acontecimentos(tabela, pregao):
    """Tudo o que os investidores fizeram hoje, do mais recente para o mais antigo."""
    def hora(barra, quando="abertura"):
        inicio = pregao.abre + timedelta(hours=barra)
        return em_brasilia(min(inicio + timedelta(hours=1), pregao.fecha) if quando == "fechamento" else inicio)

    lista = []
    for p in tabela["investidores"]:
        compras = [(o["ativo"], o["barra_compra"], o["custo"], o["motivo_compra"]) for o in p["operacoes"] if o["dia_compra"] == pregao.dia]
        compras += [(a["ativo"], a["barra"], a["custo"], a["motivo"]) for a in p["abertas"] if a["desde"] == pregao.dia]
        for ativo, barra, custo, motivo in compras:
            lista.append({"ordem": (barra, 0), "hora": hora(barra).strftime("%H:%M"), "quem": p["nome"], "tipo": "comprou",
                          "ativo": ativo, "valor": custo, "motivo": motivo})
        for o in p["operacoes"]:
            if o["dia_venda"] == pregao.dia:
                momento = hora(o["barra_venda"], o["quando_venda"]).strftime("%H:%M")
                lista.append({"ordem": (o["barra_venda"], {"abertura": 0, "stop": 1, "fechamento": 2}[o["quando_venda"]]),
                              "hora": ("depois das " if o["quando_venda"] == "stop" else "") + momento, "quem": p["nome"],
                              "tipo": "vendeu", "ativo": o["ativo"], "lucro": o["lucro"], "motivo": o["motivo_venda"]})
    lista.sort(key=lambda e: e.pop("ordem"), reverse=True)
    return lista


def quadro(tabela, pregao, agora, recarregar):
    """Informações do pregão que o painel mostra."""
    return {"estado": "aberto" if agora < pregao.fecha else "encerrado", "dia": pregao.dia,
            "preco_de": em_brasilia(min(pregao.ultimo_preco, agora)).strftime("%H:%M"),
            "fecha": em_brasilia(pregao.fecha).strftime("%H:%M"), "recarregar": recarregar,
            "acontecimentos": acontecimentos(tabela, pregao) if pregao.dia in tabela["dias"] else []}


def proxima_abertura(agora):
    abre = agora.replace(hour=9, minute=30, second=0, microsecond=0)
    if agora >= abre:
        abre += timedelta(days=1)
    while abre.weekday() >= 5:
        abre += timedelta(days=1)
    return abre


def fotografar(destino, horas, diarios, pregao, agora, treino=None, recarregar=60):
    """Calcula o placar deste instante e desenha o painel."""
    hoje = pregao.dia
    registro = campeonato.abrir_registro(agora.date(), max(k[0] for k in horas["SPY"] if k[0] < hoje))
    inicio = min(registro["temporadas"][-1]["inicio"], hoje)
    if treino is None:
        completo = Mercado({a: {k: b for k, b in v.items() if k[0] < hoje} for a, v in horas.items()}, diarios)
        treino = campeonato.atualizar(completo, agora.date(), ao_vivo=True)["temporadas"][1:]
    mercado = mercado_agora(aparar(horas, inicio, hoje), diarios, pregao, agora)
    tabela = campeonato.atualizar(mercado, agora.date(), ao_vivo=True, treino=dict(treino[-1]))["temporadas"][0]
    tabela["ao_vivo"] = quadro(tabela, pregao, agora, recarregar)
    montar({"temporadas": [tabela] + treino}, destino)
    return tabela, treino


def uma_vez(destino, oficial, sempre=False):
    """Para a nuvem: atualiza uma vez e termina. Devolve True se o painel mudou.

    Erros aparecem de propósito: a tarefa falha e o GitHub avisa por e-mail.
    """
    agora = agora_em_nova_york()
    if not sempre and (agora.weekday() >= 5 or agora.strftime("%H:%M") < "09:31"):
        print("Bolsa fechada: nada a fazer.")
        return False
    dados.baixar_tudo()
    pregao = dados.baixar_pregao()
    agora = agora_em_nova_york()
    if pregao.dia == agora.strftime("%Y-%m-%d") and pregao.abre < agora < pregao.fecha + timedelta(minutes=15):
        horas, diarios = dados.carregar()
        resumir(fotografar(destino, horas, diarios, pregao, agora, recarregar=300)[0])
    else:
        oficial(baixar=False)
    return True


def acompanhar(destino, oficial):
    """Fica ligado até você apertar Ctrl+C. oficial() recalcula o placar depois do fechamento."""
    horas = diarios = treino = None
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
                preparado_para, treino = hoje, None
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
            tabela, treino = fotografar(destino, horas, diarios, pregao, agora, treino)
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
    vivo = tabela["ao_vivo"]
    lider = tabela["investidores"][0]
    comprados = sum(bool(p.get("abertas")) for p in tabela["investidores"])
    print(f"{vivo['preco_de']} de Brasília | líder: {lider['nome']} (US$ {lider['saldo'] / 100:.2f}) | "
          f"{comprados} investidores com ações | {len(vivo['acontecimentos'])} compras e vendas hoje", flush=True)


def ensaiar(destino, passo=15, pausa=2.0, dia=None, ao_comecar=None):
    """Repete um pregão recente em velocidade rápida, como se fosse ao vivo."""
    recente = dados.baixar_pregao("5d")
    dias = sorted({linha[0].strftime("%Y-%m-%d") for linha in recente.linhas["SPY"]})
    completos = [d for d in dias if sum(l[0].strftime("%Y-%m-%d") == d for l in recente.linhas["SPY"]) >= 78]
    dia = dia or completos[-1]
    abre = datetime.fromisoformat(dia + " 09:30")
    pregao = dados.Pregao(abre, abre + timedelta(minutes=390), abre, recente.linhas)
    inicio = (date.fromisoformat(dia) - timedelta(days=date.fromisoformat(dia).weekday() + 21)).isoformat()
    fim = campeonato.fim_da_temporada(date.fromisoformat(inicio)).isoformat()
    horas, diarios = dados.carregar()
    horas = aparar(horas, inicio, dia)
    agora, limite = abre + timedelta(minutes=5), pregao.fecha + timedelta(minutes=5)
    tabelas = []
    while True:
        pregao.ultimo_preco = agora
        tabela = campeonato.jogar(mercado_agora(horas, diarios, pregao, agora), inicio, fim)
        acabou = agora >= limite
        tabela |= {"titulo": "Ensaio", "treino": False, "ensaio": True, "recado": campeonato.recado(tabela),
                   "regras_mudaram": False, "precos_mudaram": [], "ao_vivo": quadro(tabela, pregao, agora, 0 if acabou else 3)}
        montar({"temporadas": [tabela]}, destino)
        resumir(tabela)
        if ao_comecar and not tabelas:
            ao_comecar()
        tabelas.append(tabela)
        if acabou:
            return tabelas
        agora = min(agora + timedelta(minutes=passo), limite)
        time.sleep(pausa)
