# Cálculo de quartis/decis/percentis por interpolação linear e localização de um valor
# dentro das faixas que essas separatrizes definem.
import math

from interface.variaveis.separatriz_enum import TipoSeparatriz
from services.separatriz_model import RegiaoSeparatrizModel

# Quantas "fatias" cada tipo de separatriz divide o conjunto de dados.
DIVISOES_POR_TIPO = {
    TipoSeparatriz.QUARTIL: 4,
    TipoSeparatriz.DECIL: 10,
    TipoSeparatriz.PERCENTIL: 100,
}

# Quantidade mínima de valores para a divisão fazer sentido estatisticamente
# (pelo menos um valor por "fatia" da distribuição).
TAMANHO_MINIMO_POR_TIPO = {
    TipoSeparatriz.QUARTIL: 4,
    TipoSeparatriz.DECIL: 10,
    TipoSeparatriz.PERCENTIL: 100,
}


def separatriz_aplicavel(numeros: list[float], tipo: TipoSeparatriz) -> bool:
    """Confere se há valores suficientes para o tipo de separatriz fazer sentido estatisticamente."""
    return len(numeros) >= TAMANHO_MINIMO_POR_TIPO[tipo]


def calcular_percentil(numeros: list[float], percentil: float) -> float:
    """Calcula um percentil por interpolação linear (mesmo método do NumPy)."""
    if not numeros:
        raise ValueError("A lista não pode ser vazia.")
    if not 0 <= percentil <= 100:
        raise ValueError("O percentil deve estar entre 0 e 100.")

    ordenados = sorted(numeros)
    n = len(ordenados)

    if n == 1:
        return float(ordenados[0])

    posicao = (percentil / 100) * (n - 1)
    indice_inferior = math.floor(posicao)
    indice_superior = math.ceil(posicao)

    if indice_inferior == indice_superior:
        return float(ordenados[indice_inferior])

    fracao = posicao - indice_inferior
    return ordenados[indice_inferior] + fracao * (ordenados[indice_superior] - ordenados[indice_inferior])


def calcular_separatrizes(numeros: list[float], tipo: TipoSeparatriz) -> dict[int, float]:
    """Calcula todos os cortes de um tipo (ex.: Q1, Q2, Q3), indexados pela posição (1, 2, 3...)."""
    if not numeros:
        raise ValueError("A lista não pode ser vazia.")

    divisoes = DIVISOES_POR_TIPO[tipo]

    return {
        posicao: calcular_percentil(numeros, (posicao / divisoes) * 100)
        for posicao in range(1, divisoes)
    }


def identificar_regiao(numeros: list[float], valor: float, tipo: TipoSeparatriz) -> RegiaoSeparatrizModel:
    """Localiza em qual intervalo entre duas separatrizes consecutivas um valor informado se encaixa."""
    if not numeros:
        raise ValueError("A lista não pode ser vazia.")

    divisoes = DIVISOES_POR_TIPO[tipo]
    separatrizes = calcular_separatrizes(numeros, tipo)
    limites = [min(numeros)] + [separatrizes[posicao] for posicao in range(1, divisoes)] + [max(numeros)]

    if valor < limites[0]:
        return RegiaoSeparatrizModel(
            tipo, 0, None, limites[0],
            f"Abaixo do menor valor observado ({limites[0]:.2f})",
        )

    if valor > limites[-1]:
        return RegiaoSeparatrizModel(
            tipo, divisoes + 1, limites[-1], None,
            f"Acima do maior valor observado ({limites[-1]:.2f})",
        )

    for indice_regiao in range(divisoes):
        limite_inferior = limites[indice_regiao]
        limite_superior = limites[indice_regiao + 1]
        e_ultima_regiao = indice_regiao == divisoes - 1

        dentro = (
            limite_inferior <= valor <= limite_superior
            if e_ultima_regiao
            else limite_inferior <= valor < limite_superior
        )

        if dentro:
            descricao = (
                f"{indice_regiao + 1}º {tipo.value} "
                f"(entre {limite_inferior:.2f} e {limite_superior:.2f})"
            )
            return RegiaoSeparatrizModel(tipo, indice_regiao + 1, limite_inferior, limite_superior, descricao)

    raise ValueError("Não foi possível localizar a região do valor informado.")
