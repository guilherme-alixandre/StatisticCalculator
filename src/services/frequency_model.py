from dataclasses import dataclass


@dataclass
class FrequenciaModel:
    valor: object
    absoluta: int
    relativa: float
    acumulada: int
    acumulada_relativa: float
    limite_inferior: float | None = None
    limite_superior: float | None = None
