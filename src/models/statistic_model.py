from dataclasses import dataclass


@dataclass
class StatisticModel:
    dados_iniciais: list[float]
    media: float
    desvio_padrao: float
    id: int | None = None
