from unittest.mock import Mock, patch

import pandas as pd
import pytest

import controllers.main_controller as main_controller_module
from controllers.main_controller import MainController


@pytest.fixture
def controller(tmp_path, monkeypatch):
    monkeypatch.setattr(main_controller_module, "PASTA_GRAFICOS_PADRAO", tmp_path)

    mock_view = Mock()
    ctrl = MainController(view=mock_view)

    ctrl.data_frame = pd.DataFrame({
        "idade": [20, 21, 22, 23, 24, 25, 26, 27, 28, 29, 30],
        "categoria": ["A", "B", "A", "B", "A", "B", "A", "B", "A", "B", "A"],
    })
    ctrl.relatorio_limpeza = {
        "duplicados_removidos": 0,
        "valores_faltantes_tratados": 0,
        "outliers_ajustados": 0,
    }

    return ctrl


def test_processar_entrada_arquivo_dispara_perguntas():
    mock_view = Mock()
    ctrl = MainController(view=mock_view)

    with patch("controllers.main_controller.ler_arquivo") as mock_ler, \
         patch("controllers.main_controller.limpar_dados") as mock_limpar:
        mock_ler.return_value = pd.DataFrame({"idade": [1, 2, 3]})
        mock_limpar.return_value = (pd.DataFrame({"idade": [1, 2, 3]}), {})

        ctrl.processar_entrada_arquivo("arquivo.csv")

    mock_view.iniciar_perguntas.assert_called_once()


def test_processar_dados_ordinais_gera_relatorio_com_separatrizes_e_frequencia(controller):
    controller.processar_dados_ordinais([])

    texto = controller.view.exibir_resultado.call_args[0][0]

    assert "idade" in texto
    assert "categoria" in texto
    assert "Separatrizes" in texto
    assert "Distribuição de frequência" in texto

    controller.view.habilitar_consulta_regiao.assert_called_once()
    colunas_habilitadas = controller.view.habilitar_consulta_regiao.call_args[0][0]
    assert colunas_habilitadas == ["idade"]

    controller.view.exibir_graficos_gerados.assert_called_once()
    caminhos = controller.view.exibir_graficos_gerados.call_args[0][0]
    assert set(caminhos.keys()) == {"idade", "categoria"}


def test_consultar_regiao_valor_retorna_descricao(controller):
    controller.processar_dados_ordinais([])

    controller.consultar_regiao_valor("idade", "Quartil", "22")

    texto = controller.view.exibir_resultado_regiao.call_args[0][0]
    assert "quartil" in texto.lower()


def test_consultar_regiao_valor_coluna_invalida(controller):
    controller.processar_dados_ordinais([])

    controller.consultar_regiao_valor("coluna_inexistente", "Quartil", "22")

    texto = controller.view.exibir_resultado_regiao.call_args[0][0]
    assert texto.startswith("Erro")


def test_consultar_regiao_valor_dados_insuficientes(controller):
    controller.dados_numericos = {"pequena": [1, 2, 3]}

    controller.consultar_regiao_valor("pequena", "Percentil", "2")

    texto = controller.view.exibir_resultado_regiao.call_args[0][0]
    assert "insuficientes" in texto.lower()
