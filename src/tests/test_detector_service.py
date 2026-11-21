import numpy as np
import pytest

from interface.variaveis.variables_enum import tipoVariavel
from services.detector_service import (
    detectar_dados_artificiais,
    heuristica_assimetria_curtose_zero,
    heuristica_baixa_cardinalidade,
    heuristica_lei_benford,
    heuristica_ultimo_digito,
    heuristica_valores_redondos,
)


def test_heuristica_lei_benford_nao_aplicavel_com_poucos_valores():
    resultado = heuristica_lei_benford([1, 2, 3])

    assert resultado.suspeito is False
    assert "n>=50" in resultado.referencia


def test_heuristica_lei_benford_dados_reais_tendem_a_nao_disparar():
    rng = np.random.default_rng(1)
    # valores log-normais cobrem várias ordens de grandeza e tendem a seguir Benford.
    valores = rng.lognormal(mean=3, sigma=2, size=2000).tolist()

    resultado = heuristica_lei_benford(valores)

    assert resultado.suspeito is False


def test_heuristica_valores_redondos_dispara_quando_muitos_inteiros_em_coluna_continua():
    valores = [1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0]

    resultado = heuristica_valores_redondos(valores, tipoVariavel.CONTINUA)

    assert resultado.suspeito is True


def test_heuristica_valores_redondos_nao_aplicavel_fora_de_continua():
    resultado = heuristica_valores_redondos([1, 2, 3], tipoVariavel.DISCRETA)

    assert resultado.suspeito is False
    assert "não aplicável" in resultado.explicacao


def test_heuristica_assimetria_curtose_zero_dispara_para_normal_perfeita():
    rng = np.random.default_rng(2)
    valores = rng.normal(loc=0, scale=1, size=5000).tolist()

    resultado = heuristica_assimetria_curtose_zero(valores)

    assert resultado.suspeito is True


def test_heuristica_assimetria_curtose_zero_nao_aplicavel_com_poucos_valores():
    resultado = heuristica_assimetria_curtose_zero([1, 2, 3])

    assert resultado.suspeito is False
    assert "n>=30" in resultado.referencia


def test_heuristica_baixa_cardinalidade_dispara_com_poucos_valores_unicos():
    valores = [5.0] * 20 + [6.0] * 20

    resultado = heuristica_baixa_cardinalidade(valores, tipoVariavel.CONTINUA)

    assert resultado.suspeito is True


def test_heuristica_ultimo_digito_nao_aplicavel_com_poucos_valores():
    resultado = heuristica_ultimo_digito([1, 2, 3])

    assert resultado.suspeito is False


def test_detectar_dados_artificiais_monta_veredito_por_contagem():
    rng = np.random.default_rng(3)
    valores = rng.normal(loc=50, scale=10, size=200).tolist()

    relatorio = detectar_dados_artificiais(valores, tipoVariavel.CONTINUA)

    assert relatorio.quantidade_suspeitas == sum(1 for h in relatorio.heuristicas if h.suspeito)
    assert relatorio.veredito in (
        "nenhum indício forte de dados artificiais",
        "leve indício, revisar",
        "forte indício de dados artificiais",
    )


def test_detectar_dados_artificiais_roda_heuristica_de_correlacao_quando_par_informado():
    valores = list(range(1, 51))
    par = (valores, [2 * v for v in valores])

    relatorio = detectar_dados_artificiais(valores, tipoVariavel.DISCRETA, par_para_correlacao=par)

    assert len(relatorio.heuristicas) == 6
