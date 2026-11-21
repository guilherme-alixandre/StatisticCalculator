METODOLOGIA_TEXTOS: dict[str, str] = {
    "estatisticas_descritivas": (
        "Estatísticas descritivas: média (soma/n), mediana, moda (valor(es) mais frequente(s)), "
        "variância amostral (Σ(x-x̄)²/(n-1)), desvio padrão (√variância), amplitude (máx-mín), "
        "IQR (percentil interpolado 75 - percentil interpolado 25), coeficiente de variação "
        "(desvio/média·100), assimetria (coeficiente de Fisher-Pearson ajustado) e curtose "
        "(curtose em excesso ajustada)."
    ),
    "frequencias": (
        "Frequência absoluta (contagem de cada valor), relativa (absoluta/n·100), acumulada "
        "(soma progressiva da absoluta) e acumulada relativa. Para variável contínua, os valores "
        "são agrupados em intervalos de classe pela regra de Sturges (k = 1 + log2(n) classes de "
        "largura igual, cobrindo de mín a máx)."
    ),
    "separatrizes": (
        "Quartis, decis e percentis calculados por interpolação linear (mesmo método do NumPy): "
        "posição = (p/100)·(n-1) no vetor ordenado; o valor é interpolado entre os dois elementos "
        "adjacentes a essa posição. A consulta de região localiza em qual intervalo entre duas "
        "separatrizes consecutivas um valor informado se encaixa."
    ),
    "distribuicao": (
        "Ajuste de distribuição por método dos momentos, sem testes de aderência formais "
        "(nem Kolmogorov-Smirnov, nem qui-quadrado): Normal (μ=média, σ=desvio padrão) para "
        "variáveis contínuas; Binomial (n,p estimados a partir de média e variância) para "
        "variáveis discretas subdispersas. O erro médio de aderência exibido é uma comparação "
        "informal entre frequência observada e teórica, não um teste de hipótese."
    ),
    "correlacao_regressao": (
        "Correlação de Pearson (r = Σ((x-x̄)(y-ȳ)) / √(Σ(x-x̄)²·Σ(y-ȳ)²)) e regressão linear "
        "simples por mínimos quadrados (Y = b0 + b1·X), com coeficiente de determinação R²=r²."
    ),
    "gerador": (
        "Geração de dados artificiais univariados via Normal(média,desvio) — parâmetros informados "
        "ou preservados do original — ou via reamostragem (bootstrap) com ruído gaussiano pequeno "
        "somado a cada valor reamostrado. Geração bivariada por decomposição de Cholesky: a partir "
        "de duas normais padrão independentes Z1,Z2, calcula-se X=μx+σx·Z1 e "
        "Y=μy+σy·(r·Z1+√(1-r²)·Z2), produzindo um par com médias, desvios e correlação alvo "
        "aproximados."
    ),
    "detector": (
        "Detector de dados artificiais com 6 heurísticas simples (sem testes estatísticos formais): "
        "Lei de Benford no primeiro dígito significativo, uniformidade do último dígito, proporção "
        "de valores \"redondos\", assimetria/curtose suspeitosamente próximas de zero, correlação "
        "batendo exatamente em um valor redondo, e baixa cardinalidade para variável contínua. "
        "Cada heurística reporta o valor medido, o limiar de referência e uma explicação textual."
    ),
}
