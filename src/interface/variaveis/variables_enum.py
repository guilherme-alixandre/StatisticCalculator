# Os 5 tipos de coluna que o sistema reconhece — usados por todo o projeto para decidir
# quais cálculos e gráficos se aplicam a cada coluna (ver variable_type_service.py).
from enum import Enum


class tipoVariavel(Enum):
    NOMINAL = "Qualitativa Nominal"
    ORDINAL = "Qualitativa Ordinal"
    DISCRETA = "Quantitativa Discreta"
    CONTINUA = "Quantitativa Contínua"
    BINARIA = "Binária"

