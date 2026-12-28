"""O humor do investidor. Ele só pode REDUZIR o risco, nunca aumentar.

Aumentar a aposta depois de ganhar parece esperto, mas uma fase boa pode ser só sorte.
"""

QUEDA_QUE_PREOCUPA = 0.05       # 5% abaixo do pico: entra em alerta


class Humor:
    def __init__(self):
        self.perdas_seguidas = 0
        self.descansa_ate = -1      # número do pregão

    def registrar_venda(self, lucro, pregao):
        if lucro > 0:
            self.perdas_seguidas = 0
        elif lucro < 0:
            self.perdas_seguidas += 1
        if self.perdas_seguidas >= 3:
            self.descansa_ate = pregao + 1      # para hoje e no próximo pregão
            self.perdas_seguidas = 2            # e volta em alerta

    def estado(self, patrimonio, pico, pregao):
        if pregao <= self.descansa_ate:
            return "descanso"
        if self.perdas_seguidas >= 2 or patrimonio <= pico * (1 - QUEDA_QUE_PREOCUPA):
            return "alerta"
        return "normal"

    def fator(self, patrimonio, pico, pregao):
        return {"normal": 1.0, "alerta": 0.5, "descanso": 0.0}[self.estado(patrimonio, pico, pregao)]
