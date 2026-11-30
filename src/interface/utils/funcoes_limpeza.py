# Limpeza automática aplicada a toda base logo após a leitura, antes de qualquer
# cálculo: remove duplicados, preenche valores faltantes e ajusta outliers.
import pandas as pd


def limpar_dados(data_frame: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """Executa as três etapas de limpeza em sequência e devolve o DataFrame limpo
    junto com um relatório (contagens de cada ajuste feito)."""
    relatorio = {}

    df_limpo = remover_duplicados(data_frame, relatorio)
    df_limpo = tratar_valores_faltantes(df_limpo, relatorio)
    df_limpo = tratar_valores_fora_de_faixa(df_limpo, relatorio)

    return df_limpo, relatorio


def remover_duplicados(data_frame: pd.DataFrame, relatorio: dict) -> pd.DataFrame:
    """Remove linhas inteiramente duplicadas e registra quantas foram removidas."""
    linhas_antes = len(data_frame)
    df_sem_duplicados = data_frame.drop_duplicates()

    relatorio["duplicados_removidos"] = linhas_antes - len(df_sem_duplicados)
    return df_sem_duplicados


def tratar_valores_faltantes(data_frame: pd.DataFrame, relatorio: dict) -> pd.DataFrame:
    """Preenche valores faltantes: mediana para colunas numéricas, moda (ou
    "Desconhecido" se não houver moda) para colunas categóricas."""
    df = data_frame.copy()
    total_faltantes = int(df.isnull().to_numpy().sum())

    colunas_numericas = df.select_dtypes(include="number").columns
    colunas_categoricas = df.select_dtypes(exclude="number").columns

    for coluna in colunas_numericas:
        mediana = df[coluna].median()
        df[coluna] = df[coluna].fillna(mediana)

    for coluna in colunas_categoricas:
        moda = df[coluna].mode()
        valor_moda = moda.iloc[0] if not moda.empty else "Desconhecido"
        df[coluna] = df[coluna].fillna(valor_moda)

    relatorio["valores_faltantes_tratados"] = total_faltantes
    return df


def tratar_valores_fora_de_faixa(data_frame: pd.DataFrame, relatorio: dict) -> pd.DataFrame:
    """Ajusta (clip) outliers de colunas numéricas para os limites da regra do IQR
    (Q1-1,5·IQR e Q3+1,5·IQR), em vez de removê-los."""
    df = data_frame.copy()
    colunas_numericas = df.select_dtypes(include="number").columns
    total_ajustados = 0

    for coluna in colunas_numericas:
        q1 = df[coluna].quantile(0.25)
        q3 = df[coluna].quantile(0.75)
        iqr = q3 - q1

        limite_inferior = q1 - 1.5 * iqr
        limite_superior = q3 + 1.5 * iqr

        fora_da_faixa = (df[coluna] < limite_inferior) | (df[coluna] > limite_superior)
        total_ajustados += int(fora_da_faixa.sum())

        df[coluna] = df[coluna].clip(lower=limite_inferior, upper=limite_superior)

    relatorio["outliers_ajustados"] = total_ajustados
    return df

