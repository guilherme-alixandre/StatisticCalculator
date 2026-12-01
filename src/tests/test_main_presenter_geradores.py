from unittest.mock import Mock

import pandas as pd
import pytest

import interface.main_presenter as main_presenter_module
import services.statistic_service as statistic_service
from interface.main_presenter import MainPresenter

PARAMETROS_BIVARIADO_PADRAO = {
    "media_x": "0",
    "desvio_x": "1",
    "media_y": "0",
    "desvio_y": "1",
    "correlacao": "0.5",
}


@pytest.fixture
def presenter(tmp_path, monkeypatch):
    monkeypatch.setattr(main_presenter_module, "PASTA_GRAFICOS_PADRAO", tmp_path)

    mock_view = Mock()
    pres = MainPresenter(view=mock_view, service=statistic_service)

    pres.data_frame = pd.DataFrame({
        "idade": [20, 21, 22, 23, 24, 25, 26, 27, 28, 29, 30],
        "renda": [2000, 2150, 2180, 2300, 2450, 2500, 2550, 2700, 2900, 2850, 3000],
    })
    pres.relatorio_limpeza = {
        "duplicados_removidos": 0,
        "valores_faltantes_tratados": 0,
        "outliers_ajustados": 0,
    }

    pres.processar_dados_ordinais([])
    pres.view.reset_mock()
    return pres


def test_backup_capturado_apos_processar_dados_ordinais(presenter):
    assert presenter.dados_numericos_originais == presenter.dados_numericos
    assert presenter.dados_numericos_originais is not presenter.dados_numericos
    assert presenter.data_frame_original is not presenter.data_frame
    assert presenter.data_frame_original.equals(presenter.data_frame)


def test_merge_univariado_com_coluna_origem_estende_lista(presenter):
    tamanho_original = len(presenter.dados_numericos["idade"])

    presenter.gerar_dados_univariado("idade", "5", "Preservar estatísticas (paramétrico)")

    assert len(presenter.dados_numericos["idade"]) == tamanho_original + 5
    assert len(presenter.dados_numericos_originais["idade"]) == tamanho_original
    presenter.view.habilitar_remover_gerado_univariado.assert_called_once()


def test_univariado_novos_parametros_sempre_exige_coluna(presenter):
    presenter.gerar_dados_univariado(None, "5", "Novos parâmetros", "26", "3.5")

    texto = presenter.view.exibir_resultado_gerador_univariado.call_args[0][0]
    assert texto.startswith("Erro")
    assert "idade" not in presenter.dados_numericos or len(presenter.dados_numericos["idade"]) == len(
        presenter.dados_numericos_originais["idade"]
    )


def test_univariado_novos_parametros_atinge_media_e_desvio_da_coluna_final(presenter):
    tamanho_original = len(presenter.dados_numericos["idade"])

    presenter.gerar_dados_univariado("idade", "5", "Novos parâmetros", "26", "3.5")

    combinado = presenter.dados_numericos["idade"]
    assert len(combinado) == tamanho_original + 5
    media = statistic_service.calcular_media(combinado)
    desvio = statistic_service.calcular_desvio_da_variancia(
        statistic_service.calcular_variancia(combinado, media)
    )
    assert media == pytest.approx(26.0, abs=1e-6)
    assert desvio == pytest.approx(3.5, abs=1e-6)
    presenter.view.confirmar_geracao_distorcida.assert_not_called()


def test_univariado_novos_parametros_meta_incompativel_mostra_erro(presenter):
    tamanho_original = len(presenter.dados_numericos["idade"])

    presenter.gerar_dados_univariado("idade", "5", "Novos parâmetros", "27", "4")

    texto = presenter.view.exibir_resultado_gerador_univariado.call_args[0][0]
    assert texto.startswith("Erro")
    assert "incompatíveis" in texto
    assert len(presenter.dados_numericos["idade"]) == tamanho_original


def test_univariado_novos_parametros_muito_distorcido_pede_confirmacao_e_prossegue(presenter):
    presenter.view.confirmar_geracao_distorcida = Mock(return_value=True)
    tamanho_original = len(presenter.dados_numericos["idade"])

    presenter.gerar_dados_univariado("idade", "5", "Novos parâmetros", "26", "10")

    presenter.view.confirmar_geracao_distorcida.assert_called_once()
    assert len(presenter.dados_numericos["idade"]) == tamanho_original + 5


