import pytest

from services.correlacao_service import (
    calcular_correlacao_pearson,
    calcular_regressao_linear,
    interpretar_forca_correlacao,
    prever_y,
)


def test_calcular_correlacao_pearson_relacao_linear_perfeita_positiva():
    x = [1, 2, 3, 4, 5]
    y = [2 * xi + 1 for xi in x]

    assert calcular_correlacao_pearson(x, y) == pytest.approx(1.0)


def test_calcular_correlacao_pearson_relacao_linear_perfeita_negativa():
    x = [1, 2, 3, 4, 5]
    y = [-2 * xi + 10 for xi in x]

    assert calcular_correlacao_pearson(x, y) == pytest.approx(-1.0)


def test_calcular_correlacao_pearson_sem_correlacao():
    x = [1, 2, 3, 4, 5]
    y = [3, 1, 4, 1, 5]

    r = calcular_correlacao_pearson(x, y)
    assert -0.5 < r < 0.5


def test_calcular_correlacao_pearson_tamanhos_diferentes_lanca_erro():
    with pytest.raises(ValueError, match="mesmo tamanho"):
        calcular_correlacao_pearson([1, 2, 3], [1, 2])


def test_calcular_correlacao_pearson_poucos_pares_lanca_erro():
    with pytest.raises(ValueError, match="pelo menos 3"):
        calcular_correlacao_pearson([1, 2], [1, 2])


def test_calcular_correlacao_pearson_x_constante_lanca_erro():
    with pytest.raises(ValueError, match="constantes"):
        calcular_correlacao_pearson([5, 5, 5, 5], [1, 2, 3, 4])


def test_calcular_regressao_linear_recupera_coeficientes_conhecidos():
    x = [1, 2, 3, 4, 5]
    y = [2 * xi + 1 for xi in x]

    modelo = calcular_regressao_linear(x, y)

    assert modelo.inclinacao == pytest.approx(2.0)
    assert modelo.intercepto == pytest.approx(1.0)
    assert modelo.coeficiente_correlacao == pytest.approx(1.0)
    assert modelo.coeficiente_determinacao == pytest.approx(1.0)
    assert modelo.n == 5


def test_calcular_regressao_linear_x_constante_lanca_erro():
    with pytest.raises(ValueError, match="constante"):
        calcular_regressao_linear([5, 5, 5], [1, 2, 3])


def test_prever_y_usa_equacao_do_modelo():
    x = [1, 2, 3, 4, 5]
    y = [2 * xi + 1 for xi in x]
    modelo = calcular_regressao_linear(x, y)

    assert prever_y(modelo, 10) == pytest.approx(21.0)


def test_interpretar_forca_correlacao_faixas():
    assert "quase perfeita" in interpretar_forca_correlacao(0.95)
    assert "positiva" in interpretar_forca_correlacao(0.95)
    assert "negativa" in interpretar_forca_correlacao(-0.95)
    assert "fraca" in interpretar_forca_correlacao(0.2)
    assert "nenhuma" in interpretar_forca_correlacao(0.05)
