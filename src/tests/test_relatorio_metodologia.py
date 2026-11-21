from unittest.mock import Mock

from interface.main_presenter import MainPresenter
from interface.relatorio_metodologia import METODOLOGIA_TEXTOS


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
    presenter.analises_realizadas.add("gerador")

    relatorio = presenter.montar_relatorio_completo("texto base")

    assert "METODOLOGIA" in relatorio
    assert METODOLOGIA_TEXTOS["gerador"] in relatorio
