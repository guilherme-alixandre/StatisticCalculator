# Geração de dados sintéticos univariados e bivariados: preservando as estatísticas originais,
# por bootstrap+ruído, ou resolvendo algebricamente a meta de média/desvio/correlação que a
# coluna COMBINADA (originais + novos) deve atingir.
import math

import numpy as np

from services.correlacao_service import calcular_correlacao_pearson
from services.statistic_service import calcular_desvio_da_variancia, calcular_media, calcular_variancia


def gerar_dados_parametros_informados(
    n: int, media: float, desvio: float, semente: int | None = None
) -> list[float]:
    """Gera `n` valores de uma Normal(media, desvio) informados diretamente pelo usuário."""
    rng = np.random.default_rng(semente)
    return rng.normal(loc=media, scale=desvio, size=n).tolist()


def gerar_dados_preservando_estatisticas(
    valores_originais: list[float], n: int, semente: int | None = None
) -> list[float]:
    """Gera `n` valores novos reproduzindo (via Normal paramétrica) a média/desvio dos dados originais."""
    media_original = calcular_media(valores_originais)
    desvio_original = calcular_desvio_da_variancia(calcular_variancia(valores_originais, media_original))

    return gerar_dados_parametros_informados(n, media_original, desvio_original, semente)


def gerar_dados_bootstrap_jitter(
    valores_originais: list[float], n: int, fator_ruido: float = 0.05, semente: int | None = None
) -> list[float]:
    """Gera `n` valores por reamostragem (bootstrap) dos originais, somando um pequeno ruído gaussiano."""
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
    """Gera `n` pares (X, Y) correlacionados via decomposição de Cholesky, com médias/desvios/correlação dados."""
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
    """Gera `n` pares novos reproduzindo as médias/desvios/correlação medidos nos dados originais."""
    media_x = calcular_media(x_originais)
    desvio_x = calcular_desvio_da_variancia(calcular_variancia(x_originais, media_x))

    media_y = calcular_media(y_originais)
    desvio_y = calcular_desvio_da_variancia(calcular_variancia(y_originais, media_y))

    correlacao_original = calcular_correlacao_pearson(x_originais, y_originais)

    return gerar_dados_bivariados_correlacionados(
        n, media_x, desvio_x, media_y, desvio_y, correlacao_original, semente
    )


def gerar_dados_bivariados_bootstrap_jitter(
    x_originais: list[float], y_originais: list[float], n: int, fator_ruido: float = 0.05, semente: int | None = None
) -> tuple[list[float], list[float]]:
    """Gera `n` pares reamostrando (bootstrap) os PARES originais — sorteia o mesmo
    índice de linha para X e Y (nunca os dois separadamente), preservando a relação
    real entre as duas variáveis sem presumir nenhuma forma paramétrica (ao contrário
    de gerar_dados_bivariados_preservando_correlacao, que assume Normal conjunta) — e
    soma um pequeno ruído gaussiano independente a cada dimensão."""
    rng = np.random.default_rng(semente)
    indices = rng.integers(0, len(x_originais), size=n)

    x_array = np.asarray(x_originais, dtype=float)
    y_array = np.asarray(y_originais, dtype=float)

    media_x = calcular_media(x_originais)
    desvio_x = calcular_desvio_da_variancia(calcular_variancia(x_originais, media_x))
    media_y = calcular_media(y_originais)
    desvio_y = calcular_desvio_da_variancia(calcular_variancia(y_originais, media_y))

    ruido_x = rng.normal(0, fator_ruido * desvio_x, size=n)
    ruido_y = rng.normal(0, fator_ruido * desvio_y, size=n)

    x_gerado = x_array[indices] + ruido_x
    y_gerado = y_array[indices] + ruido_y

    return x_gerado.tolist(), y_gerado.tolist()


LIMIAR_DISTORCAO_DESVIOS = 3


def _resolver_meta_marginal(valores_originais: list[float], media_alvo: float, desvio_alvo: float, n: int) -> tuple[float, float]:
    """Resolve a média/desvio que os `n` valores novos precisam ter para que a coluna
    combinada (originais + novos) atinja exatamente `media_alvo`/`desvio_alvo` (ddof=1)."""
    n0 = len(valores_originais)
    n_total = n0 + n

    soma_original = sum(valores_originais)
    soma_quadrados_original = sum(v ** 2 for v in valores_originais)

    soma_alvo = media_alvo * n_total
    soma_quadrados_alvo = desvio_alvo ** 2 * (n_total - 1) + n_total * media_alvo ** 2

    soma_novos = soma_alvo - soma_original
    soma_quadrados_novos = soma_quadrados_alvo - soma_quadrados_original

    media_novos = soma_novos / n
    variancia_novos = (soma_quadrados_novos - n * media_novos ** 2) / (n - 1)

    if variancia_novos < 0:
        raise ValueError(
            "a média/desvio desejados são incompatíveis com os dados originais "
            "(exigiriam variância negativa entre os valores novos)"
        )

    return media_novos, math.sqrt(variancia_novos)


