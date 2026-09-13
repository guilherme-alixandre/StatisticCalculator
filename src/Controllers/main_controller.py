from dataclasses import dataclass

import statistic_service as service
from Views.main_view import MainView


@dataclass
class MainController:
    view: MainView


    def processar_calculos(self, entradaBruta: str):
        try:
            numeros = [float(x.strip()) for x in entradaBruta.split(",") if x.strip()]

            resultado = service.calcular_estatisticas(numeros)

            saidaResultado = (
                f"Média: {resultado.media: .2f}\n"
                f"Desvio Padrão: {resultado.desvio_padrao: .2f}\n"
            )

            self.view.exibir_resultado(saidaResultado)

        except ValueError:   
            # permitame analisar isso aqui depois
            self.view.exibir_resultado("Erro: Digite numeros validos")

