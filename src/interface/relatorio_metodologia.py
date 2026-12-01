# Dados estáticos (não é lógica de cálculo) usados por main_presenter.py para montar a
# seção de metodologia do relatório final: título, explicação em linguagem simples e
# fórmula/lógica de cada um dos 15 tópicos do enunciado do trabalho, mais a extração do
# código-fonte real das funções que implementam cada tópico.
import inspect
from typing import Callable

from interface.utils import funcoes_limpeza, leitor_entrada
from interface.variaveis import variable_type_service
from services import (
    correlacao_service,
    detector_service,
    distribuicao_service,
    frequency_service,
    gerador_service,
    grafico_service,
    separatriz_service,
    statistic_service,
)

# As chaves abaixo seguem, de propósito, a mesma ordem e os mesmos 15 itens numerados do
# enunciado do trabalho (8 da prévia + 7 da versão final) — cada um documentado como um
# tópico próprio da metodologia, em vez de agrupados por conveniência interna do código.

TITULOS_METODOLOGIA: dict[str, str] = {
    "leitura_arquivos": "Prévia 1) Leitura de Arquivos",
    "tipos_variaveis": "Prévia 2) Tipos de Variáveis",
    "limpeza": "Prévia 3) Limpeza Básica dos Dados",
    "frequencias": "Prévia 4) Frequências",
    "tendencias_centrais": "Prévia 5) Tendências Centrais",
    "separatrizes": "Prévia 6) Separatrizes (Quartis, Decis e Percentis)",
    "dispersao": "Prévia 7) Dispersão",
    "graficos": "Prévia 8) Gráficos",
    "distribuicao": "Final 1) Distribuições Ajustadas",
    "assimetria_curtose": "Final 2) Assimetria e Curtose",
    "correlacao_regressao": "Final 3) Correlação e Regressão",
    "gerador_univariado": "Final 4) Gerador Univariado de Dados Artificiais",
    "gerador_bivariado": "Final 5) Gerador Bivariado de Dados Artificiais",
    "detector": "Final 6) Detector de Dados Artificiais",
    "relatorio_final": "Final 7) Relatório Final",
}

