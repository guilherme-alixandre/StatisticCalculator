from dataclasses import dataclass


@dataclass
class ModeloEstatistico:
    dados_iniciais: list[float]
    media: float
    mediana: float
    moda: list[float]
    desvio_padrao: float
    variancia: float
    amplitude: float
    iqr: float
    coeficiente_variacao: float
    assimetria: float = 0.0
    curtose: float = 0.0
    id: int | None = None
