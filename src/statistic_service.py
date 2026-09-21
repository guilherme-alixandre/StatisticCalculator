import math
from collections import Counter

from models.statistic_model import StatisticModel


def calcular_estatisticas(numeros: list[float]) -> StatisticModel:
    if not numeros:
        raise ValueError("A lista não pode ser vazia.")

    media     = calcular_media(numeros)
    mediana   = calcular_mediana(numeros)
    moda      = calcular_moda(numeros)
    variancia = calcular_variancia(numeros, media)
    desvio    = calcular_desvio_da_variancia(variancia)
    amplitude = calcular_amplitude(numeros)
    iqr       = calcular_iqr(numeros)
    cv        = calcular_coeficiente_variacao(desvio, media)

    # Retorna o modelo completo com todos os dados
    return StatisticModel(
        numeros,
        media, 
        mediana,
        moda, 
        desvio,
        variancia,
        amplitude,
        iqr,
        cv
    )


def calcular_media(numeros: list[float]) -> float:
    return sum(numeros) / len(numeros)


def calcular_mediana(numeros: list[float]) -> float:
    ordenados = sorted(numeros)
    n = len(ordenados)
    meio = n // 2
    
    if n % 2 == 0:
        return (ordenados[meio - 1] + ordenados[meio]) / 2.0
    return float(ordenados[meio])


def calcular_moda(numeros: list[float]) -> list[float]:
    contagem = Counter(numeros)
    max_freq = max(contagem.values())
    return [k for k, v in contagem.items() if v == max_freq]


def calcular_variancia(numeros: list[float], media: float) -> float:
    if len(numeros) < 2:
        return 0.0
    return sum((x - media)**2 for x in numeros) / (len(numeros) - 1)


def calcular_desvio_da_variancia(variancia: float) -> float:
    return math.sqrt(variancia)


def calcular_amplitude(numeros: list[float]) -> float:
    return max(numeros) - min(numeros)


def calcular_iqr(numeros: list[float]) -> float:
    ordenados = sorted(numeros)
    n = len(ordenados)
    meio = n // 2
    
    if n % 2 == 0:
        metade_inferior = ordenados[:meio]
        metade_superior = ordenados[meio:]
    else:
        metade_inferior = ordenados[:meio]
        metade_superior = ordenados[meio + 1:]
        
    q1 = calcular_mediana(metade_inferior) if metade_inferior else 0.0
    q3 = calcular_mediana(metade_superior) if metade_superior else 0.0
    
    return q3 - q1


def calcular_coeficiente_variacao(desvio: float, media: float) -> float:
    if media == 0:
        return 0.0
    return (desvio / media) * 100  # Retornado em formato de porcentagem (%)

