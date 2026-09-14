from dataclasses import dataclass, field
from pathlib import Path

import pandas as pd

EXTENSOES = {
    ".csv":  pd.read_csv,
    ".xlsx": pd.read_excel,
    ".json": pd.read_json,
    ".tsv":  lambda arq: pd.read_csv(arq, sep="\t"),
    ".txt":  lambda arq: pd.read_csv(arq, sep=None, engine="python")
}


@dataclass
class DadosArquivo:
    titulo_arquivo:  list = field(init=False)
    valores_arquivo: list = field(init=False)
    

class Leitor:
    def __init__(self, arquivo: str | Path):
        self.arquivo = Path(arquivo)

    def pega_extensao(self):
        extensao = self.arquivo.suffix.lower()

        if extensao not in EXTENSOES:
            raise ValueError("Extensão não encontrada")

        return extensao

    

            





