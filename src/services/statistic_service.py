# Cálculo manual (sem libs estatísticas de alto nível) de tendência central, dispersão,
# assimetria e curtose — e tradução desses valores numéricos em texto interpretável.
import math
from collections import Counter

from services.separatriz_service import calcular_percentil
from services.statistic_model import ModeloEstatistico


def calcular_estatisticas(numeros: list[float]) -> ModeloEstatistico:
    """Calcula todas as estatísticas descritivas de uma vez e devolve um ModeloEstatistico pronto."""
    if not numeros:
        raise ValueError("A lista não pode ser vazia.")

    media      = calcular_media(numeros)
    mediana    = calcular_mediana(numeros)
    moda       = calcular_moda(numeros)
    variancia  = calcular_variancia(numeros, media)
    desvio     = calcular_desvio_da_variancia(variancia)
    amplitude  = calcular_amplitude(numeros)
    iqr        = calcular_iqr(numeros)
    cv         = calcular_coeficiente_variacao(desvio, media)
    assimetria = calcular_assimetria(numeros, media)
    curtose    = calcular_curtose(numeros, media)

    return ModeloEstatistico(
        dados_iniciais=numeros,
        media=media,
        mediana=mediana,
        moda=moda,
        desvio_padrao=desvio,
        variancia=variancia,
        amplitude=amplitude,
        iqr=iqr,
        coeficiente_variacao=cv,
        assimetria=assimetria,
        curtose=curtose,
    )


def calcular_media(numeros: list[float]) -> float:
    """Média aritmética simples (soma / quantidade)."""
    return sum(numeros) / len(numeros)


def calcular_mediana(numeros: list[float]) -> float:
    """Valor central dos dados ordenados (interpolado quando n é par)."""
    ordenados = sorted(numeros)
    n = len(ordenados)
    meio = n // 2
    
    if n % 2 == 0:
        return (ordenados[meio - 1] + ordenados[meio]) / 2.0
    return float(ordenados[meio])


def calcular_moda(numeros: list[float]) -> list[float]:
    """Valor(es) mais frequente(s) — pode haver mais de um em caso de empate."""
    contagem = Counter(numeros)
    max_freq = max(contagem.values())
    return [k for k, v in contagem.items() if v == max_freq]


def calcular_variancia(numeros: list[float], media: float) -> float:
    """Variância amostral (divisor n-1); 0.0 se não houver ao menos 2 valores."""
    if len(numeros) < 2:
        return 0.0
    return sum((x - media)**2 for x in numeros) / (len(numeros) - 1)


def calcular_desvio_da_variancia(variancia: float) -> float:
    """Desvio padrão = raiz quadrada da variância."""
    return math.sqrt(variancia)


def calcular_amplitude(numeros: list[float]) -> float:
    """Distância entre o maior e o menor valor."""
    return max(numeros) - min(numeros)


def calcular_iqr(numeros: list[float]) -> float:
    """Amplitude interquartil (Q3 - Q1): "largura" dos 50% centrais dos dados."""
    q1 = calcular_percentil(numeros, 25)
    q3 = calcular_percentil(numeros, 75)

    return q3 - q1


def calcular_coeficiente_variacao(desvio: float, media: float) -> float:
    """Desvio padrão expresso como percentual da média; útil para comparar dispersão entre escalas diferentes."""
    if media == 0:
        return 0.0
    return (desvio / media) * 100


def calcular_assimetria(numeros: list[float], media: float) -> float:
    """Coeficiente de assimetria de Fisher-Pearson ajustado (indica para qual lado a cauda da distribuição pende)."""
    n = len(numeros)
    if n < 3:
        return 0.0

    m2 = sum((x - media) ** 2 for x in numeros) / n
    if m2 == 0:
        return 0.0

    m3 = sum((x - media) ** 3 for x in numeros) / n
    g1 = m3 / m2 ** 1.5

    return g1 * math.sqrt(n * (n - 1)) / (n - 2)


def calcular_curtose(numeros: list[float], media: float) -> float:
    """Curtose em excesso ajustada (quão "pontudo"/achatado é o pico em relação a uma Normal)."""
    n = len(numeros)
    if n < 4:
        return 0.0

    m2 = sum((x - media) ** 2 for x in numeros) / n
    if m2 == 0:
        return 0.0

    m4 = sum((x - media) ** 4 for x in numeros) / n
    g2 = m4 / m2 ** 2 - 3

    return ((n - 1) / ((n - 2) * (n - 3))) * ((n + 1) * g2 + 6)


def interpretar_assimetria(valor: float) -> str:
    """Traduz o coeficiente de assimetria em uma descrição textual legível."""
    if abs(valor) < 0.5:
        return "aproximadamente simétrica"
    if abs(valor) < 1:
        return "moderadamente assimétrica à direita" if valor > 0 else "moderadamente assimétrica à esquerda"
    return "fortemente assimétrica à direita" if valor > 0 else "fortemente assimétrica à esquerda"


def interpretar_curtose(valor: float) -> str:
    """Traduz a curtose em excesso em uma descrição textual legível."""
    if valor > 0.5:
        return "leptocúrtica (pico acentuado, caudas pesadas)"
    if valor < -0.5:
        return "platicúrtica (achatada)"
    return "mesocúrtica (próxima da Normal)"