# Explicação de cada tópico em linguagem simples (sem jargão técnico), exibida antes da
# fórmula/lógica na seção de metodologia do relatório.
GLOSSARIO_TEXTOS: dict[str, str] = {
    "leitura_arquivos": (
        "O programa aceita o arquivo em diferentes formatos (TXT, CSV, TSV, XLSX, JSON) e, por "
        "dentro, converte tudo para o mesmo tipo de tabela (linhas e colunas), para que o resto "
        "do sistema não precise se preocupar com o formato original do arquivo."
    ),
    "tipos_variaveis": (
        "Antes de calcular qualquer coisa, o programa decide \"que tipo de informação é cada "
        "coluna\": uma categoria sem ordem (nominal), com ordem mas sem distância numérica "
        "definida entre os níveis (ordinal), um número que só assume 2 valores (binária), um "
        "número inteiro (discreta) ou um número com casas decimais (contínua). Essa decisão é o "
        "que faz o programa escolher automaticamente os cálculos e gráficos certos para cada "
        "coluna, sem o usuário precisar configurar nada manualmente."
    ),
    "limpeza": (
        "Antes de qualquer cálculo, o programa arruma a base: tira linhas repetidas, preenche "
        "espaços vazios com um valor razoável (a mediana ou a categoria mais comum, dependendo "
        "do tipo de coluna) e trata valores absurdamente fora do padrão (outliers), do jeito que "
        "o usuário escolher na aba \"Entrada por Arquivo\": \"limitando-os\" aos limites aceitáveis "
        "sem descartar a linha, ou removendo inteiramente as linhas com esses valores — isso evita "
        "que erros de digitação ou falhas na coleta distorçam os resultados."
    ),
    "frequencias": (
        "A tabela de frequência mostra quantas vezes cada valor (ou faixa de valores, no caso "
        "de dados contínuos) aparece no conjunto — ajuda a visualizar rapidamente quais valores "
        "são mais comuns e como os dados estão distribuídos."
    ),
    "tendencias_centrais": (
        "A média é o valor \"típico\" dos dados (soma dividida pela quantidade); a mediana é o "
        "valor do meio quando os dados são ordenados (menos sensível a valores extremos do que a "
        "média); e a moda é o valor que mais se repete. São o jeito mais simples de responder "
        "\"qual é o valor central/mais comum deste conjunto de dados?\"."
    ),
    "separatrizes": (
        "Separatrizes dividem o conjunto de dados ordenado em partes iguais. Quartis dividem em "
        "4 partes (Q1=25%, Q2=50%/mediana, Q3=75% dos dados); decis em 10 partes; percentis em "
        "100 partes. Por exemplo, dizer que um valor \"está no Q3\" significa que 75% dos demais "
        "valores do conjunto são iguais ou menores que ele. A aba \"Separatrizes\" permite "
        "consultar diretamente em qual dessas faixas um valor específico se encaixa."
    ),
    "dispersao": (
        "Enquanto a média/mediana dizem onde os dados \"se concentram\", a dispersão diz o "
        "quanto eles variam em torno disso. Desvio padrão alto significa dados mais espalhados; "
        "a amplitude é a distância entre o maior e o menor valor; o IQR é a \"largura\" dos 50% "
        "centrais dos dados (menos sensível a valores extremos que a amplitude); e o coeficiente "
        "de variação expressa essa dispersão em porcentagem da média, útil para comparar a "
        "variabilidade entre colunas com escalas diferentes."
    ),
    "graficos": (
        "Cada tipo de gráfico foi escolhido automaticamente de acordo com o tipo da variável, "
        "para representar melhor o seu comportamento (por exemplo, histogramas para variáveis "
        "contínuas, barras ordenadas para discretas/ordinais e dispersão para relações entre "
        "duas variáveis numéricas)."
    ),
    "distribuicao": (
        "\"Ajustar uma distribuição\" é encontrar a curva matemática teórica (Normal ou "
        "Binomial) que melhor descreve o padrão observado nos dados reais. A distribuição "
        "Normal é o clássico formato de \"sino\", comum em medidas contínuas (altura, peso "
        "etc.); a Binomial descreve contagens de sucessos em tentativas repetidas (ex: número "
        "de aprovações em N tentativas). O \"erro médio de aderência\" indica o quão bem a curva "
        "teórica se encaixa nos dados reais — quanto menor, melhor o ajuste."
    ),
    "assimetria_curtose": (
        "Assimetria indica se a distribuição \"pende\" mais para um lado — isto é, se tem uma "
        "cauda mais longa à esquerda ou à direita da maior concentração de valores. Curtose "
        "indica o quão \"pontudo\" ou \"achatado\" é o pico da distribuição, e o quanto os dados "
        "se concentram no centro versus nas extremidades (caudas), em comparação com uma "
        "distribuição Normal. Juntas, essas duas medidas descrevem o \"formato\" da distribuição "
        "além do que média/desvio já dizem."
    ),
    "correlacao_regressao": (
        "Correlação mede o grau e a direção da associação linear entre duas variáveis "
        "numéricas: varia de -1 (associação negativa perfeita) a +1 (associação positiva "
        "perfeita), passando por 0 (nenhuma associação linear). Regressão linear usa essa "
        "relação para traçar a \"reta que melhor se ajusta\" aos pontos, permitindo prever o "
        "valor de uma variável (Y) a partir da outra (X). R² indica quanto da variação de Y é "
        "\"explicada\" por X (de 0 a 1, ou 0% a 100%)."
    ),
    "gerador_univariado": (
        "Ao informar quantos dados novos (N) deseja, o gerador univariado cria N valores "
        "artificiais para uma coluna já existente — preservando a média e o desvio padrão "
        "originais (de forma paramétrica ou por reamostragem com pequeno ruído), ou perseguindo "
        "uma nova média/desvio-alvo informados pelo usuário para a coluna combinada "
        "(originais + novos). Serve para simular um aumento de amostra de forma realista. Para "
        "colunas ordinais qualitativas (texto, com a ordem de categorias informada nas "
        "perguntas), só o modo de reamostragem está disponível: as categorias são codificadas "
        "pela ordem informada, reamostradas, e traduzidas de volta para a palavra correspondente "
        "— o modo paramétrico não se aplica, pois pressupõe uma escala contínua que uma "
        "categoria ordinal não tem."
    ),
    "gerador_bivariado": (
        "O gerador bivariado faz o mesmo que o univariado, mas para um par de colunas ao "
        "mesmo tempo, preservando (ou definindo como meta) não só as médias e desvios de "
        "cada uma, mas também a correlação entre elas — ou seja, os pares novos continuam "
        "\"se comportando\" de forma parecida com a relação observada (ou desejada) entre "
        "as duas variáveis originais. Além do modo paramétrico (Normal conjunta) e do modo "
        "\"novos parâmetros\", há um modo de reamostragem (bootstrap+ruído) que sorteia pares "
        "completos da base original — por isso serve até para colunas ordinais qualitativas "
        "(texto, com a ordem de categorias informada nas perguntas), que só aceitam esse modo."
    ),
    "detector": (
        "O detector aplica heurísticas simples que costumam indicar dados fabricados \"na mão\" "
        "em vez de medidos/coletados de fato — por exemplo, números reais tendem a seguir a Lei "
        "de Benford no primeiro dígito, enquanto números \"inventados\" tendem a usar dígitos "
        "finais muito uniformes, valores redondos em excesso, ou assimetria/curtose "
        "artificialmente perto de zero. Nenhuma heurística prova fraude isoladamente — é um "
        "indício para revisão, não uma certeza."
    ),
    "relatorio_final": (
        "O botão \"Salvar relatório\" reúne tudo o que foi pedido para a documentação do "
        "trabalho em um único lugar: o resultado das análises feitas na sessão, uma prévia da "
        "base de dados usada, esta própria seção de metodologia (explicação, fórmula/lógica e "
        "código-fonte de cada análise utilizada), os gráficos gerados e uma declaração de como "
        "a IA foi usada no desenvolvimento do sistema — tudo em um arquivo .txt e em um .pdf "
        "equivalente com os gráficos já embutidos como imagens."
    ),
}

