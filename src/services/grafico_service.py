from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

# Escolha automática do tipo de gráfico conforme o tipoVariavel da coluna, com um estilo
# visual consistente entre todos os gráficos, e salvamento em .png.
from interface.variaveis.variables_enum import tipoVariavel
from services.correlacao_model import RegressaoLinearModel

# Paleta de cores usada em todos os gráficos para manter um visual consistente.
COR_SERIE = "#2a78d6"
COR_GRADE = "#e1e0d9"
COR_EIXO = "#c3c2b7"
COR_TEXTO = "#0b0b0b"
COR_TEXTO_MUTED = "#898781"
COR_SUPERFICIE = "#fcfcfb"


def gerar_grafico_coluna(
    serie: pd.Series, tipo: tipoVariavel, coluna: str, ordem_categorias: list[str] | None = None
):
    """Escolhe o melhor tipo de gráfico de acordo com a classificação da variável.

    `ordem_categorias`: para ordinal textual, a ordem (menor→maior) informada pelo
    usuário nas perguntas — sem ela, usa a ordem de primeira aparição nos dados
    (aproximação, só correta se os dados já vierem na ordem certa)."""
    dados = serie.dropna()

    if tipo == tipoVariavel.CONTINUA:
        return _grafico_histograma(dados, coluna)

    if tipo == tipoVariavel.DISCRETA:
        contagem = dados.value_counts().sort_index()
        return _grafico_barras(contagem, coluna, ordenar_eixo_x=True)

    if tipo == tipoVariavel.ORDINAL:
        if ordem_categorias:
            categorias_em_ordem = [c for c in ordem_categorias if c in set(dados)]
        else:
            categorias_em_ordem = list(dict.fromkeys(dados))
        contagem = dados.value_counts().reindex(categorias_em_ordem)
        return _grafico_barras(contagem, coluna, ordenar_eixo_x=False)

    # NOMINAL e BINÁRIA: identidade de categoria, sem ordem natural
    contagem = dados.value_counts()
    return _grafico_barras(contagem, coluna, ordenar_eixo_x=False)


def _estilizar_eixos(fig, ax):
    """Aplica o estilo visual padrão (cores, grade, bordas) a um gráfico matplotlib."""
    fig.patch.set_facecolor(COR_SUPERFICIE)
    ax.set_facecolor(COR_SUPERFICIE)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_visible(False)
    ax.spines["bottom"].set_color(COR_EIXO)
    ax.tick_params(colors=COR_TEXTO_MUTED)
    ax.yaxis.grid(True, color=COR_GRADE, linewidth=0.8)
    ax.set_axisbelow(True)


def _grafico_histograma(dados: pd.Series, coluna: str):
    """Histograma para variável contínua, com número de classes entre 5 e 30 pela regra √n."""
    fig, ax = plt.subplots(figsize=(7, 4.5))
    _estilizar_eixos(fig, ax)

    n_bins = min(30, max(5, int(len(dados) ** 0.5)))
    ax.hist(dados, bins=n_bins, color=COR_SERIE, edgecolor=COR_SUPERFICIE, linewidth=0.5)

    ax.set_title(f"Distribuição de {coluna}", color=COR_TEXTO, fontsize=12, loc="left", pad=12)
    ax.set_xlabel(coluna, color=COR_TEXTO_MUTED)
    ax.set_ylabel("Frequência", color=COR_TEXTO_MUTED)

    fig.tight_layout()
    return fig


def _grafico_barras(contagem: pd.Series, coluna: str, ordenar_eixo_x: bool):
    """Gráfico de barras de uma contagem já pronta (ordenada ou não, conforme o chamador decidiu)."""
    fig, ax = plt.subplots(figsize=(7, 4.5))
    _estilizar_eixos(fig, ax)

    rotulos = [str(v) for v in contagem.index]
    ax.bar(rotulos, contagem.values, color=COR_SERIE, width=0.6)

    if len(contagem) <= 15:
        for indice, valor in enumerate(contagem.values):
            ax.text(indice, valor, str(int(valor)), ha="center", va="bottom", color=COR_TEXTO, fontsize=9)

    ax.set_title(f"Frequência de {coluna}", color=COR_TEXTO, fontsize=12, loc="left", pad=12)
    ax.set_xlabel(coluna, color=COR_TEXTO_MUTED)
    ax.set_ylabel("Contagem", color=COR_TEXTO_MUTED)
    plt.setp(ax.get_xticklabels(), rotation=30, ha="right")

    fig.tight_layout()
    return fig


