from dataclasses import dataclass

from enums.separatriz_enum import TipoSeparatriz


@dataclass
class RegiaoSeparatrizModel:
    tipo: TipoSeparatriz
    regiao: int
    limite_inferior: float | None
    limite_superior: float | None
    descricao: str