# Fórmula/lógica técnica de cada tópico (o que o código de fato faz, com fórmulas),
# exibida depois do glossário na seção de metodologia do relatório.
METODOLOGIA_TEXTOS: dict[str, str] = {
    "leitura_arquivos": (
        "Leitura de arquivos TXT (obrigatório), além de CSV, TSV, XLSX e JSON — cada formato "
        "lido pela função do pandas correspondente (read_csv com separador automático para TXT, "
        "read_csv para CSV, read_csv com sep=\"\\t\" para TSV, read_excel para XLSX, read_json "
        "para JSON) — resultando sempre em uma única tabela interna (DataFrame), independente "
        "do formato de origem."
    ),
    "tipos_variaveis": (
        "Cada coluna é classificada automaticamente em um destes tipos: Binária (exatamente 2 "
        "valores distintos), Quantitativa Contínua (numérica de ponto flutuante), Quantitativa "
        "Discreta (numérica inteira), Qualitativa Ordinal (definida manualmente pelo usuário, "
        "com a ordem das categorias informada) ou Qualitativa Nominal (texto sem ordem, por "
        "eliminação). Essa classificação direciona automaticamente quais cálculos (ex.: média só "
        "em quantitativas) e quais gráficos (ex.: histograma só em contínuas) são aplicados a "
        "cada coluna."
    ),
    "limpeza": (
        "Limpeza automática aplicada a toda a base antes de qualquer análise: remoção de linhas "
        "duplicadas; preenchimento de valores faltantes (mediana para colunas numéricas, moda "
        "para colunas categóricas); e tratamento de valores fora de faixa pela regra do IQR "
        "(limites = Q1-1,5·IQR e Q3+1,5·IQR) — o usuário escolhe, antes de processar o arquivo, "
        "entre limitar (clip) os valores fora desses limites para o limite mais próximo (sem "
        "descartar a linha) ou remover inteiramente as linhas com ao menos um valor fora da faixa."
    ),
    "frequencias": (
        "Frequência absoluta (contagem de cada valor), relativa (absoluta/n·100), acumulada "
        "(soma progressiva da absoluta) e acumulada relativa. Para variável contínua, os valores "
        "são agrupados em intervalos de classe pela regra de Sturges (k = 1 + log2(n) classes de "
        "largura igual, cobrindo de mín a máx)."
    ),
    "tendencias_centrais": (
        "Média (soma/n), mediana (valor central dos dados ordenados, interpolado quando n é "
        "par) e moda (valor(es) mais frequente(s)) — calculadas quando aplicável ao tipo da "
        "variável: média exige escala quantitativa; mediana exige ao menos uma ordem entre os "
        "valores (quantitativas e ordinais); moda é aplicável a qualquer tipo."
    ),
    "separatrizes": (
        "Quartis, decis e percentis calculados por interpolação linear (mesmo método do NumPy): "
        "posição = (p/100)·(n-1) no vetor ordenado; o valor é interpolado entre os dois elementos "
        "adjacentes a essa posição. A consulta de região localiza em qual intervalo entre duas "
        "separatrizes consecutivas um valor informado se encaixa."
    ),
    "dispersao": (
        "Variância amostral (Σ(x-x̄)²/(n-1)), desvio padrão (√variância), amplitude (máx-mín), "
        "IQR (percentil interpolado 75 - percentil interpolado 25) e coeficiente de variação "
        "(desvio/média·100) — calculados apenas para variáveis quantitativas, já que exigem "
        "distância numérica definida entre os valores."
    ),
    "graficos": (
        "Escolha automática do gráfico pela classificação da variável: Quantitativa Contínua → "
        "histograma (nº de classes pela regra √n, entre 5 e 30); Quantitativa Discreta → barras "
        "com o eixo ordenado pelo valor numérico; Qualitativa Ordinal → barras com o eixo ordenado "
        "pela ordem das categorias informada nas perguntas (ou pela ordem de primeira aparição, se "
        "não informada); Qualitativa Nominal e Binária → barras sem ordenação (categorias sem ordem "
        "natural). Para correlação/regressão, usa-se um gráfico de dispersão (X×Y) com a reta "
        "ajustada sobreposta quando há um modelo de regressão calculado."
    ),
    "distribuicao": (
        "Ajuste de distribuição por método dos momentos, sem testes de aderência formais "
        "(nem Kolmogorov-Smirnov, nem qui-quadrado): Normal (μ=média, σ=desvio padrão) para "
        "variáveis contínuas; Binomial (n,p estimados a partir de média e variância) para "
        "variáveis discretas subdispersas. O erro médio de aderência exibido é uma comparação "
        "informal entre frequência observada e teórica, não um teste de hipótese."
    ),
    "assimetria_curtose": (
        "Assimetria (coeficiente de Fisher-Pearson ajustado) e curtose (curtose em excesso "
        "ajustada), calculadas apenas para variáveis quantitativas. Assimetria próxima de 0 "
        "indica distribuição aproximadamente simétrica; positiva indica cauda mais longa à "
        "direita, negativa à esquerda. Curtose em excesso próxima de 0 se aproxima do "
        "achatamento de uma Normal; positiva (leptocúrtica) indica pico mais alto e caudas mais "
        "pesadas; negativa (platicúrtica) indica distribuição mais achatada."
    ),
    "correlacao_regressao": (
        "Correlação de Pearson (r = Σ((x-x̄)(y-ȳ)) / √(Σ(x-x̄)²·Σ(y-ȳ)²)) e regressão linear "
        "simples por mínimos quadrados (Y = b0 + b1·X), com coeficiente de determinação R²=r²."
    ),
    "gerador_univariado": (
        "Geração de dados artificiais univariados: via Normal(média,desvio) — com parâmetros "
        "informados pelo usuário ou preservados do original — ou via reamostragem (bootstrap) "
        "com pequeno ruído gaussiano somado a cada valor reamostrado. Quando o usuário define "
        "novos parâmetros-alvo, o sistema resolve algebricamente a média/desvio que os N valores "
        "novos precisam ter para que a coluna combinada (originais + novos) atinja exatamente a "
        "meta informada. Para colunas ordinais qualitativas (texto), o mesmo bootstrap é aplicado "
        "sobre as categorias codificadas pela ordem informada (posição 0, 1, 2...); cada posição "
        "gerada é arredondada para o nível válido mais próximo e traduzida de volta para a "
        "categoria correspondente — os demais modos ficam indisponíveis, por exigirem uma escala "
        "contínua que uma categoria ordinal não tem."
    ),
    "gerador_bivariado": (
        "Geração de dados artificiais bivariados por um de três modos. Paramétrico e \"novos "
        "parâmetros\" usam decomposição de Cholesky: a partir de duas normais padrão "
        "independentes Z1,Z2, calcula-se X=μx+σx·Z1 e Y=μy+σy·(r·Z1+√(1-r²)·Z2), produzindo um "
        "par com médias, desvios e correlação alvo aproximados — no paramétrico, esses "
        "parâmetros-alvo são os medidos nos dados originais; em \"novos parâmetros\", o sistema "
        "resolve algebricamente a média/desvio/correlação que os N pares novos precisam ter para "
        "que as colunas combinadas atinjam exatamente a meta informada. O modo bootstrap+ruído "
        "sorteia o mesmo índice de linha para X e Y (nunca separadamente) entre os pares "
        "originais, somando um pequeno ruído gaussiano independente a cada dimensão — preserva a "
        "relação real sem presumir Normal conjunta, e é o único aplicável quando X ou Y é "
        "ordinal qualitativa (as posições codificadas pela ordem informada são reamostradas e "
        "traduzidas de volta para a categoria correspondente)."
    ),
    "detector": (
        "Detector de dados artificiais com 6 heurísticas simples (sem testes estatísticos formais): "
        "Lei de Benford no primeiro dígito significativo, uniformidade do último dígito, proporção "
        "de valores \"redondos\", assimetria/curtose suspeitosamente próximas de zero, correlação "
        "batendo exatamente em um valor redondo, e baixa cardinalidade para variável contínua. "
        "Cada heurística reporta o valor medido, o limiar de referência e uma explicação textual."
    ),
    "relatorio_final": (
        "O relatório final (gerado em .txt e .pdf a partir do botão \"Salvar relatório\") reúne: "
        "o resultado das análises realizadas na sessão; uma prévia da base de dados (original e, "
        "se algum gerador foi usado, também a versão com os dados sintéticos); esta seção de "
        "metodologia (explicação conceitual, fórmula/lógica e código-fonte real de cada análise "
        "utilizada); e uma declaração de como a IA foi usada no desenvolvimento do próprio "
        "sistema. O PDF inclui ainda uma página de capa e uma página por gráfico gerado na sessão."
    ),
}

