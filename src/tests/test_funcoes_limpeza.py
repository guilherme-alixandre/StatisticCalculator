import pandas as pd
import pytest

from interface.utils.funcoes_limpeza import (
    limpar_dados,
    tratar_valores_fora_de_faixa,
)


def _data_frame_com_outlier():
    # 10 valores "normais" (10..19) e 1 outlier isolado (1000) na coluna "valor";
    # a coluna "rotulo" acompanha a linha para verificar que o modo "remover"
    # descarta a linha inteira, não só o valor da coluna com outlier.
    return pd.DataFrame({
        "valor": [10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 1000],
        "rotulo": list("abcdefghijk"),
    })


def test_tratar_valores_fora_de_faixa_modo_limitar_ajusta_sem_remover_linhas():
    df = _data_frame_com_outlier()
    relatorio = {}

    resultado = tratar_valores_fora_de_faixa(df, relatorio, "limitar")

    assert len(resultado) == len(df)
    assert resultado["valor"].max() < 1000
    assert relatorio["outliers_ajustados"] == 1
    assert relatorio["modo_outliers"] == "limitar"


def test_tratar_valores_fora_de_faixa_modo_remover_descarta_linha_inteira():
    df = _data_frame_com_outlier()
    relatorio = {}

    resultado = tratar_valores_fora_de_faixa(df, relatorio, "remover")

    assert len(resultado) == len(df) - 1
    assert 1000 not in resultado["valor"].tolist()
    assert "k" not in resultado["rotulo"].tolist()
    assert relatorio["outliers_ajustados"] == 1
    assert relatorio["modo_outliers"] == "remover"
    assert list(resultado.index) == list(range(len(resultado)))


def test_tratar_valores_fora_de_faixa_modo_invalido_levanta_erro():
    df = _data_frame_com_outlier()

    with pytest.raises(ValueError):
        tratar_valores_fora_de_faixa(df, {}, "modo_desconhecido")


def test_limpar_dados_repassa_modo_outliers_para_remover():
    df = _data_frame_com_outlier()

    df_limpo, relatorio = limpar_dados(df, "remover")

    assert len(df_limpo) == len(df) - 1
    assert relatorio["modo_outliers"] == "remover"


def test_limpar_dados_usa_limitar_como_padrao():
    df = _data_frame_com_outlier()

    df_limpo, relatorio = limpar_dados(df)

    assert len(df_limpo) == len(df)
    assert relatorio["modo_outliers"] == "limitar"
