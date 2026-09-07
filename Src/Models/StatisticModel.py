from dataclasses import dataclass
from typing import List, Optional

@dataclass
class StatisticModel:
    DadosIniciais: List[float]
    Media: float
    DesvioPadrao: float
    id: Optional[int] = None