def _padronizar(valores: np.ndarray) -> np.ndarray:
    """Transforma `valores` para terem média 0 e desvio padrão amostral (ddof=1) exatamente 1."""
    return (valores - valores.mean()) / valores.std(ddof=1)


def _muito_distorcido(valores_originais: list[float], media_novos: float, desvio_novos: float) -> bool:
    """Confere se a média/desvio exigidos dos valores novos ficaram longe demais (>3 desvios) do original."""
    media_original = calcular_media(valores_originais)
    desvio_original = calcular_desvio_da_variancia(calcular_variancia(valores_originais, media_original))

    if desvio_original == 0:
        return False

    return (
        desvio_novos > LIMIAR_DISTORCAO_DESVIOS * desvio_original
        or abs(media_novos - media_original) > LIMIAR_DISTORCAO_DESVIOS * desvio_original
    )


def gerar_dados_para_atingir_meta(
    valores_originais: list[float], media_alvo: float, desvio_alvo: float, n: int, semente: int | None = None
) -> tuple[list[float], bool]:
    """Calcula `n` valores novos que, somados aos originais, fazem a coluna combinada
    atingir exatamente a média/desvio informados. Retorna (valores_novos, muito_distorcido)."""
    if n < 2:
        raise ValueError("são necessários ao menos 2 valores novos para impor média e desvio ao mesmo tempo")

    media_novos, desvio_novos = _resolver_meta_marginal(valores_originais, media_alvo, desvio_alvo, n)

    rng = np.random.default_rng(semente)
    z = _padronizar(rng.standard_normal(n))
    valores_novos = (media_novos + desvio_novos * z).tolist()

    return valores_novos, _muito_distorcido(valores_originais, media_novos, desvio_novos)


def gerar_dados_bivariados_para_atingir_meta(
    x_originais: list[float],
    y_originais: list[float],
    media_x_alvo: float,
    desvio_x_alvo: float,
    media_y_alvo: float,
    desvio_y_alvo: float,
    correlacao_alvo: float,
    n: int,
    semente: int | None = None,
) -> tuple[list[float], list[float], bool]:
    """Calcula `n` pares novos que, somados aos originais, fazem as colunas combinadas
    atingirem exatamente as médias/desvios e a correlação informados.
    Retorna (x_novos, y_novos, muito_distorcido)."""
    if n < 3:
        raise ValueError("são necessários ao menos 3 pares novos para impor médias, desvios e correlação ao mesmo tempo")
    if not -1 <= correlacao_alvo <= 1:
        raise ValueError("a correlação-alvo deve estar entre -1 e 1")

    media_novos_x, desvio_novos_x = _resolver_meta_marginal(x_originais, media_x_alvo, desvio_x_alvo, n)
    media_novos_y, desvio_novos_y = _resolver_meta_marginal(y_originais, media_y_alvo, desvio_y_alvo, n)

    n0 = len(x_originais)
    n_total = n0 + n
    soma_xy_original = sum(x * y for x, y in zip(x_originais, y_originais))
    soma_xy_alvo = (
        correlacao_alvo * desvio_x_alvo * desvio_y_alvo * (n_total - 1) + n_total * media_x_alvo * media_y_alvo
    )
    soma_xy_novos = soma_xy_alvo - soma_xy_original

    correlacao_novos = (soma_xy_novos - n * media_novos_x * media_novos_y) / (
        (n - 1) * desvio_novos_x * desvio_novos_y
    )
    if not -1 <= correlacao_novos <= 1:
        raise ValueError(
            "a combinação de médias, desvios e correlação desejados é incompatível com os dados "
            "originais (exigiria correlação fora de [-1, 1] entre os pares novos)"
        )

    rng = np.random.default_rng(semente)
    zx = _padronizar(rng.standard_normal(n))
    zy_bruto = _padronizar(rng.standard_normal(n))

    # Gram-Schmidt: remove a correlação amostral de zy_bruto com zx, depois repadroniza.
    coeficiente_projecao = np.dot(zx, zy_bruto) / np.dot(zx, zx)
    zy_ortogonal = _padronizar(zy_bruto - coeficiente_projecao * zx)

    zy = correlacao_novos * zx + math.sqrt(1 - correlacao_novos ** 2) * zy_ortogonal

    x_novos = (media_novos_x + desvio_novos_x * zx).tolist()
    y_novos = (media_novos_y + desvio_novos_y * zy).tolist()

    muito_distorcido = (
        _muito_distorcido(x_originais, media_novos_x, desvio_novos_x)
        or _muito_distorcido(y_originais, media_novos_y, desvio_novos_y)
    )

    return x_novos, y_novos, muito_distorcido
