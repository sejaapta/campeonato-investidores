"""Uso:  python rodar.py aovivo       acompanha o pregão de verdade enquanto acontece
      python rodar.py ensaio       repete um pregão recente em velocidade rápida
      python rodar.py campeonato   atualiza o placar oficial (baixa os preços novos)
      python rodar.py tudo         baixa, testa e simula os últimos 60 pregões
      python rodar.py baixar | testar | simular"""

import csv
import json
import os
import subprocess  # só para rodar os testes
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

PASTA = Path(__file__).parent
SAIDA = PASTA / "resultados"
_mercado = None


def _preparar():
    global _mercado
    import dados
    from mercado import Mercado
    _mercado = Mercado(*dados.carregar())


def _rodar_perfil(numero):
    from motor import simular
    from perfis import INVESTIDORES, REFERENCIAS
    from perfis_novatos import NOVATOS
    todos = INVESTIDORES + NOVATOS
    from sorte import comparar_com_gemeos
    perfil = (todos + REFERENCIAS)[numero]()
    resultado = simular(_mercado, perfil)
    gemeos = comparar_com_gemeos(_mercado, resultado.operacoes) if numero < len(todos) else None
    livre = simular(_mercado, type(perfil)(), congelar=False)
    return resultado, perfil.descricao, gemeos, livre.curva


def _rodar_aleatorios(sementes):
    from motor import simular
    from perfis import Aleatorio
    return [simular(_mercado, Aleatorio(s)).curva for s in sementes]


