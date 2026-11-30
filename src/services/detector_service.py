# Heurísticas simples (sem testes estatísticos formais) que indicam possível fabricação
# manual dos dados, em vez de medição/coleta real — cada uma reporta um indício isolado,
# e detectar_dados_artificiais() agrega todas em um veredito.
import math

from interface.variaveis.variables_enum import tipoVariavel
from services.correlacao_service import calcular_correlacao_pearson
from services.detector_model import HeuristicaDeteccaoModel, RelatorioDeteccaoModel
from services.statistic_service import calcular_assimetria, calcular_curtose, calcular_media

# Frequência esperada de cada primeiro dígito (1-9) segundo a Lei de Benford.
FREQUENCIA_BENFORD = {d: math.log10(1 + 1 / d) for d in range(1, 10)}
# Valores "redondos" de correlação (múltiplos de 0.05) usados como referência de suspeita.
VALORES_REDONDOS_CORRELACAO = [c / 20 for c in range(-20, 21)]


def _primeiro_digito(valor: float) -> int:
    """Primeiro dígito significativo de `valor` (via notação científica)."""
    return int(f"{abs(valor):.6e}"[0])


def _digito_final(valor: float) -> int:
    """Último dígito de `valor` — a parte inteira se for inteiro, senão a primeira casa decimal."""
    absoluto = abs(valor)
    if absoluto == int(absoluto):
        return int(absoluto) % 10
    return int(round(absoluto * 10)) % 10


def heuristica_lei_benford(valores: list[float]) -> HeuristicaDeteccaoModel:
    """Compara a distribuição do 1º dígito dos dados com a Lei de Benford (padrão de números reais)."""
    nome = "Lei de Benford (1º dígito)"
    validos = [v for v in valores if v != 0]
    n = len(validos)

    if n < 50:
        return HeuristicaDeteccaoModel(nome, None, "requer n>=50", False, "amostra pequena demais para aplicar Benford")

    minimo, maximo = min(abs(v) for v in validos), max(abs(v) for v in validos)
    if minimo == 0 or math.log10(maximo / minimo) < 2:
        return HeuristicaDeteccaoModel(
            nome, None, "requer ≥2 ordens de grandeza", False, "dados não cobrem ordens de grandeza suficientes"
        )

    contagem = {d: 0 for d in range(1, 10)}
    for v in validos:
        contagem[_primeiro_digito(v)] += 1

    mad = sum(abs(contagem[d] / n - FREQUENCIA_BENFORD[d]) for d in range(1, 10)) / 9
    suspeito = mad > 0.015

    return HeuristicaDeteccaoModel(
        nome, mad, "MAD > 0.015 (padrão Nigrini)", suspeito,
        f"desvio médio absoluto da distribuição de Benford: {mad:.4f}",
    )


def heuristica_ultimo_digito(valores: list[float]) -> HeuristicaDeteccaoModel:
    """Verifica se os dígitos finais são uniformes demais (indício de números "inventados")."""
    nome = "Uniformidade do último dígito"
    n = len(valores)

    if n < 10:
        return HeuristicaDeteccaoModel(nome, None, "requer n>=10", False, "amostra pequena demais para avaliar")

    contagem = {d: 0 for d in range(10)}
    for v in valores:
        contagem[_digito_final(v)] += 1

    frequencias = [contagem[d] / n for d in range(10)]
    amplitude = max(frequencias) - min(frequencias)
    suspeito = amplitude > 0.15

    return HeuristicaDeteccaoModel(
        nome, amplitude, "amplitude > 0.15 (esperado ~10% por dígito)", suspeito,
        f"amplitude entre a frequência mais alta e mais baixa dos dígitos finais: {amplitude:.3f}",
    )


def heuristica_valores_redondos(valores: list[float], tipo: tipoVariavel) -> HeuristicaDeteccaoModel:
    """Mede a proporção de valores inteiros (.0) em uma variável contínua — excesso é suspeito."""
    nome = "Proporção de valores redondos"

    if tipo != tipoVariavel.CONTINUA:
        return HeuristicaDeteccaoModel(nome, None, "aplicável só a variável contínua", False, "não aplicável a este tipo de variável")

    n = len(valores)
    if n == 0:
        return HeuristicaDeteccaoModel(nome, None, "sem dados", False, "sem dados para avaliar")

    proporcao = sum(1 for v in valores if v == round(v)) / n
    suspeito = proporcao > 0.4

    return HeuristicaDeteccaoModel(
        nome, proporcao, "limiar 40%", suspeito,
        f"{proporcao * 100:.1f}% dos valores terminam em .0 — esperado baixo para medições contínuas reais",
    )


