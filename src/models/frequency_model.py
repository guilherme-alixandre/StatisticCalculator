from dataclasses import dataclass


@dataclass
class FrequenciaModel:
    valor: object
    absoluta: int
    relativa: float
    acumulada: int
    acumulada_relativa: float
