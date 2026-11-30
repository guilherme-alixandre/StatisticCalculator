# Lê um arquivo de entrada em qualquer um dos formatos suportados e devolve sempre
# um DataFrame único, independente do formato de origem.
from pathlib import Path

import pandas as pd

# Cada extensão suportada mapeada para a função do pandas que sabe lê-la.
EXTENSOES = {
    ".csv":  lambda arq: pd.read_csv(arq),
    ".xlsx": lambda arq: pd.read_excel(arq),
    ".json": lambda arq: pd.read_json(arq),
    ".tsv":  lambda arq: pd.read_csv(arq, sep="\t"),
    ".txt":  lambda arq: pd.read_csv(arq, sep=None, engine="python")
}

def ler_arquivo(arquivo: str | Path) -> pd.DataFrame:
    """Ponto de entrada público: recebe um caminho (str ou Path) e devolve o
    DataFrame lido, escolhendo a função de leitura certa pela extensão."""
    arquivo_real = Path(arquivo)

    data_frame = define_data_frame(arquivo_real)

    return data_frame


def define_data_frame(arquivo: Path) -> pd.DataFrame:
    """Resolve a extensão do arquivo em EXTENSOES e aplica a função leitora
    correspondente; levanta ValueError se a extensão não for suportada."""
    extensao = arquivo.suffix.lower()

    if not extensao in EXTENSOES:
        raise ValueError("extensão não suportada")

    funcao_leitora = EXTENSOES[extensao]
    return funcao_leitora(arquivo)