def test_univariado_novos_parametros_muito_distorcido_pode_ser_cancelado(presenter):
    presenter.view.confirmar_geracao_distorcida = Mock(return_value=False)
    tamanho_original = len(presenter.dados_numericos["idade"])

    presenter.gerar_dados_univariado("idade", "5", "Novos parâmetros", "26", "10")

    presenter.view.confirmar_geracao_distorcida.assert_called_once()
    assert len(presenter.dados_numericos["idade"]) == tamanho_original
    texto = presenter.view.exibir_resultado_gerador_univariado.call_args[0][0]
    assert "cancelada" in texto.lower()


def test_remover_dados_gerados_univariado_restaura_original(presenter):
    tamanho_original = len(presenter.dados_numericos["idade"])

    presenter.gerar_dados_univariado("idade", "5", "Preservar estatísticas (paramétrico)")
    presenter.remover_dados_gerados_univariado()

    assert len(presenter.dados_numericos["idade"]) == tamanho_original
    assert presenter.dados_gerados_univariado == []


def test_geracoes_sucessivas_univariado_nao_acumulam(presenter):
    tamanho_original = len(presenter.dados_numericos["idade"])

    presenter.gerar_dados_univariado("idade", "5", "Preservar estatísticas (paramétrico)")
    presenter.gerar_dados_univariado("idade", "5", "Preservar estatísticas (paramétrico)")

    assert len(presenter.dados_numericos["idade"]) == tamanho_original + 5


def test_merge_bivariado_com_colunas_existentes_estende_dados_numericos_e_data_frame(presenter):
    tamanho_original = len(presenter.dados_numericos["idade"])
    tamanho_df_original = len(presenter.data_frame)

    presenter.gerar_dados_bivariado(
        "idade", "renda", "5", "Preservar correlação original (paramétrico)", PARAMETROS_BIVARIADO_PADRAO
    )

    assert len(presenter.dados_numericos["idade"]) == tamanho_original + 5
    assert len(presenter.dados_numericos["renda"]) == tamanho_original + 5
    assert len(presenter.data_frame) == tamanho_df_original + 5


def test_bivariado_novos_parametros_atinge_meta_da_coluna_final(presenter):
    tamanho_original = len(presenter.dados_numericos["idade"])
    parametros = {"media_x": "26", "desvio_x": "4", "media_y": "2550", "desvio_y": "350", "correlacao": "0.9"}

    presenter.gerar_dados_bivariado("idade", "renda", "10", "Novos parâmetros", parametros)

    assert len(presenter.dados_numericos["idade"]) == tamanho_original + 10
    presenter.view.confirmar_geracao_distorcida.assert_not_called()


def test_bivariado_novos_parametros_meta_incompativel_mostra_erro(presenter):
    tamanho_original = len(presenter.dados_numericos["idade"])
    parametros = {"media_x": "26", "desvio_x": "3.5", "media_y": "2600", "desvio_y": "250", "correlacao": "0.95"}

    presenter.gerar_dados_bivariado("idade", "renda", "5", "Novos parâmetros", parametros)

    texto = presenter.view.exibir_resultado_gerador_bivariado.call_args[0][0]
    assert texto.startswith("Erro")
    assert len(presenter.dados_numericos["idade"]) == tamanho_original


def test_bivariado_novos_parametros_muito_distorcido_pode_ser_cancelado(presenter):
    presenter.view.confirmar_geracao_distorcida = Mock(return_value=False)
    tamanho_original = len(presenter.dados_numericos["idade"])
    parametros = {"media_x": "26", "desvio_x": "10", "media_y": "2600", "desvio_y": "500", "correlacao": "0.95"}

    presenter.gerar_dados_bivariado("idade", "renda", "8", "Novos parâmetros", parametros)

    presenter.view.confirmar_geracao_distorcida.assert_called_once()
    assert len(presenter.dados_numericos["idade"]) == tamanho_original


def test_remover_dados_gerados_bivariado_restaura_estado(presenter):
    tamanho_original = len(presenter.dados_numericos["idade"])
    tamanho_df_original = len(presenter.data_frame)

    presenter.gerar_dados_bivariado(
        "idade", "renda", "5", "Preservar correlação original (paramétrico)", PARAMETROS_BIVARIADO_PADRAO
    )
    presenter.remover_dados_gerados_bivariado()

    assert len(presenter.dados_numericos["idade"]) == tamanho_original
    assert len(presenter.data_frame) == tamanho_df_original
    assert presenter.dados_gerados_bivariado == tuple()


def test_consultar_correlacao_apos_merge_bivariado_inclui_pontos_gerados(presenter):
    tamanho_original = len(presenter.dados_numericos["idade"])

    presenter.gerar_dados_bivariado(
        "idade", "renda", "5", "Preservar correlação original (paramétrico)", PARAMETROS_BIVARIADO_PADRAO
    )
    presenter.consultar_correlacao("idade", "renda")

    texto = presenter.view.exibir_resultado_correlacao.call_args[0][0]
    assert f"n = {tamanho_original + 5}" in texto


