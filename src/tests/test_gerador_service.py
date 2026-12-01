import pytest

from services.correlacao_service import calcular_correlacao_pearson
from services.gerador_service import (
    gerar_dados_bivariados_bootstrap_jitter,
    gerar_dados_bivariados_correlacionados,
    gerar_dados_bivariados_para_atingir_meta,
    gerar_dados_bivariados_preservando_correlacao,
    gerar_dados_bootstrap_jitter,
    gerar_dados_para_atingir_meta,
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


def test_gerar_dados_bivariados_bootstrap_jitter_preserva_relacao_original():
    x_originais = list(range(1, 51))
    y_originais = [2 * xi + 1 for xi in x_originais]

    x, y = gerar_dados_bivariados_bootstrap_jitter(x_originais, y_originais, n=2000, fator_ruido=0.01, semente=3)

    assert len(x) == len(y) == 2000
    r_obtido = calcular_correlacao_pearson(x, y)
    assert r_obtido == pytest.approx(1.0, abs=0.05)


def test_gerar_dados_bivariados_bootstrap_jitter_usa_mesmo_indice_para_x_e_y():
    # Pares originais com uma relação não-linear que o Cholesky (Normal conjunta) não
    # reproduziria — só reamostrar o MESMO índice para X e Y preserva isso exatamente.
    x_originais = [1.0, 2.0, 3.0, 4.0, 5.0]
    y_originais = [10.0, 20.0, 30.0, 40.0, 50.0]  # y = 10*x, sempre

    x, y = gerar_dados_bivariados_bootstrap_jitter(x_originais, y_originais, n=500, fator_ruido=0.0, semente=5)

    assert all(yi == pytest.approx(10 * xi) for xi, yi in zip(x, y))


def test_gerar_dados_para_atingir_meta_coluna_combinada_atinge_exatamente_a_meta():
    originais = [20.0, 21, 22, 23, 24, 25, 26, 27, 28, 29, 30]

    novos, muito_distorcido = gerar_dados_para_atingir_meta(originais, media_alvo=26, desvio_alvo=3.5, n=5, semente=1)

    combinado = originais + novos
    media = calcular_media(combinado)
    desvio = calcular_desvio_da_variancia(calcular_variancia(combinado, media))

    assert len(novos) == 5
    assert media == pytest.approx(26, abs=1e-6)
    assert desvio == pytest.approx(3.5, abs=1e-6)
    assert muito_distorcido is False


def test_gerar_dados_para_atingir_meta_muito_distante_marca_distorcido():
    originais = [20.0, 21, 22, 23, 24, 25, 26, 27, 28, 29, 30]

    _, muito_distorcido = gerar_dados_para_atingir_meta(originais, media_alvo=26, desvio_alvo=10, n=5, semente=1)

    assert muito_distorcido is True


def test_gerar_dados_para_atingir_meta_incompativel_lanca_erro():
    originais = [20.0, 21, 22, 23, 24, 25, 26, 27, 28, 29, 30]

    with pytest.raises(ValueError, match="incompatíveis"):
        gerar_dados_para_atingir_meta(originais, media_alvo=27, desvio_alvo=4, n=5, semente=1)


def test_gerar_dados_para_atingir_meta_exige_pelo_menos_dois_valores_novos():
    with pytest.raises(ValueError, match="2 valores"):
        gerar_dados_para_atingir_meta([1.0, 2.0, 3.0], media_alvo=5, desvio_alvo=1, n=1)


def test_gerar_dados_bivariados_para_atingir_meta_coluna_combinada_atinge_exatamente_a_meta():
    x_originais = [20.0, 21, 22, 23, 24, 25, 26, 27, 28, 29, 30]
    y_originais = [2000.0, 2150, 2180, 2300, 2450, 2500, 2550, 2700, 2900, 2850, 3000]

    x_novos, y_novos, muito_distorcido = gerar_dados_bivariados_para_atingir_meta(
        x_originais, y_originais, 26, 4, 2550, 350, 0.9, n=10, semente=1
    )

    x_combinado = x_originais + x_novos
    y_combinado = y_originais + y_novos
    media_x = calcular_media(x_combinado)
    media_y = calcular_media(y_combinado)

    assert media_x == pytest.approx(26, abs=1e-6)
    assert calcular_desvio_da_variancia(calcular_variancia(x_combinado, media_x)) == pytest.approx(4, abs=1e-6)
    assert media_y == pytest.approx(2550, abs=1e-6)
    assert calcular_desvio_da_variancia(calcular_variancia(y_combinado, media_y)) == pytest.approx(350, abs=1e-6)
    assert calcular_correlacao_pearson(x_combinado, y_combinado) == pytest.approx(0.9, abs=1e-6)
    assert muito_distorcido is False


def test_gerar_dados_bivariados_para_atingir_meta_incompativel_lanca_erro():
    x_originais = [20.0, 21, 22, 23, 24, 25, 26, 27, 28, 29, 30]
    y_originais = [2000.0, 2150, 2180, 2300, 2450, 2500, 2550, 2700, 2900, 2850, 3000]

    with pytest.raises(ValueError):
        gerar_dados_bivariados_para_atingir_meta(
            x_originais, y_originais, 26, 3.5, 2600, 250, 0.95, n=5, semente=1
        )


def test_gerar_dados_bivariados_para_atingir_meta_exige_pelo_menos_tres_pares():
    with pytest.raises(ValueError, match="3 pares"):
        gerar_dados_bivariados_para_atingir_meta([1.0, 2.0, 3.0], [1.0, 2.0, 3.0], 5, 1, 5, 1, 0.5, n=2)
