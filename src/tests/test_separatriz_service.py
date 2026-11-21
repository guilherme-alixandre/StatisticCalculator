import pytest

from interface.variaveis.separatriz_enum import TipoSeparatriz
from services.separatriz_service import (
    calcular_percentil,
    calcular_separatrizes,
    identificar_regiao,
    separatriz_aplicavel,
)


def test_calcular_percentil_mediana_lista_impar():
    assert calcular_percentil([1, 2, 3, 4, 5], 50) == 3


def test_calcular_percentil_mediana_lista_par_interpola():
    assert calcular_percentil([1, 2, 3, 4], 50) == pytest.approx(2.5)


def test_calcular_percentil_extremos():
    numeros = [10, 20, 30, 40, 50]
    assert calcular_percentil(numeros, 0) == 10
    assert calcular_percentil(numeros, 100) == 50


def test_calcular_percentil_valor_invalido_lanca_erro():
    with pytest.raises(ValueError):
        calcular_percentil([1, 2, 3], 150)

    with pytest.raises(ValueError):
        calcular_percentil([], 50)


def test_calcular_separatrizes_quartis():
    numeros = list(range(1, 9))  # 1..8

    quartis = calcular_separatrizes(numeros, TipoSeparatriz.QUARTIL)

    assert set(quartis.keys()) == {1, 2, 3}
    assert quartis[2] == pytest.approx(4.5)  # mediana


def test_separatriz_aplicavel_respeita_tamanho_minimo():
    numeros_pequenos = [1, 2, 3]

    assert not separatriz_aplicavel(numeros_pequenos, TipoSeparatriz.QUARTIL)
    assert separatriz_aplicavel(list(range(4)), TipoSeparatriz.QUARTIL)
    assert not separatriz_aplicavel(list(range(9)), TipoSeparatriz.DECIL)
    assert separatriz_aplicavel(list(range(100)), TipoSeparatriz.PERCENTIL)


def test_identificar_regiao_dentro_da_distribuicao():
    numeros = list(range(1, 101))  # 1..100

    regiao = identificar_regiao(numeros, 25, TipoSeparatriz.QUARTIL)

    assert regiao.regiao == 1
    assert "1º quartil" in regiao.descricao


def test_identificar_regiao_abaixo_do_minimo():
    numeros = [10, 20, 30, 40]

    regiao = identificar_regiao(numeros, 5, TipoSeparatriz.QUARTIL)

    assert regiao.regiao == 0
    assert "Abaixo" in regiao.descricao


def test_identificar_regiao_acima_do_maximo():
    numeros = [10, 20, 30, 40]

    regiao = identificar_regiao(numeros, 100, TipoSeparatriz.QUARTIL)

    assert regiao.regiao == 5
    assert "Acima" in regiao.descricao


def test_identificar_regiao_no_limite_superior_extremo():
    numeros = [10, 20, 30, 40]

    regiao = identificar_regiao(numeros, 40, TipoSeparatriz.QUARTIL)

    assert regiao.regiao == 4