def test_detectar_todas_colunas_resume_cada_coluna(presenter):
    presenter.detectar_todas_colunas()

    texto = presenter.view.exibir_resultado_deteccao.call_args[0][0]
    assert "idade" in texto
    assert "renda" in texto


def test_montar_secao_bases_vazia_sem_dataframe():
    presenter_vazio = MainPresenter(view=Mock(), service=statistic_service)

    assert presenter_vazio.montar_secao_bases() == ""


def test_montar_secao_bases_mostra_apenas_base_original_sem_geracao(presenter):
    secao = presenter.montar_secao_bases()

    assert "Base original" in secao
    assert "```tabela" in secao
    assert "idade" in secao
    assert "Base com dados gerados" not in secao
    assert "Valores sintéticos gerados" not in secao


def test_montar_secao_bases_univariado_mostra_so_os_valores_novos_nao_duplica_base(presenter):
    presenter.gerar_dados_univariado("idade", "5", "Preservar estatísticas (paramétrico)")

    secao = presenter.montar_secao_bases()

    assert 'Valores sintéticos gerados para "idade"' in secao
    # O univariado nunca cria linhas novas em data_frame: não deve aparecer uma segunda
    # tabela de base fingindo ser "a base modificada" (ver _mesclar_dados_univariado).
    assert "Base com dados gerados" not in secao
    assert secao.count("```tabela") == 2  # base original + amostra dos valores novos


def test_montar_secao_bases_bivariado_mostra_base_modificada_com_mais_linhas(presenter):
    tamanho_original = len(presenter.data_frame)

    presenter.gerar_dados_bivariado(
        "idade", "renda", "5", "Preservar correlação original (paramétrico)", PARAMETROS_BIVARIADO_PADRAO
    )
    secao = presenter.montar_secao_bases()

    assert "Base com dados gerados" in secao
    assert f'5 par(es) adicionado(s) a "idade"/"renda"' in secao
    assert f"{tamanho_original + 5} linha(s)" in secao


CATEGORIAS_SATISFACAO = ["Baixa", "Média", "Alta"]


@pytest.fixture
def presenter_ordinal_texto(tmp_path, monkeypatch):
    monkeypatch.setattr(main_presenter_module, "PASTA_GRAFICOS_PADRAO", tmp_path)

    mock_view = Mock()
    pres = MainPresenter(view=mock_view, service=statistic_service)

    pres.data_frame = pd.DataFrame({
        "satisfacao": [
            "Baixa", "Média", "Alta", "Baixa", "Baixa",
            "Média", "Alta", "Baixa", "Média", "Baixa", "Baixa",
        ],
        "idade": [20, 21, 22, 23, 24, 25, 26, 27, 28, 29, 30],
    })
    pres.relatorio_limpeza = {
        "duplicados_removidos": 0,
        "valores_faltantes_tratados": 0,
        "outliers_ajustados": 0,
    }

    pres.processar_dados_ordinais(["satisfacao"], {"satisfacao": CATEGORIAS_SATISFACAO})
    pres.view.reset_mock()
    return pres


def test_colunas_geradoras_univariado_inclui_ordinal_textual(presenter_ordinal_texto):
    todas, somente_bootstrap = presenter_ordinal_texto._colunas_geradoras_univariado()

    assert "satisfacao" in todas
    assert "satisfacao" in somente_bootstrap
    assert "idade" in todas
    assert "idade" not in somente_bootstrap


def test_gerar_univariado_textual_bootstrap_gera_categorias_validas(presenter_ordinal_texto):
    tamanho_original = len(presenter_ordinal_texto.valores_ordinais_texto["satisfacao"])

    presenter_ordinal_texto.gerar_dados_univariado("satisfacao", "20", "Preservar estatísticas (bootstrap+ruído)")

    valores = presenter_ordinal_texto.valores_ordinais_texto["satisfacao"]
    assert len(valores) == tamanho_original + 20
    assert set(presenter_ordinal_texto.dados_gerados_univariado) <= set(CATEGORIAS_SATISFACAO)
    presenter_ordinal_texto.view.habilitar_remover_gerado_univariado.assert_called_once()

    texto = presenter_ordinal_texto.view.exibir_resultado_gerador_univariado.call_args[0][0]
    assert "Mediana" in texto
    assert "Moda" in texto


