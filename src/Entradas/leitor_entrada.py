from pathlib import Path

import pandas as pd

EXTENSOES = {
    ".csv":  lambda arq: pd.read_csv(arq),
    ".xlsx": lambda arq: pd.read_excel(arq),
    ".json": lambda arq: pd.read_json(arq),
    ".tsv":  lambda arq: pd.read_csv(arq, sep="\t"),
    ".txt":  lambda arq: pd.read_csv(arq, sep=None, engine="python")
}

def ler_arquivo(arquivo: str | Path):
    arquivo_real = Path(arquivo)

    data_frame = define_data_frame(arquivo_real)
    data_frame = data_frame.fillna("")

    titulos = data_frame.columns.tolist()
    valores = data_frame.values.T.tolist()
    return {
        "titulos": titulos,
        "valores": valores
    }


def define_data_frame(arquivo: Path) -> pd.DataFrame:
    extensao = arquivo.suffix.lower()
    
    if not extensao in EXTENSOES:
        raise ValueError("extensão não suportada")

    funcao_leitora = EXTENSOES[extensao]
    return funcao_leitora(arquivo)
    



