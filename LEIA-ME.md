# Simulador de investidores

Compara 8 tipos de investidor em ações dos EUA, cada um com **US$ 25 fictícios**. Não tem ligação com corretora, não pede senha nem chave e não consegue enviar ordens.

## O campeonato

```
python rodar.py campeonato
```

Baixa os preços novos, atualiza o placar e gera `resultados/campeonato.html`, o escritório com os 8 investidores.

- A temporada tem 12 semanas. A primeira vai de 28/12/2026 a 19/03/2027.
- **Não precisa rodar todo dia.** Como as regras são fixas, o programa recupera os pregões perdidos. Uma vez por semana, no fim de semana, já basta.
- O humor só reduz o risco: em alerta, arrisca metade; de descanso, não compra.
- O arquivo `campeonato.json` guarda a data de início, a impressão digital das regras e as semanas encerradas. Não apague nem edite. Se você mudar uma regra no meio, o painel avisa que a temporada não vale mais.
- A aba "Pré-temporada" usa preços passados. É só treino.

## O pregão ao vivo

```
python rodar.py aovivo
```

Acompanha a bolsa dos EUA enquanto ela funciona e atualiza `resultados/campeonato.html` a cada 5 minutos. O painel recarrega sozinho.

- Pode ligar a qualquer hora: ele espera o pregão abrir, às 11h30 de Brasília (10h30 no horário de verão dos EUA, a partir de 14/03/2027).
- Os investidores decidem no fim de cada hora. No meio da hora só acontecem compras e vendas já decididas e o stop.
- Depois do fechamento, ele calcula o placar oficial e espera o dia seguinte.
- O computador precisa ficar ligado e sem dormir. Se desligar, nada se perde: o placar recupera os dias que faltaram.
- Para parar, aperte Ctrl+C.

Para ver como funciona fora do horário, `python rodar.py ensaio` repete um pregão recente em cerca de 2 minutos.

## A página no celular

Com o modo ao vivo ligado, o computador envia o painel para a página do projeto no GitHub a cada 10 minutos, e de novo depois do fechamento. A página recarrega sozinha. Ela é pública: não coloque nada pessoal no painel.

## Como usar

Precisa apenas do Python 3.10 ou mais novo. Não há nada para instalar. Dentro desta pasta:

| Comando | O que faz |
| --- | --- |
| `python rodar.py tudo` | Baixa os preços, testa as contas e simula |
| `python rodar.py baixar` | Só atualiza os preços |
| `python rodar.py testar` | Só confere se as contas estão certas |
| `python rodar.py simular` | Só roda os perfis com os preços já baixados |

Os resultados ficam na pasta `resultados`:

- `painel.html`: gráficos e tabelas. Abra no navegador.
- `diario.csv`: todas as operações, com o motivo de cada uma. Abra no Excel. Valores em centavos de dólar.
- `resumo.json`: os números usados no painel.

## Onde mexer

| Arquivo | Para que serve |
| --- | --- |
| `configuracao.py` | Capital, custos, limites de risco e lista de ações. **Comece por aqui** |
| `perfis.py` | As regras de cada investidor |
| `conta.py` | O saldo fictício |
| `motor.py` | Faz o tempo andar e aplica os limites |
| `mercado.py` | Mostra ao perfil só o que já aconteceu |
| `dados.py` | Baixa os preços (único arquivo que usa a internet) |
| `publicar.py` | Envia o painel para a página do celular |
| `aovivo.py` | Acompanha o pregão em andamento |
| `humor.py` | Quando o investidor fica em alerta ou descansa |
| `campeonato.py` e `escritorio.py` | Placar da temporada e desenho do prédio |
| `sorte.py` e `analise.py` | Separam habilidade de sorte e aplicam os critérios |

## Regras que valem para todos

- Decide com a barra que acabou de fechar e executa na abertura da próxima. Não vê o futuro.
- O dinheiro de uma venda só pode ser usado no pregão seguinte, como numa conta à vista nos EUA.
- Arrisca cerca de 1% por operação. Perdeu 3% no dia, não compra mais. Caiu 20% do pico, para de vez.
- Paga 0,05% de piora de preço na compra e na venda, mais as taxas da SEC e da FINRA, arredondadas para cima.

O Preguiçoso é a única exceção: ele não usa stop, porque a ideia dele é não mexer.

## O que o simulador ainda não faz

- **A IA ainda não decide.** Os perfis são regras fixas. O Atencioso, por exemplo, usa volume no lugar de notícias e decide a cada hora, porque só há cerca de 60 dias de preços gratuitos de 30 em 30 minutos.
- Não conta dividendos, a taxa CAT (muito pequena), impostos ou câmbio.
- Usa empresas que são grandes hoje. Isso deixa os resultados melhores do que seriam na vida real.
- Os preços vêm de um serviço não oficial do Yahoo, para uso pessoal, e podem ter falhas.

## Cuidado principal

Se você mudar uma regra depois de ver o resultado e testar nos mesmos dados, vai acabar decorando o passado. Mude, anote e confirme em dados novos.

Projeto educativo. Não é recomendação de investimento.
