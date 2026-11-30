# Os 3 tipos de separatriz que a aba "Separatrizes" e o relatório sabem calcular
# (ver separatriz_service.py).
from enum import Enum


class TipoSeparatriz(Enum):
    QUARTIL = "quartil"
    DECIL = "decil"
    PERCENTIL = "percentil"
