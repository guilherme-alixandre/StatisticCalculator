from models.frequency_model import FrequenciaModel


def calcular_frequencia_absoluta(valores: list) -> dict:
    frequencia = {}

    for valor in valores:  # percorrer os valores ate acabar
        if valor in frequencia:
            frequencia[valor] += 1  # contar quantas vezes aparece um valor
        else:
            frequencia[valor] = 1  # se não aparecer mais de uma vez sera 1

    return frequencia


def calcular_distribuicao_frequencia(valores: list) -> list[FrequenciaModel]:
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
