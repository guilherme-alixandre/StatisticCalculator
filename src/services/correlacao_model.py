from dataclasses import dataclass


@dataclass
class RegressaoLinearModel:
    coeficiente_correlacao: float
    coeficiente_determinacao: float
    intercepto: float
    inclinacao: float
    n: int
    equacao: str
