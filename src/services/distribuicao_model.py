# Formato do resultado de distribuicao_service: parâmetros e qualidade do ajuste de uma
# distribuição teórica (Normal/Binomial) aos dados reais.
from dataclasses import dataclass

from interface.variaveis.distribuicao_enum import TipoDistribuicao


@dataclass
class AjusteDistribuicaoModel:
    """Resultado de tentar ajustar uma distribuição teórica a um conjunto de dados."""

    distribuicao: TipoDistribuicao
    parametros: dict[str, float]
    formula: str
    erro_medio_absoluto: float | None
    aplicavel: bool
    motivo: str | None = None
