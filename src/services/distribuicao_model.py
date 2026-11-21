from dataclasses import dataclass

from interface.variaveis.distribuicao_enum import TipoDistribuicao


@dataclass
class AjusteDistribuicaoModel:
    distribuicao: TipoDistribuicao
    parametros: dict[str, float]
    formula: str
    erro_medio_absoluto: float | None
    aplicavel: bool
    motivo: str | None = None
