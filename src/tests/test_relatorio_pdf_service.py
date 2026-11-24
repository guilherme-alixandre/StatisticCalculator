import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from services import relatorio_pdf_service


def test_gerar_relatorio_pdf_sem_graficos_cria_arquivo(tmp_path):
    caminho = tmp_path / "relatorio.pdf"

    relatorio_pdf_service.gerar_relatorio_pdf(caminho, "Linha 1\nLinha 2\n\nLinha 3", {})

    assert caminho.exists()
    assert caminho.stat().st_size > 0


def test_gerar_relatorio_pdf_com_grafico_inclui_pagina_de_imagem(tmp_path):
    caminho_imagem = tmp_path / "grafico.png"
    fig, ax = plt.subplots()
    ax.plot([1, 2, 3])
    fig.savefig(caminho_imagem)
    plt.close(fig)

    caminho_pdf = tmp_path / "relatorio.pdf"
    relatorio_pdf_service.gerar_relatorio_pdf(
        caminho_pdf, "Texto do relatório", {"Gráfico de teste": str(caminho_imagem)}
    )

    assert caminho_pdf.exists()
    assert caminho_pdf.stat().st_size > 0


def test_gerar_relatorio_pdf_ignora_grafico_com_caminho_inexistente(tmp_path):
    caminho_pdf = tmp_path / "relatorio.pdf"

    relatorio_pdf_service.gerar_relatorio_pdf(
        caminho_pdf, "Texto", {"Gráfico inexistente": str(tmp_path / "nao_existe.png")}
    )

    assert caminho_pdf.exists()


def test_gerar_relatorio_pdf_com_texto_vazio_nao_quebra(tmp_path):
    caminho_pdf = tmp_path / "relatorio.pdf"

    relatorio_pdf_service.gerar_relatorio_pdf(caminho_pdf, "", {})

    assert caminho_pdf.exists()


def test_gerar_relatorio_pdf_com_bloco_de_codigo_nao_quebra(tmp_path):
    caminho_pdf = tmp_path / "relatorio.pdf"
    texto = (
        "Texto explicativo antes do código.\n\n"
        "modulo.py :: minha_funcao\n"
        "```python\n"
        "def minha_funcao(x):\n"
        "    return x + 1\n"
        "```\n\n"
        "Texto depois do código."
    )

    relatorio_pdf_service.gerar_relatorio_pdf(caminho_pdf, texto, {})

    assert caminho_pdf.exists()
    assert caminho_pdf.stat().st_size > 0


def test_gerar_relatorio_pdf_imagem_corrompida_nao_impede_as_demais(tmp_path):
    caminho_boa = tmp_path / "boa.png"
    fig, ax = plt.subplots()
    ax.plot([1, 2, 3])
    fig.savefig(caminho_boa)
    plt.close(fig)

    caminho_corrompida = tmp_path / "corrompida.png"
    caminho_corrompida.write_bytes(b"isto nao e um png valido")

    caminho_pdf = tmp_path / "relatorio.pdf"
    relatorio_pdf_service.gerar_relatorio_pdf(
        caminho_pdf,
        "Texto",
        {"Corrompida": str(caminho_corrompida), "Boa": str(caminho_boa)},
    )

    assert caminho_pdf.exists()
    assert caminho_pdf.stat().st_size > 0


def test_dividir_em_segmentos_nao_cria_pagina_em_branco_entre_codigos_consecutivos():
    # Reproduz o formato real de montar_bloco_codigo: vários blocos ```python
    # unidos por "\n\n", um por função documentada no mesmo tópico.
    texto = (
        "modulo.py :: funcao_a\n"
        "```python\n"
        "def funcao_a():\n"
        "    pass\n"
        "```\n\n"
        "modulo.py :: funcao_b\n"
        "```python\n"
        "def funcao_b():\n"
        "    pass\n"
        "```"
    )

    segmentos = relatorio_pdf_service._dividir_em_segmentos(texto)

    tipos = [s[0] for s in segmentos]
    assert tipos == ["codigo", "codigo"]
    assert segmentos[0][1] == "modulo.py :: funcao_a"
    assert segmentos[1][1] == "modulo.py :: funcao_b"


def test_dividir_em_segmentos_separa_prosa_e_codigo_com_titulo():
    texto = (
        "Prosa antes.\n"
        "modulo.py :: funcao\n"
        "```python\n"
        "def funcao():\n"
        "    pass\n"
        "```\n"
        "Prosa depois."
    )

    segmentos = relatorio_pdf_service._dividir_em_segmentos(texto)

    tipos = [s[0] for s in segmentos]
    assert tipos == ["prosa", "codigo", "prosa"]
    assert segmentos[1][1] == "modulo.py :: funcao"
    assert segmentos[1][2] == ["def funcao():", "    pass"]


def test_dividir_em_segmentos_reconhece_bloco_de_titulo_e_tabela():
    texto = (
        "```titulo\n"
        "RELATÓRIO DE ANÁLISE ESTATÍSTICA\n"
        "Base de dados: dados.csv\n"
        "```\n\n"
        "Base original — 3 linha(s) x 2 coluna(s)\n"
        "```tabela\n"
        "idade renda\n"
        "20 2000\n"
        "```"
    )

    segmentos = relatorio_pdf_service._dividir_em_segmentos(texto)

    tipos = [s[0] for s in segmentos]
    assert tipos == ["titulo", "tabela"]
    assert segmentos[0][2] == ["RELATÓRIO DE ANÁLISE ESTATÍSTICA", "Base de dados: dados.csv"]
    assert segmentos[1][1] == "Base original — 3 linha(s) x 2 coluna(s)"
    assert segmentos[1][2] == ["idade renda", "20 2000"]


def test_gerar_relatorio_pdf_com_capa_e_tabela_nao_quebra(tmp_path):
    caminho_pdf = tmp_path / "relatorio.pdf"
    texto = (
        "```titulo\n"
        "RELATÓRIO DE ANÁLISE ESTATÍSTICA\n"
        "Gerado em: 24/11/2026\n"
        "```\n\n"
        "==== BASE DE DADOS ====\n\n"
        "Base original — 2 linha(s) x 1 coluna(s)\n"
        "```tabela\n"
        "idade\n"
        "20\n"
        "21\n"
        "```"
    )

    relatorio_pdf_service.gerar_relatorio_pdf(caminho_pdf, texto, {})

    assert caminho_pdf.exists()
    assert caminho_pdf.stat().st_size > 0
