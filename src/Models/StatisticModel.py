from dataclasses import dataclass


@dataclass
class StatisticModel:
    DadosIniciais: list[float]
    Media: float
    DesvioPadrao: float
    id: int | None = None
