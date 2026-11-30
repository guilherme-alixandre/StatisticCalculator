# Tabela de frequência (absoluta/relativa/acumulada) para valores discretos/categóricos e,
# para variáveis contínuas, agrupada em classes pela regra de Sturges.
import math

from interface.variaveis.variables_enum import tipoVariavel
from services.frequency_model import FrequenciaModel


def calcular_frequencia_absoluta(valores: list) -> dict:
    """Conta quantas vezes cada valor distinto aparece na lista."""
    frequencia = {}

    for valor in valores:  # percorrer os valores ate acabar
        if valor in frequencia:
            frequencia[valor] += 1  # contar quantas vezes aparece um valor
        else:
            frequencia[valor] = 1  # se não aparecer mais de uma vez sera 1

    return frequencia


def calcular_distribuicao_frequencia(valores: list) -> list[FrequenciaModel]:
    """Monta a tabela de frequência completa (absoluta, relativa, acumulada) por valor distinto, ordenada."""
    if not valores:
        raise ValueError("A lista não pode ser vazia.")

    frequencia_absoluta = calcular_frequencia_absoluta(valores)
    total = len(valores)
    acumulada = 0

    distribuicao = []

    for valor in sorted(frequencia_absoluta):
        absoluta = frequencia_absoluta[valor]
        relativa = (absoluta / total) * 100
        acumulada += absoluta
        acumulada_relativa = (acumulada / total) * 100

        distribuicao.append(FrequenciaModel(
            valor=valor,
            absoluta=absoluta,
            relativa=relativa,
            acumulada=acumulada,
            acumulada_relativa=acumulada_relativa,
        ))

    return distribuicao


def calcular_numero_classes_sturges(n: int) -> int:
    """Número de classes pela regra de Sturges (k = 1 + log2(n)), usada para agrupar valores contínuos."""
    if n <= 0:
        return 1
    return max(1, math.ceil(1 + math.log2(n)))


def calcular_distribuicao_frequencia_classes(
    valores: list[float], n_classes: int | None = None
) -> list[FrequenciaModel]:
    """Agrupa valores contínuos em `n_classes` intervalos de largura igual (ou pela regra de Sturges)."""
    if not valores:
        raise ValueError("A lista não pode ser vazia.")

    total = len(valores)
    minimo = min(valores)
    maximo = max(valores)
    k = n_classes or calcular_numero_classes_sturges(total)

    amplitude_total = maximo - minimo
    if amplitude_total == 0:
        return [FrequenciaModel(
            valor=f"{minimo:.2f} – {maximo:.2f}",
            absoluta=total,
            relativa=100.0,
            acumulada=total,
            acumulada_relativa=100.0,
            limite_inferior=minimo,
            limite_superior=maximo,
        )]

    largura_classe = amplitude_total / k
    limites = [minimo + i * largura_classe for i in range(k)] + [maximo]

    distribuicao = []
    acumulada = 0

    for indice in range(k):
        limite_inferior = limites[indice]
        limite_superior = limites[indice + 1]
        e_ultima_classe = indice == k - 1

        absoluta = sum(
            1 for valor in valores
            if (limite_inferior <= valor <= limite_superior if e_ultima_classe
                else limite_inferior <= valor < limite_superior)
        )

        relativa = (absoluta / total) * 100
        acumulada += absoluta
        acumulada_relativa = (acumulada / total) * 100

        distribuicao.append(FrequenciaModel(
            valor=f"{limite_inferior:.2f} – {limite_superior:.2f}",
            absoluta=absoluta,
            relativa=relativa,
            acumulada=acumulada,
            acumulada_relativa=acumulada_relativa,
            limite_inferior=limite_inferior,
            limite_superior=limite_superior,
        ))

    return distribuicao


def calcular_distribuicao_frequencia_por_tipo(
    valores: list, tipo: tipoVariavel
) -> list[FrequenciaModel]:
    """Escolhe automaticamente entre frequência simples ou por classes, conforme o tipo da variável."""
    if tipo == tipoVariavel.CONTINUA:
        return calcular_distribuicao_frequencia_classes(valores)
    return calcular_distribuicao_frequencia(valores)
