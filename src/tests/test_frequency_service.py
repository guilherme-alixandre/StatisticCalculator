import math

import pytest

from interface.variaveis.variables_enum import tipoVariavel
from services.frequency_service import (
    calcular_distribuicao_frequencia,
    calcular_distribuicao_frequencia_classes,
    calcular_distribuicao_frequencia_por_tipo,
    calcular_frequencia_absoluta,
    calcular_numero_classes_sturges,
)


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


def test_calcular_numero_classes_sturges_valores_conhecidos():
    assert calcular_numero_classes_sturges(1) == 1
    assert calcular_numero_classes_sturges(10) == math.ceil(1 + math.log2(10))
    assert calcular_numero_classes_sturges(0) == 1


def test_calcular_distribuicao_frequencia_classes_cobre_todos_os_valores():
    valores = [1.0, 2.0, 3.5, 4.2, 5.9, 6.1, 7.8, 8.0, 9.9, 10.0]

    distribuicao = calcular_distribuicao_frequencia_classes(valores)

    assert sum(item.absoluta for item in distribuicao) == len(valores)
    assert distribuicao[0].limite_inferior == pytest.approx(min(valores))
    assert distribuicao[-1].limite_superior == pytest.approx(max(valores))
    assert distribuicao[-1].acumulada == len(valores)
    assert distribuicao[-1].acumulada_relativa == pytest.approx(100.0)


def test_calcular_distribuicao_frequencia_classes_numero_fixo_de_classes():
    valores = [1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0]

    distribuicao = calcular_distribuicao_frequencia_classes(valores, n_classes=4)

    assert len(distribuicao) == 4
    assert sum(item.absoluta for item in distribuicao) == len(valores)


def test_calcular_distribuicao_frequencia_classes_todos_valores_iguais():
    distribuicao = calcular_distribuicao_frequencia_classes([5.0, 5.0, 5.0])

    assert len(distribuicao) == 1
    assert distribuicao[0].absoluta == 3
    assert distribuicao[0].acumulada_relativa == pytest.approx(100.0)


def test_calcular_distribuicao_frequencia_classes_lista_vazia_lanca_erro():
    with pytest.raises(ValueError, match="não pode ser vazia"):
        calcular_distribuicao_frequencia_classes([])


def test_calcular_distribuicao_frequencia_por_tipo_continua_usa_classes():
    valores = [1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0]

    distribuicao = calcular_distribuicao_frequencia_por_tipo(valores, tipoVariavel.CONTINUA)

    assert distribuicao[0].limite_inferior is not None


def test_calcular_distribuicao_frequencia_por_tipo_discreta_usa_valores_exatos():
    distribuicao = calcular_distribuicao_frequencia_por_tipo([1, 1, 2, 3], tipoVariavel.DISCRETA)

    assert [item.valor for item in distribuicao] == [1, 2, 3]
    assert distribuicao[0].limite_inferior is None
