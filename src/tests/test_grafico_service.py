from pathlib import Path

import pandas as pd

from interface.variaveis.variables_enum import tipoVariavel
from services.grafico_service import gerar_grafico_coluna, gerar_graficos_dataframe, salvar_grafico


def test_gerar_grafico_coluna_continua_gera_histograma():
    serie = pd.Series([1.1, 2.2, 3.3, 4.4, 5.5, 2.2, 3.3])

    fig = gerar_grafico_coluna(serie, tipoVariavel.CONTINUA, "medidas")

    assert len(fig.axes) == 1
    assert len(fig.axes[0].patches) > 0  # barras do histograma


def test_gerar_grafico_coluna_nominal_gera_barras_por_categoria():
    serie = pd.Series(["A", "B", "A", "C", "A"])

    fig = gerar_grafico_coluna(serie, tipoVariavel.NOMINAL, "categoria")

    ax = fig.axes[0]
    assert len(ax.patches) == 3  # A, B, C


def test_salvar_grafico_cria_arquivo_png(tmp_path):
    serie = pd.Series([1, 2, 2, 3])
    fig = gerar_grafico_coluna(serie, tipoVariavel.DISCRETA, "contagem")

    caminho = salvar_grafico(fig, tmp_path, "grafico_teste")

    assert Path(caminho).exists()
    assert caminho.endswith("grafico_teste.png")


def test_gerar_graficos_dataframe_gera_um_arquivo_por_coluna(tmp_path):
    data_frame = pd.DataFrame({
        "idade": [20, 21, 22, 23, 24, 25],
        "categoria": ["A", "B", "A", "B", "A", "B"],
    })
    classificacao = {
        "idade": tipoVariavel.DISCRETA,
        "categoria": tipoVariavel.NOMINAL,
    }

    caminhos = gerar_graficos_dataframe(data_frame, classificacao, tmp_path)

    assert set(caminhos.keys()) == {"idade", "categoria"}
    for caminho in caminhos.values():
        assert Path(caminho).exists()


def test_gerar_graficos_dataframe_ignora_coluna_totalmente_vazia(tmp_path):
    data_frame = pd.DataFrame({"vazio": [None, None, None]})
    classificacao = {"vazio": tipoVariavel.CONTINUA}

    caminhos = gerar_graficos_dataframe(data_frame, classificacao, tmp_path)

    assert caminhos == {}


def test_gerar_grafico_coluna_ordinal_usa_ordem_informada_no_eixo_x():
    serie = pd.Series(["Alta", "Baixa", "Média", "Alta", "Baixa"])

    fig = gerar_grafico_coluna(
        serie, tipoVariavel.ORDINAL, "satisfacao", ordem_categorias=["Baixa", "Média", "Alta"]
    )

    rotulos = [rotulo.get_text() for rotulo in fig.axes[0].get_xticklabels()]
    assert rotulos == ["Baixa", "Média", "Alta"]


def test_gerar_grafico_coluna_ordinal_sem_ordem_usa_primeira_aparicao():
    serie = pd.Series(["Alta", "Baixa", "Média"])

    fig = gerar_grafico_coluna(serie, tipoVariavel.ORDINAL, "satisfacao")

    rotulos = [rotulo.get_text() for rotulo in fig.axes[0].get_xticklabels()]
    assert rotulos == ["Alta", "Baixa", "Média"]


def test_gerar_graficos_dataframe_propaga_ordem_das_categorias_ordinais(tmp_path):
    data_frame = pd.DataFrame({"satisfacao": ["Alta", "Baixa", "Média", "Alta", "Baixa"]})
    classificacao = {"satisfacao": tipoVariavel.ORDINAL}

    caminhos = gerar_graficos_dataframe(
        data_frame, classificacao, tmp_path, {"satisfacao": ["Baixa", "Média", "Alta"]}
    )

    assert Path(caminhos["satisfacao"]).exists()
