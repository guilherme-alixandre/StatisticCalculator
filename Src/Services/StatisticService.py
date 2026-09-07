import math
from statistics import variance
from typing import List
from Models.StatisticModel import StatisticModel

class StatisticService:
    def CalcularEstatisticas(self, numeros: list[float]) -> StatisticModel:
        if not numeros:
            raise ValueError("A lista não pode ser vazia.")

        media = self.CalcularMedia(numeros)
        desvio = self.CalcularDesvio(numeros,media)

        return StatisticModel(
            DadosIniciais=numeros,
            Media=media,
            DesvioPadrao=desvio
        )

    def CalcularMedia(self, numeros: list[float]) -> float:
        return sum(numeros)/len(numeros)

    def CalcularDesvio(self, numeros: list[float], media: float) -> float:
        if len(numeros) < 2:
            return 0.0
        variancia = sum((x - media)**2 for x in numeros) / (len(numeros) - 1)
        return math.sqrt(variancia)