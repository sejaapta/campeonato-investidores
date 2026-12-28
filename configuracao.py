"""Todas as regras do simulador ficam aqui. Mude os números e rode de novo."""

# --- Dinheiro (sempre fictício, sempre em centavos de dólar) ---
CAPITAL_INICIAL = 2500          # US$ 25,00
ORDEM_MINIMA = 100              # US$ 1,00

# --- Custos ---
DERRAPAGEM = 0.0005             # 0,05%: você compra um pouco mais caro e vende um pouco mais barato
TAXA_SEC_POR_DOLAR = 20.60 / 1_000_000   # taxa do governo dos EUA, só na venda
TAXA_TAF_POR_ACAO = 0.000195             # taxa da FINRA, só na venda
TETO_TAF = 979                           # em centavos

# --- Limites de risco: valem para todos, e nenhum perfil consegue mudar ---
RISCO_POR_OPERACAO = 0.01       # perde no máximo cerca de 1% se o stop funcionar
PERDA_MAXIMA_DO_DIA = 0.03      # perdeu 3% no dia: não compra mais até o dia seguinte
QUEDA_QUE_CONGELA = 0.20        # caiu 20% do pico: vende tudo e para de vez

# --- Ativos ---
INDICES = ["SPY", "QQQ"]
ACOES = [
    "AAPL", "MSFT", "NVDA", "AMZN", "GOOGL", "META", "TSLA", "AVGO", "AMD", "NFLX",
    "INTC", "ORCL", "CRM", "JPM", "BAC", "V", "UNH", "JNJ", "PFE", "LLY",
    "WMT", "COST", "KO", "PG", "MCD", "NKE", "DIS", "BA", "CAT", "XOM",
]

# --- Comparações com a sorte ---
CONTAS_ALEATORIAS = 200         # operadores que sorteiam tudo
GEMEOS_POR_PERFIL = 1000        # mesmas operações do perfil, com a ação sorteada
