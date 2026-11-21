import pytest

from services.frequency_service import calcular_distribuicao_frequencia, calcular_frequencia_absoluta


def test_calcular_frequencia_absoluta_conta_ocorrencias():
    resultado = calcular_frequencia_absoluta([1, 2, 2, 3, 3, 3])

    assert resultado == {1: 1, 2: 2, 3: 3}


def test_calcular_distribuicao_frequencia_valores_ordenados_e_percentuais():
    distribuicao = calcular_distribuicao_frequencia([5, 1, 1, 3, 3, 3, 5])

    valores = [item.valor for item in distribuicao]
    assert valores == [1, 3, 5]

    item_1 = distribuicao[0]
    assert item_1.absoluta == 2
    assert item_1.relativa == pytest.approx((2 / 7) * 100)
    assert item_1.acumulada == 2
    assert item_1.acumulada_relativa == pytest.approx((2 / 7) * 100)

    item_3 = distribuicao[1]
    assert item_3.absoluta == 3
    assert item_3.acumulada == 5

    item_5 = distribuicao[2]
    assert item_5.absoluta == 2
    assert item_5.acumulada == 7
    assert item_5.acumulada_relativa == pytest.approx(100.0)


def test_calcular_distribuicao_frequencia_lista_vazia_lanca_erro():
    with pytest.raises(ValueError, match="não pode ser vazia"):
        calcular_distribuicao_frequencia([])


def test_calcular_distribuicao_frequencia_aceita_valores_categoricos():
    distribuicao = calcular_distribuicao_frequencia(["b", "a", "a"])

    assert [item.valor for item in distribuicao] == ["a", "b"]
    assert distribuicao[0].absoluta == 2
    assert distribuicao[1].absoluta == 1