def test_gerar_univariado_textual_modo_parametrico_retorna_erro(presenter_ordinal_texto):
    tamanho_original = len(presenter_ordinal_texto.valores_ordinais_texto["satisfacao"])

    presenter_ordinal_texto.gerar_dados_univariado("satisfacao", "10", "Preservar estatísticas (paramétrico)")

    texto = presenter_ordinal_texto.view.exibir_resultado_gerador_univariado.call_args[0][0]
    assert texto.startswith("Erro")
    assert len(presenter_ordinal_texto.valores_ordinais_texto["satisfacao"]) == tamanho_original


def test_remover_dados_gerados_univariado_textual_restaura_original(presenter_ordinal_texto):
    tamanho_original = len(presenter_ordinal_texto.valores_ordinais_texto["satisfacao"])

    presenter_ordinal_texto.gerar_dados_univariado("satisfacao", "15", "Preservar estatísticas (bootstrap+ruído)")
    presenter_ordinal_texto.remover_dados_gerados_univariado()

    assert len(presenter_ordinal_texto.valores_ordinais_texto["satisfacao"]) == tamanho_original
    assert presenter_ordinal_texto.dados_gerados_univariado == []


def test_gerar_bivariado_bootstrap_numerico_estende_dados_e_preserva_relacao(presenter):
    tamanho_original = len(presenter.dados_numericos["idade"])

    presenter.gerar_dados_bivariado(
        "idade", "renda", "5", "Preservar correlação original (bootstrap+ruído)", PARAMETROS_BIVARIADO_PADRAO
    )

    assert len(presenter.dados_numericos["idade"]) == tamanho_original + 5
    assert len(presenter.dados_numericos["renda"]) == tamanho_original + 5
    assert len(presenter.data_frame) == len(presenter.data_frame_original) + 5

    texto = presenter.view.exibir_resultado_gerador_bivariado.call_args[0][0]
    assert not texto.startswith("Erro")


def test_colunas_geradoras_bivariado_inclui_ordinal_textual(presenter_ordinal_texto):
    todas, somente_bootstrap = presenter_ordinal_texto._colunas_geradoras_bivariado()

    assert "satisfacao" in todas and "satisfacao" in somente_bootstrap
    assert "idade" in todas and "idade" not in somente_bootstrap


def test_gerar_bivariado_textual_modo_parametrico_retorna_erro(presenter_ordinal_texto):
    presenter_ordinal_texto.gerar_dados_bivariado(
        "satisfacao", "idade", "10", "Preservar correlação original (paramétrico)", PARAMETROS_BIVARIADO_PADRAO
    )

    texto = presenter_ordinal_texto.view.exibir_resultado_gerador_bivariado.call_args[0][0]
    assert texto.startswith("Erro")


def test_gerar_bivariado_textual_bootstrap_gera_pares_validos(presenter_ordinal_texto):
    tamanho_original_satisfacao = len(presenter_ordinal_texto.valores_ordinais_texto["satisfacao"])
    tamanho_original_idade = len(presenter_ordinal_texto.dados_numericos["idade"])
    tamanho_df_original = len(presenter_ordinal_texto.data_frame)

    presenter_ordinal_texto.gerar_dados_bivariado(
        "satisfacao", "idade", "12", "Preservar correlação original (bootstrap+ruído)", PARAMETROS_BIVARIADO_PADRAO
    )

    satisfacao_atual = presenter_ordinal_texto.valores_ordinais_texto["satisfacao"]
    assert len(satisfacao_atual) == tamanho_original_satisfacao + 12
    assert set(satisfacao_atual[-12:]) <= set(CATEGORIAS_SATISFACAO)
    assert len(presenter_ordinal_texto.dados_numericos["idade"]) == tamanho_original_idade + 12
    assert len(presenter_ordinal_texto.data_frame) == tamanho_df_original + 12

    texto = presenter_ordinal_texto.view.exibir_resultado_gerador_bivariado.call_args[0][0]
    assert "Correlação obtida" in texto
    assert "posições codificadas" in texto


def test_remover_dados_gerados_bivariado_textual_restaura_original(presenter_ordinal_texto):
    tamanho_original = len(presenter_ordinal_texto.valores_ordinais_texto["satisfacao"])
    tamanho_df_original = len(presenter_ordinal_texto.data_frame)

    presenter_ordinal_texto.gerar_dados_bivariado(
        "satisfacao", "idade", "8", "Preservar correlação original (bootstrap+ruído)", PARAMETROS_BIVARIADO_PADRAO
    )
    presenter_ordinal_texto.remover_dados_gerados_bivariado()

    assert len(presenter_ordinal_texto.valores_ordinais_texto["satisfacao"]) == tamanho_original
    assert len(presenter_ordinal_texto.data_frame) == tamanho_df_original
