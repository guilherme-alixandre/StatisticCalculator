# Classifica automaticamente o tipo de cada coluna de um DataFrame — essa classificação
# direciona quais cálculos e gráficos o resto do sistema aplica a cada coluna.
import pandas as pd

from interface.variaveis.variables_enum import tipoVariavel


def variable_type(data_frame: pd.DataFrame, colunas_ordinais: list[str]) -> dict:
    """Classifica cada coluna de `data_frame` em um `tipoVariavel`: colunas em
    `colunas_ordinais` (informadas pelo usuário) viram ORDINAL; as demais são
    decididas pela quantidade de valores distintos e pelo dtype do pandas."""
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
