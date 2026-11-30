# Formato do resultado de correlacao_service: correlação de Pearson + regressão linear simples.
from dataclasses import dataclass


@dataclass
class RegressaoLinearModel:
    """Resultado de uma regressão linear simples (Y = intercepto + inclinacao·X) com r e R²."""

    coeficiente_correlacao: float
    coeficiente_determinacao: float
    intercepto: float
    inclinacao: float
    n: int
    equacao: str
