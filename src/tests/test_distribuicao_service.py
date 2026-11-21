import numpy as np
import pytest

from interface.variaveis.distribuicao_enum import TipoDistribuicao
from interface.variaveis.variables_enum import tipoVariavel
from services.distribuicao_service import (
    ajustar_normal,
    binomial_aplicavel,
    estimar_binomial_por_momentos,
    sugerir_distribuicao,
)


def test_ajustar_normal_estima_media_e_desvio_corretos():
    valores = [1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0]

    ajuste = ajustar_normal(valores)

    assert ajuste.aplicavel
    assert ajuste.distribuicao == TipoDistribuicao.NORMAL
    assert ajuste.parametros["mu"] == pytest.approx(4.5)


def test_ajustar_normal_poucos_valores_nao_aplicavel():
    ajuste = ajustar_normal([1.0, 2.0, 3.0])

    assert not ajuste.aplicavel
    assert ajuste.motivo is not None


def test_estimar_binomial_por_momentos_dados_sinteticos():
    rng = np.random.default_rng(42)
    valores = rng.binomial(n=10, p=0.3, size=500).tolist()

    resultado = estimar_binomial_por_momentos(valores)

    assert resultado is not None
    n_hat, p_hat = resultado
    assert n_hat == pytest.approx(10, abs=2)
    assert p_hat == pytest.approx(0.3, abs=0.1)


def test_binomial_aplicavel_falso_quando_sobredisperso():
    # variância >= média (ex: uniforme numa faixa larga) não é compatível com Binomial.
    valores = list(range(0, 100))

    assert binomial_aplicavel(valores) is False


def test_binomial_aplicavel_falso_com_poucos_valores():
    assert binomial_aplicavel([1, 2, 3]) is False


def test_sugerir_distribuicao_retorna_none_para_nominal():
    assert sugerir_distribuicao(["a", "b", "c"], tipoVariavel.NOMINAL) is None


def test_sugerir_distribuicao_continua_tenta_normal():
    valores = [1.1, 2.2, 3.3, 4.4, 5.5, 6.6, 7.7, 8.8]

    ajuste = sugerir_distribuicao(valores, tipoVariavel.CONTINUA)

    assert ajuste is not None
    assert ajuste.distribuicao == TipoDistribuicao.NORMAL
