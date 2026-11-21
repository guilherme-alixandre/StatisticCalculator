import pytest

from services.correlacao_service import calcular_correlacao_pearson
from services.gerador_service import (
    gerar_dados_bivariados_correlacionados,
    gerar_dados_bivariados_preservando_correlacao,
    gerar_dados_bootstrap_jitter,
    gerar_dados_parametros_informados,
    gerar_dados_preservando_estatisticas,
)
from services.statistic_service import calcular_desvio_da_variancia, calcular_media, calcular_variancia


def test_gerar_dados_parametros_informados_tamanho_e_estatisticas_aproximadas():
    dados = gerar_dados_parametros_informados(n=5000, media=10, desvio=2, semente=42)

    assert len(dados) == 5000
    media = calcular_media(dados)
    desvio = calcular_desvio_da_variancia(calcular_variancia(dados, media))

    assert media == pytest.approx(10, abs=0.2)
    assert desvio == pytest.approx(2, abs=0.2)


def test_gerar_dados_preservando_estatisticas_aproxima_original():
    originais = [10.0, 12.0, 11.0, 9.0, 13.0, 10.0, 11.0, 12.0]
    media_original = calcular_media(originais)

    gerados = gerar_dados_preservando_estatisticas(originais, n=5000, semente=1)

    assert calcular_media(gerados) == pytest.approx(media_original, abs=0.3)


def test_gerar_dados_bootstrap_jitter_fica_perto_dos_originais():
    originais = [10.0, 20.0, 30.0]
    gerados = gerar_dados_bootstrap_jitter(originais, n=200, fator_ruido=0.01, semente=1)

    assert len(gerados) == 200
    assert all(5 < v < 35 for v in gerados)


def test_gerar_dados_bivariados_correlacionados_respeita_correlacao_alvo():
    x, y = gerar_dados_bivariados_correlacionados(
        n=5000, media_x=0, desvio_x=1, media_y=0, desvio_y=1, correlacao_alvo=0.7, semente=7
    )

    r_obtido = calcular_correlacao_pearson(x, y)
    assert r_obtido == pytest.approx(0.7, abs=0.1)


def test_gerar_dados_bivariados_correlacionados_correlacao_fora_do_intervalo_lanca_erro():
    with pytest.raises(ValueError, match="entre -1 e 1"):
        gerar_dados_bivariados_correlacionados(10, 0, 1, 0, 1, correlacao_alvo=1.5)


def test_gerar_dados_bivariados_preservando_correlacao_aproxima_original():
    x_originais = list(range(1, 51))
    y_originais = [2 * xi + 1 for xi in x_originais]

    x, y = gerar_dados_bivariados_preservando_correlacao(x_originais, y_originais, n=5000, semente=3)

    r_obtido = calcular_correlacao_pearson(x, y)
    assert r_obtido == pytest.approx(1.0, abs=0.05)