def heuristica_assimetria_curtose_zero(valores: list[float]) -> HeuristicaDeteccaoModel:
    """Assimetria e curtose perto demais de zero sugerem uma Normal "perfeita demais" para ser real."""
    nome = "Assimetria/curtose suspeitosamente perto de zero"
    n = len(valores)

    if n < 30:
        return HeuristicaDeteccaoModel(nome, None, "requer n>=30", False, "amostra pequena demais para avaliar")

    media = calcular_media(valores)
    assimetria = calcular_assimetria(valores, media)
    curtose = calcular_curtose(valores, media)
    suspeito = abs(assimetria) < 0.1 and abs(curtose) < 0.3

    explicacao = (
        f"assimetria={assimetria:.3f}, curtose={curtose:.3f} — "
        + ("padrão típico de dados gerados por uma Normal \"perfeita\"" if suspeito else "dentro do esperado para dados reais")
    )

    return HeuristicaDeteccaoModel(nome, assimetria, "|assimetria|<0.1 e |curtose|<0.3", suspeito, explicacao)


def heuristica_baixa_cardinalidade(valores: list[float], tipo: tipoVariavel) -> HeuristicaDeteccaoModel:
    """Poucos valores distintos em uma variável contínua é atípico para medições reais."""
    nome = "Baixa cardinalidade para variável contínua"

    if tipo != tipoVariavel.CONTINUA:
        return HeuristicaDeteccaoModel(nome, None, "aplicável só a variável contínua", False, "não aplicável a este tipo de variável")

    n = len(valores)
    if n == 0:
        return HeuristicaDeteccaoModel(nome, None, "sem dados", False, "sem dados para avaliar")

    razao = len(set(valores)) / n
    suspeito = razao < 0.5

    return HeuristicaDeteccaoModel(
        nome, razao, "limiar 50%", suspeito,
        f"{razao * 100:.1f}% dos valores são únicos — esperado alto para dados contínuos reais",
    )


def heuristica_correlacao_exata(x: list[float], y: list[float]) -> HeuristicaDeteccaoModel:
    """Correlação batendo quase exatamente em um valor redondo (ex. 0.70) sugere um alvo imposto, não medido."""
    nome = "Correlação batendo em valor redondo"
    r = calcular_correlacao_pearson(x, y)
    menor_distancia = min(abs(r - c) for c in VALORES_REDONDOS_CORRELACAO)
    suspeito = menor_distancia < 0.005 and abs(r) > 0.3

    return HeuristicaDeteccaoModel(
        nome, r, "distância a valor redondo < 0.005 e |r| > 0.3", suspeito,
        f"r={r:.4f}, distância ao valor redondo mais próximo={menor_distancia:.4f}",
    )


def detectar_dados_artificiais(
    valores: list[float], tipo: tipoVariavel, par_para_correlacao: tuple[list[float], list[float]] | None = None
) -> RelatorioDeteccaoModel:
    """Roda todas as heurísticas aplicáveis e resume o resultado em um veredito único."""
    heuristicas = [
        heuristica_lei_benford(valores),
        heuristica_ultimo_digito(valores),
        heuristica_valores_redondos(valores, tipo),
        heuristica_assimetria_curtose_zero(valores),
        heuristica_baixa_cardinalidade(valores, tipo),
    ]

    if par_para_correlacao is not None:
        x, y = par_para_correlacao
        heuristicas.append(heuristica_correlacao_exata(x, y))

    quantidade_suspeitas = sum(1 for h in heuristicas if h.suspeito)

    if quantidade_suspeitas == 0:
        veredito = "nenhum indício forte de dados artificiais"
    elif quantidade_suspeitas <= 2:
        veredito = "leve indício, revisar"
    else:
        veredito = "forte indício de dados artificiais"

    return RelatorioDeteccaoModel(heuristicas, quantidade_suspeitas, veredito)
