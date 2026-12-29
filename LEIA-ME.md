# Campeonato de investidores

20 investidores simulados disputam com ações dos EUA, cada um com **US$ 25 fictícios**. Não há ligação com corretora, senha nem chave, e o programa não consegue enviar ordens.

**Painel:** https://sejaapta.github.io/campeonato-investidores/

## Como funciona

- **Duas ligas:** os 8 originais (Temporada) e os 12 novatos (Novatos).
- **Todos olham o mercado a cada 5 minutos.** A ordem sai na abertura dos 5 minutos seguintes. Ninguém vê o futuro.
- **A temporada tem 8 semanas.** A primeira vai de 29/12/2026 a 19/02/2027.
- **As regras são fixas.** Nenhuma IA decide operações, e rodar o campeonato não gasta tokens.

A 1ª versão, com decisões de hora em hora, foi cancelada no fim do primeiro dia. Ela está guardada em `campeonato.json` e na marca `versao-por-hora` do Git.

## Na nuvem

Uma tarefa do GitHub (`.github/workflows/campeonato.yml`) fica ligada durante todo o pregão e atualiza a página a cada 10 minutos. O GitHub costuma atrasar horas para começar uma tarefa agendada. Por isso há uma tentativa por hora desde a madrugada: a que chega até 2 horas antes espera a abertura, e as outras percebem que já há uma ligada e terminam. Se tudo atrasar, só a página atrasa: a próxima atualização recupera o que aconteceu, com os horários e preços certos.

Se a página parar durante o pregão, abra a aba **Actions**, escolha **Campeonato** e clique em **Run workflow**.

## No computador (opcional)

Precisa do Python 3.10 ou mais novo. Não há nada para instalar.

| Comando | O que faz |
| --- | --- |
| `python rodar.py aovivo` | Acompanha o pregão, atualizando a cada 5 minutos |
| `python rodar.py ensaio` | Repete um pregão recente em velocidade rápida |
| `python rodar.py campeonato` | Atualiza o placar oficial |
| `python rodar.py tudo` | Baixa os preços, testa as contas e simula os últimos 60 pregões |
| `python rodar.py testar` | Só confere se as contas estão certas |

## Regras que valem para todos

- O dinheiro de uma venda só pode ser usado no pregão seguinte, como numa conta à vista nos EUA.
- Cada operação arrisca cerca de 1%. Quem perde 3% no dia não compra mais até o dia seguinte. Quem cai 20% sai da temporada.
- Há um custo de 0,05% na compra e na venda, mais as taxas da SEC e da FINRA, arredondadas para cima.
- O humor só reduz o risco: em alerta, arrisca metade; de descanso, não compra.

O Preguiçoso é a única exceção: não usa stop, porque a ideia dele é não mexer.

## Onde mexer

| Arquivo | Para que serve |
| --- | --- |
| `configuracao.py` | Capital, custos, limites de risco e lista de ações |
| `perfis.py` e `perfis_novatos.py` | As regras de cada investidor |
| `conta.py`, `motor.py`, `mercado.py`, `humor.py` | Saldo, passagem do tempo, preços e humor |
| `campeonato.py` e `escritorio.py` | Placar e desenho do prédio |
| `aovivo.py`, `dados.py` e `publicar.py` | Pregão ao vivo, preços e página |

**Mudar uma regra no meio da temporada invalida o resultado**, e o painel avisa. Cada liga tem o próprio registro: mexer em um novato não afeta os originais.

## Da temporada à nossa própria IA

Decidido em 28/12/2026: a IA só entra depois da 1ª temporada, e o ciclo se repete.

1. **Jogar:** os 20 disputam a temporada com regras fixas, sem mudanças no meio.
2. **Aprender:** ver o que funcionou, em que tipo de mercado, quanto os custos pesaram e o que os piores fizeram de errado. Lucro sozinho não basta: vale quem também passou nos critérios.
3. **Montar a IA** com base nisso. Ela confere o mercado a cada 5 minutos, e "não fazer nada" é a resposta normal.
4. **Provar:** nova temporada, com preços novos, da IA contra os originais. Os preços usados para aprender não servem de prova, porque ela já conheceria as respostas.
5. **Refinar e repetir.** Cada versão nova disputa contra a anterior e contra comprar e segurar o S&P 500. Se não vencer, fica a versão antiga.

Tudo continua com dinheiro fictício.

## Limites

- Com 20 participantes, algum vai parecer ótimo só por sorte. Por isso há critérios além do lucro.
- As ações são de empresas grandes hoje, o que melhora os resultados em relação à vida real.
- Dividendos, impostos, câmbio e a taxa CAT não entram na conta.
- Os preços vêm do Yahoo, para uso pessoal, e podem ter falhas. Por isso não são publicados aqui.

Projeto educativo. Não é recomendação de investimento.
