from dataclasses import dataclass


@dataclass
class HeuristicaDeteccaoModel:
    nome: str
    valor_medido: float | None
    referencia: str
    suspeito: bool
    explicacao: str


@dataclass
class RelatorioDeteccaoModel:
    heuristicas: list[HeuristicaDeteccaoModel]
    quantidade_suspeitas: int
    veredito: str
