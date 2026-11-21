from typing import Protocol


class ModeloEstatisticoProtocol(Protocol):
    dados_iniciais: list[float]
    media: float
    mediana: float
    moda: list[float]
    desvio_padrao: float
    variancia: float
    amplitude: float
    iqr: float
    coeficiente_variacao: float
    assimetria: float
    curtose: float
    id: int | None = None
    


class CalculadoraProtocol(Protocol):
    def calcular_estatisticas(self, numeros: list[float]) -> ModeloEstatisticoProtocol:
        ...
