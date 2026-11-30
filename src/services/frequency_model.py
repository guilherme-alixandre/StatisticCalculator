# Formato de uma linha da tabela de frequência produzida por frequency_service.
from dataclasses import dataclass


@dataclass
class FrequenciaModel:
    """Uma linha da tabela de frequência: um valor (ou faixa de classe) e suas contagens."""

    valor: object
    absoluta: int
    relativa: float
    acumulada: int
    acumulada_relativa: float
    limite_inferior: float | None = None
    limite_superior: float | None = None