# Quais funções reais implementam cada tópico — usado por montar_bloco_codigo() para
# extrair e embutir o código-fonte dessas funções no relatório.
METODOLOGIA_FUNCOES: dict[str, list[Callable]] = {
    "leitura_arquivos": [
        leitor_entrada.ler_arquivo,
        leitor_entrada.define_data_frame,
    ],
    "tipos_variaveis": [
        variable_type_service.variable_type,
    ],
    "limpeza": [
        funcoes_limpeza.limpar_dados,
        funcoes_limpeza.remover_duplicados,
        funcoes_limpeza.tratar_valores_faltantes,
        funcoes_limpeza.tratar_valores_fora_de_faixa,
        funcoes_limpeza._limites_iqr,
    ],
    "frequencias": [
        frequency_service.calcular_frequencia_absoluta,
        frequency_service.calcular_distribuicao_frequencia,
        frequency_service.calcular_numero_classes_sturges,
        frequency_service.calcular_distribuicao_frequencia_classes,
        frequency_service.calcular_distribuicao_frequencia_por_tipo,
    ],
    "tendencias_centrais": [
        statistic_service.calcular_media,
        statistic_service.calcular_mediana,
        statistic_service.calcular_moda,
    ],
    "separatrizes": [
        separatriz_service.calcular_percentil,
        separatriz_service.calcular_separatrizes,
        separatriz_service.identificar_regiao,
    ],
    "dispersao": [
        statistic_service.calcular_variancia,
        statistic_service.calcular_desvio_da_variancia,
        statistic_service.calcular_amplitude,
        statistic_service.calcular_iqr,
        statistic_service.calcular_coeficiente_variacao,
    ],
    "distribuicao": [
        distribuicao_service.ajustar_normal,
        distribuicao_service.estimar_binomial_por_momentos,
        distribuicao_service.ajustar_binomial,
        distribuicao_service.sugerir_distribuicao,
    ],
    "assimetria_curtose": [
        statistic_service.calcular_assimetria,
        statistic_service.calcular_curtose,
        statistic_service.interpretar_assimetria,
        statistic_service.interpretar_curtose,
    ],
    "correlacao_regressao": [
        correlacao_service.calcular_correlacao_pearson,
        correlacao_service.calcular_regressao_linear,
        correlacao_service.prever_y,
    ],
    "gerador_univariado": [
        gerador_service.gerar_dados_parametros_informados,
        gerador_service.gerar_dados_preservando_estatisticas,
        gerador_service.gerar_dados_bootstrap_jitter,
        gerador_service.gerar_dados_para_atingir_meta,
    ],
    "gerador_bivariado": [
        gerador_service.gerar_dados_bivariados_correlacionados,
        gerador_service.gerar_dados_bivariados_preservando_correlacao,
        gerador_service.gerar_dados_bivariados_bootstrap_jitter,
        gerador_service.gerar_dados_bivariados_para_atingir_meta,
    ],
    "detector": [
        detector_service.heuristica_lei_benford,
        detector_service.heuristica_ultimo_digito,
        detector_service.heuristica_valores_redondos,
        detector_service.heuristica_assimetria_curtose_zero,
        detector_service.heuristica_baixa_cardinalidade,
        detector_service.heuristica_correlacao_exata,
        detector_service.detectar_dados_artificiais,
    ],
    "graficos": [
        grafico_service.gerar_grafico_coluna,
        grafico_service.gerar_grafico_dispersao,
    ],
    # "relatorio_final" não tem um bloco de código próprio: é a explicação do próprio
    # recurso de geração de relatório (main_presenter.montar_relatorio_completo e
    # relatorio_pdf_service.gerar_relatorio_pdf), não um cálculo estatístico isolado.
}


def montar_bloco_codigo(chave: str) -> str:
    """Extrai o código-fonte real das funções usadas para calcular o tópico `chave`,
    em blocos delimitados por cercas ```python (reconhecidas por relatorio_pdf_service
    para renderizar como código, e também legíveis como Markdown no .txt salvo)."""
    blocos = []

    for funcao in METODOLOGIA_FUNCOES.get(chave, []):
        modulo = funcao.__module__.rsplit(".", 1)[-1]
        try:
            codigo = inspect.getsource(funcao)
        except (OSError, TypeError):
            continue
        blocos.append(f"{modulo}.py :: {funcao.__name__}\n```python\n{codigo.rstrip()}\n```")

    return "\n\n".join(blocos)
