import math

import numpy as np

from services.correlacao_service import calcular_correlacao_pearson
from services.statistic_service import calcular_desvio_da_variancia, calcular_media, calcular_variancia


def gerar_dados_parametros_informados(
    n: int, media: float, desvio: float, semente: int | None = None
) -> list[float]:
    rng = np.random.default_rng(semente)
    return rng.normal(loc=media, scale=desvio, size=n).tolist()


def gerar_dados_preservando_estatisticas(
    valores_originais: list[float], n: int, semente: int | None = None
) -> list[float]:
    media_original = calcular_media(valores_originais)
    desvio_original = calcular_desvio_da_variancia(calcular_variancia(valores_originais, media_original))

    return gerar_dados_parametros_informados(n, media_original, desvio_original, semente)


def gerar_dados_bootstrap_jitter(
    valores_originais: list[float], n: int, fator_ruido: float = 0.05, semente: int | None = None
) -> list[float]:
    rng = np.random.default_rng(semente)

    media_original = calcular_media(valores_originais)
    desvio_original = calcular_desvio_da_variancia(calcular_variancia(valores_originais, media_original))

    base = rng.choice(valores_originais, size=n, replace=True)
    ruido = rng.normal(0, fator_ruido * desvio_original, size=n)

    return (base + ruido).tolist()


def gerar_dados_bivariados_correlacionados(
    n: int,
    media_x: float,
    desvio_x: float,
    media_y: float,
    desvio_y: float,
    correlacao_alvo: float,
    semente: int | None = None,
) -> tuple[list[float], list[float]]:
    if not -1 <= correlacao_alvo <= 1:
        raise ValueError("A correlação-alvo deve estar entre -1 e 1.")

    rng = np.random.default_rng(semente)
    z1 = rng.standard_normal(n)
    z2 = rng.standard_normal(n)

    x = media_x + desvio_x * z1
    y = media_y + desvio_y * (correlacao_alvo * z1 + math.sqrt(1 - correlacao_alvo ** 2) * z2)

    return x.tolist(), y.tolist()


def gerar_dados_bivariados_preservando_correlacao(
    x_originais: list[float], y_originais: list[float], n: int, semente: int | None = None
) -> tuple[list[float], list[float]]:
    media_x = calcular_media(x_originais)
    desvio_x = calcular_desvio_da_variancia(calcular_variancia(x_originais, media_x))

    media_y = calcular_media(y_originais)
    desvio_y = calcular_desvio_da_variancia(calcular_variancia(y_originais, media_y))

    correlacao_original = calcular_correlacao_pearson(x_originais, y_originais)

    return gerar_dados_bivariados_correlacionados(
        n, media_x, desvio_x, media_y, desvio_y, correlacao_original, semente
    )
