import pytest

from services.statistic_service import (
    calcular_assimetria,
    calcular_curtose,
    calcular_estatisticas,
    calcular_iqr,
    calcular_media,
    interpretar_assimetria,
    interpretar_curtose,
)


def test_calcular_assimetria_lista_simetrica_e_proxima_de_zero():
    numeros = [1, 2, 3, 4, 5]
    media = calcular_media(numeros)

    assert calcular_assimetria(numeros, media) == pytest.approx(0.0, abs=1e-9)


def test_calcular_assimetria_cauda_a_direita_e_positiva():
    numeros = [1, 1, 1, 2, 10]
    media = calcular_media(numeros)

    assert calcular_assimetria(numeros, media) > 0


def test_calcular_assimetria_lista_pequena_retorna_zero():
    assert calcular_assimetria([1, 2], calcular_media([1, 2])) == 0.0


def test_calcular_assimetria_valores_constantes_retorna_zero_sem_erro():
    assert calcular_assimetria([5, 5, 5], 5) == 0.0


def test_calcular_curtose_lista_pequena_retorna_zero():
    assert calcular_curtose([1, 2, 3], calcular_media([1, 2, 3])) == 0.0


def test_calcular_curtose_valores_constantes_retorna_zero_sem_erro():
    assert calcular_curtose([5, 5, 5, 5], 5) == 0.0


def test_calcular_curtose_lista_com_dispersao_nao_lanca_erro():
    numeros = [1, 2, 3, 4, 5, 6, 7, 8]
    media = calcular_media(numeros)

    resultado = calcular_curtose(numeros, media)
    assert isinstance(resultado, float)


def test_interpretar_assimetria_faixas():
    assert interpretar_assimetria(0.0) == "aproximadamente simétrica"
    assert "direita" in interpretar_assimetria(0.7)
    assert "esquerda" in interpretar_assimetria(-0.7)
    assert "fortemente" in interpretar_assimetria(1.5)


def test_interpretar_curtose_faixas():
    assert interpretar_curtose(0.0) == "mesocúrtica (próxima da Normal)"
    assert "leptocúrtica" in interpretar_curtose(1.0)
    assert "platicúrtica" in interpretar_curtose(-1.0)


def test_calcular_estatisticas_inclui_assimetria_e_curtose():
    resultado = calcular_estatisticas([1, 2, 3, 4, 5, 6, 7, 8, 9, 10])

    assert isinstance(resultado.assimetria, float)
    assert isinstance(resultado.curtose, float)


def test_calcular_iqr_usa_percentil_interpolado():
    numeros = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10]

    assert calcular_iqr(numeros) == pytest.approx(4.5)
