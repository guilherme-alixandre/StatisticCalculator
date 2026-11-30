# Correlação de Pearson e regressão linear simples entre duas variáveis numéricas.
import math

from services.correlacao_model import RegressaoLinearModel


def _validar_pares(x: list[float], y: list[float]) -> None:
    """Garante que X e Y têm o mesmo tamanho e pares suficientes para o cálculo fazer sentido."""
    if len(x) != len(y):
        raise ValueError("As listas X e Y devem ter o mesmo tamanho.")
    if len(x) < 3:
        raise ValueError("São necessários pelo menos 3 pares de valores.")


def calcular_correlacao_pearson(x: list[float], y: list[float]) -> float:
    """Coeficiente de correlação de Pearson (r): grau e direção da associação linear entre X e Y."""
    _validar_pares(x, y)

    n = len(x)
    media_x = sum(x) / n
    media_y = sum(y) / n

    soma_produtos = sum((xi - media_x) * (yi - media_y) for xi, yi in zip(x, y))
    soma_quadrados_x = sum((xi - media_x) ** 2 for xi in x)
    soma_quadrados_y = sum((yi - media_y) ** 2 for yi in y)

    denominador = math.sqrt(soma_quadrados_x * soma_quadrados_y)
    if denominador == 0:
        raise ValueError("X ou Y não podem ser constantes.")

    return soma_produtos / denominador


def calcular_regressao_linear(x: list[float], y: list[float]) -> RegressaoLinearModel:
    """Ajusta a reta Y = b0 + b1·X por mínimos quadrados e devolve o modelo completo (com r e R²)."""
    _validar_pares(x, y)

    n = len(x)
    media_x = sum(x) / n
    media_y = sum(y) / n

    soma_produtos = sum((xi - media_x) * (yi - media_y) for xi, yi in zip(x, y))
    soma_quadrados_x = sum((xi - media_x) ** 2 for xi in x)

    if soma_quadrados_x == 0:
        raise ValueError("X não pode ser constante.")

    inclinacao = soma_produtos / soma_quadrados_x
    intercepto = media_y - inclinacao * media_x

    r = calcular_correlacao_pearson(x, y)
    r2 = r ** 2

    equacao = f"Y = {intercepto:.4f} + {inclinacao:.4f}·X"

    return RegressaoLinearModel(
        coeficiente_correlacao=r,
        coeficiente_determinacao=r2,
        intercepto=intercepto,
        inclinacao=inclinacao,
        n=n,
        equacao=equacao,
    )


def prever_y(modelo: RegressaoLinearModel, valor_x: float) -> float:
    """Aplica a equação da reta ajustada a um novo valor de X."""
    return modelo.intercepto + modelo.inclinacao * valor_x


def interpretar_forca_correlacao(r: float) -> str:
    """Classifica |r| em uma faixa de intensidade (fraca/moderada/forte/...) com o sinal da correlação."""
    modulo = abs(r)
    sinal = "positiva" if r > 0 else "negativa" if r < 0 else ""

    if modulo < 0.1:
        intensidade = "nenhuma ou muito fraca"
    elif modulo < 0.3:
        intensidade = "fraca"
    elif modulo < 0.5:
        intensidade = "moderada"
    elif modulo < 0.7:
        intensidade = "forte"
    elif modulo < 0.9:
        intensidade = "muito forte"
    else:
        intensidade = "quase perfeita"

    return f"{intensidade} {sinal}".strip()
