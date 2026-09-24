import pandas as pd

from interface.variaveis.variables_enum import tipoVariavel


def variable_type(data_frame: pd.DataFrame, colunas_ordinais: list[str]) -> dict:
    classificacao_colunas = {}

    for coluna in data_frame.columns:
        serie = data_frame[coluna]

        if coluna in colunas_ordinais:
            classificacao_colunas[coluna] = tipoVariavel.ORDINAL

        elif serie.nunique() == 2:
            classificacao_colunas[coluna] = tipoVariavel.BINARIA

        elif pd.api.types.is_float_dtype(serie):
            classificacao_colunas[coluna] = tipoVariavel.CONTINUA

        elif pd.api.types.is_numeric_dtype(serie):
            classificacao_colunas[coluna] = tipoVariavel.DISCRETA

        else:
            classificacao_colunas[coluna] = tipoVariavel.NOMINAL

    return classificacao_colunas
