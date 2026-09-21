from dataclasses import dataclass


@dataclass
class StatisticModel:
    dados_iniciais: list[float]
    media: float
    mediana: float
    moda: list[float] 
    desvio_padrao: float
    variancia: float
    amplitude: float 
    iqr: float
    coeficiente_variacao: float
    id: int | None = None
