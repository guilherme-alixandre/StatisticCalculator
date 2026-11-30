# As 2 distribuições teóricas que o sistema sabe ajustar aos dados de uma coluna
# quantitativa (ver distribuicao_service.py).
from enum import Enum


class TipoDistribuicao(Enum):
    NORMAL = "Normal"
    BINOMIAL = "Binomial"
