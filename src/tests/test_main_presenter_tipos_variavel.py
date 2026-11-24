from unittest.mock import Mock

import pandas as pd
import pytest

import interface.main_presenter as main_presenter_module
import services.statistic_service as statistic_service
from interface.main_presenter import MainPresenter


@pytest.fixture
def presenter(tmp_path, monkeypatch):
    monkeypatch.setattr(main_presenter_module, "PASTA_GRAFICOS_PADRAO", tmp_path)

    mock_view = Mock()
    pres = MainPresenter(view=mock_view, service=statistic_service)

    pres.data_frame = pd.DataFrame({
        "idade": [20, 21, 22, 23, 24, 25, 26, 27, 28, 29, 30],
        "satisfacao": [1, 2, 3, 1, 2, 3, 1, 2, 3, 1, 2],
        "categoria": ["A", "B", "C", "A", "B", "C", "A", "B", "C", "A", "B"],
        "aprovado": [
            "Sim", "Não", "Sim", "Não", "Sim", "Não", "Sim", "Não", "Sim", "Não", "Sim",
        ],
    })
    pres.relatorio_limpeza = {
        "duplicados_removidos": 0,
        "valores_faltantes_tratados": 0,
        "outliers_ajustados": 0,
    }

    return pres


def _bloco_da_coluna(texto: str, coluna: str) -> str:
    resto = texto.split(f" Coluna: {coluna} ")[1]
    return resto.split(" Coluna:")[0]


def test_quantitativo_discreta_tem_media_variancia_e_distribuicao(presenter):
    presenter.processar_dados_ordinais(["satisfacao"])
    texto = presenter.view.exibir_resultado.call_args[0][0]

    bloco = _bloco_da_coluna(texto, "idade")
    assert "Média:" in bloco
    assert "Variância:" in bloco
    assert "Assimetria:" in bloco


def test_quantitativo_separa_tendencia_central_de_dispersao(presenter):
    presenter.processar_dados_ordinais(["satisfacao"])
    texto = presenter.view.exibir_resultado.call_args[0][0]

    bloco = _bloco_da_coluna(texto, "idade")
    assert "Tendência central:" in bloco
    assert "Dispersão:" in bloco
    assert "Forma da distribuição:" in bloco
    assert bloco.index("Dispersão:") < bloco.index("Variância:")
    assert bloco.index("Tendência central:") < bloco.index("Média:") < bloco.index("Dispersão:")


def test_ordinal_numerico_tem_mediana_sem_media_nem_variancia(presenter):
    presenter.processar_dados_ordinais(["satisfacao"])
    texto = presenter.view.exibir_resultado.call_args[0][0]

    bloco = _bloco_da_coluna(texto, "satisfacao")
    assert "Mediana:" in bloco
    assert "Média:" not in bloco
    assert "Variância:" not in bloco
    assert "Assimetria:" not in bloco


def test_nominal_texto_tem_so_moda(presenter):
    presenter.processar_dados_ordinais(["satisfacao"])
    texto = presenter.view.exibir_resultado.call_args[0][0]

    bloco = _bloco_da_coluna(texto, "categoria")
    assert "Moda:" in bloco
    assert "Média:" not in bloco
    assert "Mediana:" not in bloco
    assert "Variância:" not in bloco


def test_binaria_textual_tem_so_moda(presenter):
    presenter.processar_dados_ordinais(["satisfacao"])
    texto = presenter.view.exibir_resultado.call_args[0][0]

    bloco = texto.split(" Coluna: aprovado ")[1]
    assert "Moda:" in bloco
    assert "Média:" not in bloco
    assert "Mediana:" not in bloco


SATISFACAO_TEXTUAL = [
    "Baixa", "Média", "Alta", "Baixa", "Média", "Alta",
    "Baixa", "Média", "Alta", "Baixa", "Média",
]


def test_ordinal_textual_com_ordem_informada_calcula_mediana_rotulada(presenter):
    presenter.data_frame["satisfacao_texto"] = SATISFACAO_TEXTUAL

    presenter.processar_dados_ordinais(
        ["satisfacao", "satisfacao_texto"],
        {"satisfacao_texto": ["Baixa", "Média", "Alta"]},
    )
    texto = presenter.view.exibir_resultado.call_args[0][0]

    bloco = texto.split(" Coluna: satisfacao_texto ")[1]
    assert "Mediana:" in bloco
    assert "Variância:" not in bloco
    assert "categorias codificadas pela ordem informada" in bloco


def test_ordinal_textual_sem_ordem_informada_so_calcula_moda(presenter):
    presenter.data_frame["satisfacao_texto"] = SATISFACAO_TEXTUAL

    presenter.processar_dados_ordinais(["satisfacao", "satisfacao_texto"])
    texto = presenter.view.exibir_resultado.call_args[0][0]

    bloco = texto.split(" Coluna: satisfacao_texto ")[1]
    assert "Moda:" in bloco
    assert "Mediana:" not in bloco
    assert "ordem das categorias" in bloco


def test_ordinal_textual_com_ordem_incompativel_cai_para_moda(presenter):
    presenter.data_frame["satisfacao_texto"] = SATISFACAO_TEXTUAL

    presenter.processar_dados_ordinais(
        ["satisfacao", "satisfacao_texto"],
        {"satisfacao_texto": ["Baixo", "Medio", "Alto"]},
    )
    texto = presenter.view.exibir_resultado.call_args[0][0]

    bloco = texto.split(" Coluna: satisfacao_texto ")[1]
    assert "Moda:" in bloco
    assert "Mediana:" not in bloco
    assert "não corresponde" in bloco
