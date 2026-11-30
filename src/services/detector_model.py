# Formato dos resultados produzidos por detector_service: cada heurística isolada e o
# agregado de todas elas para uma coluna.
from dataclasses import dataclass


@dataclass
class HeuristicaDeteccaoModel:
    """Resultado de uma heurística de detecção aplicada a uma coluna: valor medido vs. referência."""

    nome: str
    valor_medido: float | None
    referencia: str
    suspeito: bool
    explicacao: str


@dataclass
class RelatorioDeteccaoModel:
    """Agrega todas as heurísticas aplicadas a uma coluna em um veredito final."""

    heuristicas: list[HeuristicaDeteccaoModel]
    quantidade_suspeitas: int
    veredito: str
