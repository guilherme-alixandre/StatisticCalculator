# Limpeza automática aplicada a toda base logo após a leitura, antes de qualquer
# cálculo: remove duplicados, preenche valores faltantes e ajusta outliers.
import pandas as pd

# Os dois modos de tratamento de outliers que o usuário escolhe na aba "Entrada
# por Arquivo" (ver MainView._criar_aba_arquivo / MainPresenter.processar_entrada_arquivo).
MODO_OUTLIERS_LIMITAR = "limitar"
MODO_OUTLIERS_REMOVER = "remover"
MODOS_OUTLIERS_VALIDOS = (MODO_OUTLIERS_LIMITAR, MODO_OUTLIERS_REMOVER)


def limpar_dados(data_frame: pd.DataFrame, modo_outliers: str = MODO_OUTLIERS_LIMITAR) -> tuple[pd.DataFrame, dict]:
    """Executa as três etapas de limpeza em sequência e devolve o DataFrame limpo
    junto com um relatório (contagens de cada ajuste feito). `modo_outliers` decide
    se valores fora de faixa são limitados (clip) ou removidos (linha inteira)."""
    relatorio = {}

    df_limpo = remover_duplicados(data_frame, relatorio)
    df_limpo = tratar_valores_faltantes(df_limpo, relatorio)
    df_limpo = tratar_valores_fora_de_faixa(df_limpo, relatorio, modo_outliers)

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


def tratar_valores_fora_de_faixa(
    data_frame: pd.DataFrame, relatorio: dict, modo: str = MODO_OUTLIERS_LIMITAR
) -> pd.DataFrame:
    """Trata outliers de colunas numéricas identificados pela regra do IQR
    (Q1-1,5·IQR e Q3+1,5·IQR). No modo "limitar" (padrão), os valores fora da
    faixa são ajustados (clip) para o limite mais próximo, sem descartar nenhuma
    linha. No modo "remover", a linha inteira é descartada caso qualquer uma de
    suas colunas numéricas tenha um valor fora da faixa."""
    if modo not in MODOS_OUTLIERS_VALIDOS:
        raise ValueError(f"Modo de tratamento de outliers inválido: {modo!r}")

    df = data_frame.copy()
    colunas_numericas = df.select_dtypes(include="number").columns

    if modo == MODO_OUTLIERS_REMOVER:
        linhas_fora_da_faixa = pd.Series(False, index=df.index)
        for coluna in colunas_numericas:
            limite_inferior, limite_superior = _limites_iqr(df[coluna])
            linhas_fora_da_faixa |= (df[coluna] < limite_inferior) | (df[coluna] > limite_superior)

        relatorio["outliers_ajustados"] = int(linhas_fora_da_faixa.sum())
        relatorio["modo_outliers"] = MODO_OUTLIERS_REMOVER
        return df.loc[~linhas_fora_da_faixa].reset_index(drop=True)

    total_ajustados = 0
    for coluna in colunas_numericas:
        limite_inferior, limite_superior = _limites_iqr(df[coluna])

        fora_da_faixa = (df[coluna] < limite_inferior) | (df[coluna] > limite_superior)
        total_ajustados += int(fora_da_faixa.sum())

        df[coluna] = df[coluna].clip(lower=limite_inferior, upper=limite_superior)

    relatorio["outliers_ajustados"] = total_ajustados
    relatorio["modo_outliers"] = MODO_OUTLIERS_LIMITAR
    return df


def _limites_iqr(serie: pd.Series) -> tuple[float, float]:
    # Regra de Tukey: valores abaixo de Q1-1,5·IQR ou acima de Q3+1,5·IQR são outliers.
    q1 = serie.quantile(0.25)
    q3 = serie.quantile(0.75)
    iqr = q3 - q1
    return q1 - 1.5 * iqr, q3 + 1.5 * iqr

