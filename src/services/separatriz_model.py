# Formato do resultado de separatriz_service.identificar_regiao.
from dataclasses import dataclass

from interface.variaveis.separatriz_enum import TipoSeparatriz


@dataclass
class RegiaoSeparatrizModel:
    """Descreve em qual região (entre quais limites) um valor consultado se encaixa."""

    tipo: TipoSeparatriz
    regiao: int
    limite_inferior: float | None
    limite_superior: float | None
    descricao: str
