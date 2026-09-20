import math

from models.statistic_model import StatisticModel


def calcular_estatisticas(numeros: list[float]) -> StatisticModel:
    if not numeros:
        raise ValueError("A lista não pode ser vazia.")

    media  = calcular_media(numeros)
    desvio = calcular_desvio(numeros,media)

    return StatisticModel(numeros, media, desvio)


def calcular_media(numeros: list[float]) -> float:
    return sum(numeros)/len(numeros)


def calcular_desvio(numeros: list[float], media: float) -> float:
    if len(numeros) < 2:
        return 0.0

    variancia = sum((x - media)**2 for x in numeros) / (len(numeros) - 1)
    return math.sqrt(variancia)

