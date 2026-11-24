from unittest.mock import Mock, patch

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
        "categoria": ["A", "B", "A", "B", "A", "B", "A", "B", "A", "B", "A"],
    })
    pres.relatorio_limpeza = {
        "duplicados_removidos": 0,
        "valores_faltantes_tratados": 0,
        "outliers_ajustados": 0,
    }

    return pres


def test_processar_entrada_arquivo_dispara_perguntas():
    mock_view = Mock()
    pres = MainPresenter(view=mock_view, service=Mock())

    with patch("interface.main_presenter.ler_arquivo") as mock_ler, \
         patch("interface.main_presenter.limpar_dados") as mock_limpar:
        mock_ler.return_value = pd.DataFrame({"idade": [1, 2, 3]})
        mock_limpar.return_value = (pd.DataFrame({"idade": [1, 2, 3]}), {})

        pres.processar_entrada_arquivo("arquivo.csv")

    mock_view.iniciar_perguntas.assert_called_once()


def test_processar_dados_ordinais_gera_relatorio_com_separatrizes_e_frequencia(presenter):
    presenter.processar_dados_ordinais([])

    texto = presenter.view.exibir_resultado.call_args[0][0]

    assert "idade" in texto
    assert "categoria" in texto
    assert "Separatrizes" in texto
    assert "Distribuição de frequência" in texto

    presenter.view.habilitar_consulta_regiao.assert_called_once()
    colunas_habilitadas = presenter.view.habilitar_consulta_regiao.call_args[0][0]
    assert colunas_habilitadas == ["idade"]

    presenter.view.exibir_graficos_gerados.assert_called_once()
    caminhos = presenter.view.exibir_graficos_gerados.call_args[0][0]
    assert set(caminhos.keys()) == {"idade", "categoria"}
    assert "graficos" in presenter.analises_realizadas


def test_consultar_regiao_valor_retorna_descricao(presenter):
    presenter.processar_dados_ordinais([])

    presenter.consultar_regiao_valor("idade", "Quartil", "22")

    texto = presenter.view.exibir_resultado_regiao.call_args[0][0]
    assert "quartil" in texto.lower()


def test_consultar_regiao_valor_coluna_invalida(presenter):
    presenter.processar_dados_ordinais([])

    presenter.consultar_regiao_valor("coluna_inexistente", "Quartil", "22")

    texto = presenter.view.exibir_resultado_regiao.call_args[0][0]
    assert texto.startswith("Erro")


def test_consultar_regiao_valor_dados_insuficientes(presenter):
    presenter.dados_numericos = {"pequena": [1, 2, 3]}

    presenter.consultar_regiao_valor("pequena", "Percentil", "2")

    texto = presenter.view.exibir_resultado_regiao.call_args[0][0]
    assert "insuficientes" in texto.lower()
