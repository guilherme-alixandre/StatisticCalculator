# Protocols (interfaces estruturais) que definem o contrato esperado do "service" de cálculo
# estatístico injetado no MainPresenter — permite trocar a implementação sem acoplar o
# presenter a uma classe concreta (duck typing verificado estruturalmente).
from typing import Protocol


class ModeloEstatisticoProtocol(Protocol):
    """Formato esperado do resultado de um cálculo de estatísticas (ver services.statistic_model.ModeloEstatistico)."""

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
    """Formato esperado de um serviço capaz de calcular estatísticas a partir de uma lista de números."""

    def calcular_estatisticas(self, numeros: list[float]) -> ModeloEstatisticoProtocol:
        ...
