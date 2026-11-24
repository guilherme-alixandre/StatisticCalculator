import inspect
from unittest.mock import Mock

import pandas as pd

from interface.main_presenter import MainPresenter
from interface.relatorio_metodologia import (
    GLOSSARIO_TEXTOS,
    METODOLOGIA_TEXTOS,
    TITULOS_METODOLOGIA,
    montar_bloco_codigo,
)
from services import correlacao_service, statistic_service


def test_montar_secao_metodologia_vazia_sem_analises():
    presenter = MainPresenter(view=Mock(), service=Mock())

    assert presenter.montar_secao_metodologia() == ""


def test_montar_secao_metodologia_inclui_so_as_chaves_presentes():
    presenter = MainPresenter(view=Mock(), service=Mock())
    presenter.analises_realizadas.add("correlacao_regressao")

    secao = presenter.montar_secao_metodologia()

    assert METODOLOGIA_TEXTOS["correlacao_regressao"] in secao
    assert METODOLOGIA_TEXTOS["detector"] not in secao


def test_montar_relatorio_completo_usa_placeholder_quando_uso_de_ia_vazio():
    presenter = MainPresenter(view=Mock(), service=Mock())

    relatorio = presenter.montar_relatorio_completo("texto base")

    assert "texto base" in relatorio
    assert "USO DE IA" in relatorio
    assert "[Descreva aqui" in relatorio
    assert "DESENVOLVIMENTO" in relatorio


def test_montar_relatorio_completo_usa_texto_informado():
    presenter = MainPresenter(view=Mock(), service=Mock())

    relatorio = presenter.montar_relatorio_completo("texto base", "Usei para revisar o código.")

    assert "Usei para revisar o código." in relatorio
    assert "[Descreva aqui" not in relatorio


def test_montar_relatorio_completo_sem_secao_metodologia_quando_nada_realizado():
    presenter = MainPresenter(view=Mock(), service=Mock())

    relatorio = presenter.montar_relatorio_completo("texto base")

    assert "METODOLOGIA" not in relatorio


def test_montar_relatorio_completo_inclui_metodologia_quando_ha_analises():
    presenter = MainPresenter(view=Mock(), service=Mock())
    presenter.analises_realizadas.add("gerador_univariado")

    relatorio = presenter.montar_relatorio_completo("texto base")

    assert "METODOLOGIA" in relatorio
    assert METODOLOGIA_TEXTOS["gerador_univariado"] in relatorio


def test_montar_bloco_codigo_extrai_codigo_fonte_real():
    codigo = montar_bloco_codigo("correlacao_regressao")

    assert "def calcular_correlacao_pearson" in codigo
    assert "def calcular_regressao_linear" in codigo
    assert "correlacao_service.py" in codigo


def test_montar_secao_metodologia_inclui_codigo_fonte_das_funcoes():
    presenter = MainPresenter(view=Mock(), service=Mock())
    presenter.analises_realizadas.add("correlacao_regressao")

    secao = presenter.montar_secao_metodologia()

    assert "[Código-fonte das funções usadas]" in secao
    assert "def calcular_correlacao_pearson" in secao
    assert inspect.getsource(correlacao_service.calcular_regressao_linear).rstrip() in secao


def test_montar_secao_metodologia_inclui_explicacao_dos_graficos():
    presenter = MainPresenter(view=Mock(), service=Mock())
    presenter.analises_realizadas.add("graficos")

    secao = presenter.montar_secao_metodologia()

    assert METODOLOGIA_TEXTOS["graficos"] in secao
    assert "def gerar_grafico_coluna" in secao


def test_metodologia_tem_os_15_topicos_dos_requisitos_na_ordem_certa():
    # As chaves devem bater exatamente com os 8 itens da prévia + 7 da versão final do
    # enunciado, cada um com título, explicação (glossário) e fórmula/lógica próprios.
    chaves_esperadas = [
        "leitura_arquivos", "tipos_variaveis", "limpeza", "frequencias",
        "tendencias_centrais", "separatrizes", "dispersao", "graficos",
        "distribuicao", "assimetria_curtose", "correlacao_regressao",
        "gerador_univariado", "gerador_bivariado", "detector", "relatorio_final",
    ]

    assert list(METODOLOGIA_TEXTOS.keys()) == chaves_esperadas
    assert set(GLOSSARIO_TEXTOS.keys()) == set(chaves_esperadas)
    assert set(TITULOS_METODOLOGIA.keys()) == set(chaves_esperadas)


def test_montar_secao_metodologia_inclui_glossario_antes_da_formula():
    presenter = MainPresenter(view=Mock(), service=Mock())
    presenter.analises_realizadas.add("separatrizes")

    secao = presenter.montar_secao_metodologia()

    assert TITULOS_METODOLOGIA["separatrizes"] in secao
    assert GLOSSARIO_TEXTOS["separatrizes"] in secao
    assert METODOLOGIA_TEXTOS["separatrizes"] in secao
    assert secao.index(GLOSSARIO_TEXTOS["separatrizes"]) < secao.index(METODOLOGIA_TEXTOS["separatrizes"])


def test_processar_arquivo_ativa_os_quatro_topicos_sempre_presentes(tmp_path, monkeypatch):
    import interface.main_presenter as main_presenter_module
    monkeypatch.setattr(main_presenter_module, "PASTA_GRAFICOS_PADRAO", tmp_path)

    mock_view = Mock()
    presenter = MainPresenter(view=mock_view, service=statistic_service)
    presenter.data_frame = pd.DataFrame({"idade": [20, 21, 22, 23, 24]})
    presenter.relatorio_limpeza = {}

    presenter.processar_dados_ordinais([])

    for chave in ("leitura_arquivos", "tipos_variaveis", "limpeza", "relatorio_final"):
        assert chave in presenter.analises_realizadas


def test_gerador_univariado_e_bivariado_tem_topicos_separados():
    presenter = MainPresenter(view=Mock(), service=Mock())
    presenter.analises_realizadas.add("gerador_univariado")

    secao = presenter.montar_secao_metodologia()

    assert METODOLOGIA_TEXTOS["gerador_univariado"] in secao
    assert METODOLOGIA_TEXTOS["gerador_bivariado"] not in secao


