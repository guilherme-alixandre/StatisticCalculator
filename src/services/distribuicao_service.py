# Ajuste de distribuição Normal e Binomial pelo método dos momentos (sem testes de aderência
# formais) e escolha automática de qual ajustar conforme o tipo da variável.
import math

from interface.variaveis.distribuicao_enum import TipoDistribuicao
from interface.variaveis.variables_enum import tipoVariavel
from services import frequency_service
from services.distribuicao_model import AjusteDistribuicaoModel
from services.statistic_service import calcular_desvio_da_variancia, calcular_media, calcular_variancia

N_MINIMO_AJUSTE_NORMAL = 8
N_MINIMO_AJUSTE_BINOMIAL = 10
LIMITE_VALORES_DISTINTOS_FALLBACK_NORMAL = 10


def _normal_cdf(x: float, mu: float, sigma: float) -> float:
    """Função de distribuição acumulada da Normal(mu, sigma) em x."""
    if sigma == 0:
        return 1.0 if x >= mu else 0.0
    return 0.5 * (1 + math.erf((x - mu) / (sigma * math.sqrt(2))))


def _erro_medio_absoluto_normal(valores: list[float], mu: float, sigma: float) -> float:
    """Compara, classe a classe, a frequência observada com a área teórica da Normal ajustada."""
    if sigma == 0:
        return 0.0

    classes = frequency_service.calcular_distribuicao_frequencia_classes(valores)
    erros = [
        abs((item.relativa / 100) - (_normal_cdf(item.limite_superior, mu, sigma) - _normal_cdf(item.limite_inferior, mu, sigma)))
        for item in classes
    ]

    return (sum(erros) / len(erros)) * 100 if erros else 0.0


def ajustar_normal(valores: list[float]) -> AjusteDistribuicaoModel:
    """Ajusta uma Normal(media, desvio) aos dados pelo método dos momentos."""
    if len(valores) < N_MINIMO_AJUSTE_NORMAL:
        return AjusteDistribuicaoModel(
            distribuicao=TipoDistribuicao.NORMAL,
            parametros={},
            formula="",
            erro_medio_absoluto=None,
            aplicavel=False,
            motivo=f"menos de {N_MINIMO_AJUSTE_NORMAL} valores para ajustar uma Normal",
        )

    media = calcular_media(valores)
    sigma = calcular_desvio_da_variancia(calcular_variancia(valores, media))

    formula = f"f(x) = 1/({sigma:.2f}·√(2π)) · exp(-(x-{media:.2f})²/(2·{sigma:.2f}²))"
    erro = _erro_medio_absoluto_normal(valores, media, sigma)

    return AjusteDistribuicaoModel(
        distribuicao=TipoDistribuicao.NORMAL,
        parametros={"mu": media, "sigma": sigma},
        formula=formula,
        erro_medio_absoluto=erro,
        aplicavel=True,
    )


def estimar_binomial_por_momentos(valores: list[float]) -> tuple[int, float] | None:
    """Estima n e p da Binomial a partir de média/variância; None se a estimativa não for plausível."""
    media = calcular_media(valores)
    if media == 0:
        return None

    variancia = calcular_variancia(valores, media)
    p_hat = 1 - variancia / media
    if not 0 < p_hat < 1:
        return None

    n_hat = round(media / p_hat)
    if n_hat <= 0 or n_hat < max(valores) or n_hat >= 1000:
        return None

    return n_hat, p_hat


def binomial_aplicavel(valores: list[float]) -> bool:
    """Confere os pré-requisitos de uma Binomial: inteiros não-negativos, subdispersos (variância < média)."""
    if len(valores) < N_MINIMO_AJUSTE_BINOMIAL:
        return False
    if any(v < 0 or v != int(v) for v in valores):
        return False

    media = calcular_media(valores)
    variancia = calcular_variancia(valores, media)
    if variancia >= media:
        return False

    return estimar_binomial_por_momentos(valores) is not None


def _erro_medio_absoluto_binomial(valores: list[float], n_hat: int, p_hat: float) -> float:
    """Compara, valor a valor, a frequência observada com a probabilidade teórica da Binomial ajustada."""
    frequencia_absoluta = frequency_service.calcular_frequencia_absoluta(valores)
    total = len(valores)

    erros = []
    for valor, absoluta in frequencia_absoluta.items():
        relativa = absoluta / total
        p_teorica = math.comb(n_hat, int(valor)) * p_hat ** valor * (1 - p_hat) ** (n_hat - valor)
        erros.append(abs(relativa - p_teorica))

    return (sum(erros) / len(erros)) * 100 if erros else 0.0


def ajustar_binomial(valores: list[float]) -> AjusteDistribuicaoModel:
    """Ajusta uma Binomial(n, p) aos dados pelo método dos momentos, se aplicável."""
    if not binomial_aplicavel(valores):
        return AjusteDistribuicaoModel(
            distribuicao=TipoDistribuicao.BINOMIAL,
            parametros={},
            formula="",
            erro_medio_absoluto=None,
            aplicavel=False,
            motivo="dados não compatíveis com uma Binomial (esperado: inteiros não-negativos e subdispersos)",
        )

    n_hat, p_hat = estimar_binomial_por_momentos(valores)

    formula = f"P(X=k) = C({n_hat},k)·{p_hat:.2f}^k·(1-{p_hat:.2f})^({n_hat}-k)"
    erro = _erro_medio_absoluto_binomial(valores, n_hat, p_hat)

    return AjusteDistribuicaoModel(
        distribuicao=TipoDistribuicao.BINOMIAL,
        parametros={"n": n_hat, "p": p_hat},
        formula=formula,
        erro_medio_absoluto=erro,
        aplicavel=True,
    )


def sugerir_distribuicao(valores: list[float], tipo: tipoVariavel) -> AjusteDistribuicaoModel | None:
    """Escolhe automaticamente qual distribuição ajustar (Normal/Binomial) conforme o tipo da variável."""
    if tipo not in (tipoVariavel.DISCRETA, tipoVariavel.CONTINUA):
        return None

    if tipo == tipoVariavel.CONTINUA:
        return ajustar_normal(valores)

    if binomial_aplicavel(valores):
        return ajustar_binomial(valores)

    if len(set(valores)) > LIMITE_VALORES_DISTINTOS_FALLBACK_NORMAL:
        ajuste = ajustar_normal(valores)
        if ajuste.aplicavel:
            ajuste.formula = f"(aproximação Normal — variável discreta com muitos valores distintos) {ajuste.formula}"
        return ajuste

    return AjusteDistribuicaoModel(
        distribuicao=TipoDistribuicao.BINOMIAL,
        parametros={},
        formula="",
        erro_medio_absoluto=None,
        aplicavel=False,
        motivo="poucos valores distintos para ajuste de distribuição",
    )