def simular_tudo():
    import configuracao as cfg
    from analise import avaliar, resumir, retorno
    from painel import montar
    from perfis import INVESTIDORES, REFERENCIAS
    from perfis_novatos import NOVATOS
    todos = INVESTIDORES + NOVATOS

    processos = max(1, min(4, (os.cpu_count() or 2) - 1))
    total = len(todos) + len(REFERENCIAS)
    lotes = [list(range(i, cfg.CONTAS_ALEATORIAS, 20)) for i in range(20)]
    with ProcessPoolExecutor(processos, initializer=_preparar) as grupo:
        perfis = [grupo.submit(_rodar_perfil, n) for n in range(total)]
        sorteados = [grupo.submit(_rodar_aleatorios, lote) for lote in lotes]
        brutos = [p.result() for p in perfis]
        curvas_aleatorias = sorted((c for s in sorteados for c in s.result()), key=lambda c: c[-1])
    _preparar()

    resumos = [resumir(*b[:3]) for b in brutos]
    for r, b in zip(resumos, brutos):
        r["retorno_sem_trava"] = retorno(b[3])
    spy = resumos[len(todos)]
    retornos = [retorno(c) for c in curvas_aleatorias]
    investidores = [avaliar(r, spy, retornos) for r in resumos[: len(todos)]]

    SAIDA.mkdir(exist_ok=True)
    pacote = {
        "dias": _mercado.dias, "investidores": investidores, "referencias": resumos[len(todos):],
        "curvas": {b[0].nome: [round(v) for v in b[0].curva] for b in brutos},
        "aleatorio": {
            "contas": len(retornos), "mediana": retornos[len(retornos) // 2],
            "pior_5": retornos[len(retornos) // 20], "melhor_5": retornos[-(len(retornos) // 20) - 1],
            "curva_mediana": [round(v) for v in curvas_aleatorias[len(retornos) // 2]],
        },
    }
    (SAIDA / "resumo.json").write_text(json.dumps(pacote, ensure_ascii=False, indent=1), encoding="utf-8")
    colunas = ["perfil"] + list(max((b[0].operacoes for b in brutos), key=len)[0])
    with open(SAIDA / "diario.csv", "w", newline="", encoding="utf-8-sig") as arquivo:
        escritor = csv.DictWriter(arquivo, colunas, delimiter=";")
        escritor.writeheader()
        for resultado, *_ in brutos:
            escritor.writerows({"perfil": resultado.nome, **op} for op in resultado.operacoes)
    montar(pacote, SAIDA / "painel.html")
    mostrar(pacote)


def mostrar(p):
    print(f"\n{len(p['dias'])} pregões, de {p['dias'][0]} a {p['dias'][-1]}. Todos começam com US$ 25,00 fictícios.\n")
    print(f"{'Perfil':<24}{'Final US$':>10}{'Retorno':>10}{'Queda máx':>11}{'Operações':>11}{'Sorteio':>9}{'Sem trava':>11}")
    for r in p["investidores"] + p["referencias"]:
        gemeos = "-" if r["gemeos"] is None else f"{r['gemeos']:.0f}%"
        print(f"{r['nome']:<24}{r['saldo_final'] / 100:>10.2f}{r['retorno']:>10.1%}{r['maior_queda']:>11.1%}{r['operacoes']:>11}{gemeos:>9}{r['retorno_sem_trava']:>11.1%}")
    a = p["aleatorio"]
    print(f"{'Aleatório (mediana)':<24}{25 * (1 + a['mediana']):>10.2f}{a['mediana']:>10.1%}")
    aprovados = [r["nome"] for r in p["investidores"] if r["aprovado"]]
    print("\nAprovados em todos os critérios:", ", ".join(aprovados) or "nenhum")
    print("Painel:", SAIDA / "painel.html")


def jogar_campeonato(baixar=True):
    import time
    import campeonato
    import dados
    from escritorio import montar
    from mercado import Mercado

    if baixar:
        print("Baixando preços...")
        dados.baixar_tudo()
    agora = dados.hora_de_nova_york(time.time())
    horas, diarios = dados.carregar()
    pacote = campeonato.atualizar_ligas(Mercado(dados.so_pregoes_encerrados(horas, agora), diarios), agora.date())
    SAIDA.mkdir(exist_ok=True)
    montar(pacote, SAIDA / "campeonato.html")
    for t in pacote["temporadas"]:
        print(f"\n{t['titulo']}, de {t['inicio']} a {t['fim']}: {len(t['dias'])} pregões até agora")
        for frase in t["recado"]:
            print("  " + frase)
        for p in t["investidores"] if t["dias"] else []:
            print(f"  {p['nome']:<14}US$ {p['saldo'] / 100:>6.2f}{p['retorno']:>8.1%}  humor: {p['humor']:<9}semanas vencidas: {p['titulos']}")
        if t["regras_mudaram"]:
            print("  ATENÇÃO: as regras mudaram depois do registro. O resultado desta temporada não vale mais.")
        for m in t["precos_mudaram"]:
            print("  Preço antigo corrigido pela fonte:", m)
    print("\nAbra no navegador:", SAIDA / "campeonato.html")


def testar():
    return subprocess.call([sys.executable, "-m", "unittest", "discover", "-s", str(PASTA / "testes")], cwd=PASTA)


def baixar():
    import dados
    print(f"{len(dados.baixar_tudo())} arquivos baixados.")
    print("\n".join(dados.conferir()))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    comando = sys.argv[1] if len(sys.argv) == 2 else ""
    if comando == "baixar":
        baixar()
    elif comando == "testar":
        sys.exit(testar())
    elif comando in ("nuvem", "nuvem-agora"):       # usado pela tarefa automática do GitHub
        import aovivo
        SAIDA.mkdir(exist_ok=True)
        mudou, espera = aovivo.uma_vez(SAIDA / "campeonato.html", jogar_campeonato, sempre=comando == "nuvem-agora")
        if os.environ.get("GITHUB_OUTPUT"):
            with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as saida:
                saida.write(f"mudou={'sim' if mudou else 'nao'}\nespera={espera}\n")
    elif comando in ("aovivo", "ensaio"):
        import webbrowser
        import aovivo
        SAIDA.mkdir(exist_ok=True)
        try:
            if comando == "aovivo":
                print("Painel:", SAIDA / "campeonato.html", "\nPara parar, aperte Ctrl+C.", flush=True)
                aovivo.acompanhar(SAIDA / "campeonato.html", jogar_campeonato)
            else:
                aovivo.ensaiar(SAIDA / "ensaio.html", ao_comecar=lambda: webbrowser.open((SAIDA / "ensaio.html").as_uri()))
        except KeyboardInterrupt:
            print("\nParado. Nada se perde: o placar recupera o que faltou.")
    elif comando == "campeonato":
        jogar_campeonato()
    elif comando == "simular":
        simular_tudo()
    elif comando == "tudo":
        baixar()
        if testar():
            sys.exit("Os testes falharam. Não confie na simulação até corrigir.")
        simular_tudo()
    else:
        print(__doc__)