def gerar_grafico_dispersao(
    x: list[float],
    y: list[float],
    coluna_x: str,
    coluna_y: str,
    modelo: RegressaoLinearModel | None = None,
    categorias_x: list[str] | None = None,
    categorias_y: list[str] | None = None,
):
    """Nuvem de pontos X×Y; se um modelo de regressão for informado, desenha a reta ajustada.

    `categorias_x`/`categorias_y`: quando X ou Y é uma coluna ordinal qualitativa (texto),
    `x`/`y` já vêm como a posição codificada (0, 1, 2...) — essas listas trocam os rótulos
    do eixo correspondente pelas categorias originais, na ordem certa."""
    fig, ax = plt.subplots(figsize=(7, 4.5))
    _estilizar_eixos(fig, ax)

    ax.scatter(x, y, color=COR_SERIE, alpha=0.7, edgecolor=COR_SUPERFICIE, linewidth=0.5)

    if modelo is not None:
        x_min, x_max = min(x), max(x)
        y_min = modelo.intercepto + modelo.inclinacao * x_min
        y_max = modelo.intercepto + modelo.inclinacao * x_max
        ax.plot([x_min, x_max], [y_min, y_max], color=COR_TEXTO, linewidth=1.5)
        titulo = f"Dispersão: {coluna_y} vs {coluna_x} (r={modelo.coeficiente_correlacao:.2f})"
    else:
        titulo = f"Dispersão: {coluna_y} vs {coluna_x}"

    ax.set_title(titulo, color=COR_TEXTO, fontsize=12, loc="left", pad=12)
    ax.set_xlabel(coluna_x, color=COR_TEXTO_MUTED)
    ax.set_ylabel(coluna_y, color=COR_TEXTO_MUTED)

    if categorias_x:
        ax.set_xticks(range(len(categorias_x)))
        ax.set_xticklabels(categorias_x)
    if categorias_y:
        ax.set_yticks(range(len(categorias_y)))
        ax.set_yticklabels(categorias_y)

    fig.tight_layout()
    return fig


def salvar_grafico(fig, pasta_saida: str | Path, nome_arquivo: str) -> str:
    """Salva a figura em .png na pasta indicada (criando-a se necessário) e fecha a figura."""
    pasta = Path(pasta_saida)
    pasta.mkdir(parents=True, exist_ok=True)

    caminho = pasta / f"{nome_arquivo}.png"
    fig.savefig(caminho, dpi=150, facecolor=fig.get_facecolor())
    plt.close(fig)

    return str(caminho)


def gerar_graficos_dataframe(
    data_frame: pd.DataFrame,
    classificacao_colunas: dict,
    pasta_saida: str | Path,
    ordens_categorias_ordinais: dict[str, list[str]] | None = None,
) -> dict[str, str]:
    """Gera e salva um gráfico por coluna do DataFrame, devolvendo {coluna: caminho_do_png}."""
    ordens_categorias_ordinais = ordens_categorias_ordinais or {}
    caminhos_gerados = {}

    for coluna, tipo in classificacao_colunas.items():
        if coluna not in data_frame.columns or data_frame[coluna].dropna().empty:
            continue

        fig = gerar_grafico_coluna(
            data_frame[coluna], tipo, coluna, ordens_categorias_ordinais.get(coluna)
        )
        caminhos_gerados[coluna] = salvar_grafico(fig, pasta_saida, _slug(coluna))

    return caminhos_gerados


def _slug(texto: str) -> str:
    """Converte o nome de uma coluna em um nome de arquivo seguro (só alfanumérico e "_")."""
    seguro = "".join(caractere if caractere.isalnum() else "_" for caractere in str(texto))
    return seguro.strip("_").lower() or "coluna"
