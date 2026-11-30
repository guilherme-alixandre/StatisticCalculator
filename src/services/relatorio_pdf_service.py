# Converte o texto do relatório final (com blocos ```python/```tabela/```titulo) em um PDF
# visual paginado: capa, prosa com cabeçalhos destacados, código-fonte, tabelas e gráficos.
import textwrap
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.image as mpimg
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages

LARGURA_PAGINA_POL = 8.27
ALTURA_PAGINA_POL = 11.69
LARGURA_COLUNA_TEXTO = 100
LINHAS_CODIGO_POR_PAGINA = 75
MARCADOR_CERCA_CODIGO = "```"

# Tag depois da cerca de abertura (```python, ```tabela, ```titulo) -> como o bloco é
# renderizado no PDF. Uma tag desconhecida (ou cerca sem tag) cai em "codigo" por padrão.
TAGS_PARA_TIPO = {
    "python": "codigo",
    "tabela": "tabela",
    "titulo": "titulo",
}

COR_DESTAQUE = "#1f4e79"
COR_CODIGO_FUNDO = "#f0f0f0"
COR_CODIGO_BORDA = "#bbbbbb"
COR_TABELA_FUNDO = "#eaf2fb"
COR_TABELA_BORDA = "#4a78a8"

MARGEM_ESQUERDA = 0.05
MARGEM_DIREITA = 0.95
TOPO_CONTEUDO = 0.97
RODAPE_CONTEUDO = 0.04
ALTURA_LINHA_PROSA = 0.0125


def gerar_relatorio_pdf(caminho_pdf: str | Path, texto: str, graficos: dict[str, str]) -> None:
    """Gera um PDF visual do relatório: capa com título/metadados, blocos de prosa com
    cabeçalhos de seção destacados, tabelas de prévia da base de dados, blocos de
    código-fonte (fonte monoespaçada e fundo destacado) e uma página por gráfico da sessão."""
    with PdfPages(caminho_pdf) as pdf:
        for tipo, titulo, linhas in _dividir_em_segmentos(texto):
            if tipo == "codigo":
                _adicionar_paginas_codigo(pdf, titulo, linhas)
            elif tipo == "tabela":
                _adicionar_paginas_tabela(pdf, titulo, linhas)
            elif tipo == "titulo":
                _adicionar_pagina_capa(pdf, linhas)
            else:
                _adicionar_paginas_prosa(pdf, linhas)

        _adicionar_paginas_graficos(pdf, graficos)


def _dividir_em_segmentos(texto: str) -> list[tuple[str, str, list[str]]]:
    """Separa o texto em segmentos ('prosa', '', [...]) e blocos cercados por ``` com uma
    tag (```python/```tabela/```titulo — ver relatorio_metodologia e main_presenter),
    cada um associado a um estilo diferente de página no PDF."""
    segmentos: list[tuple[str, str, list[str]]] = []
    prosa_atual: list[str] = []
    bloco_atual: list[str] = []
    titulo_bloco = ""
    tipo_bloco_atual: str | None = None

    for linha in texto.splitlines():
        eh_cerca = linha.strip().startswith(MARCADOR_CERCA_CODIGO)

        if eh_cerca and tipo_bloco_atual is None:
            tag = linha.strip()[len(MARCADOR_CERCA_CODIGO):].strip().lower()
            tipo_bloco_atual = TAGS_PARA_TIPO.get(tag, "codigo")

            if prosa_atual and prosa_atual[-1].strip():
                titulo_bloco = prosa_atual.pop().strip()
            else:
                titulo_bloco = ""
            # Descarta linhas em branco que sobraram só por causa do "\n\n" entre blocos
            # consecutivos (ver montar_bloco_codigo) — senão cada uma viraria uma página
            # de prosa vazia no PDF.
            if prosa_atual and any(l.strip() for l in prosa_atual):
                segmentos.append(("prosa", "", list(prosa_atual)))
            prosa_atual = []
            continue

        if eh_cerca and tipo_bloco_atual is not None:
            segmentos.append((tipo_bloco_atual, titulo_bloco, list(bloco_atual)))
            bloco_atual = []
            titulo_bloco = ""
            tipo_bloco_atual = None
            continue

        (bloco_atual if tipo_bloco_atual is not None else prosa_atual).append(linha)

    if (prosa_atual and any(l.strip() for l in prosa_atual)) or not segmentos:
        segmentos.append(("prosa", "", prosa_atual))

    return segmentos


def _adicionar_pagina_capa(pdf: PdfPages, linhas: list[str]) -> None:
    """Renderiza um bloco ```titulo (primeira linha = título principal, demais = metadados
    como arquivo/dimensões/data) como uma página de capa, em vez de texto corrido."""
    fig = plt.figure(figsize=(LARGURA_PAGINA_POL, ALTURA_PAGINA_POL))
    fig.patch.set_facecolor("white")
    ax = fig.add_axes((0, 0, 1, 1))
    ax.axis("off")

    ax.add_patch(plt.Rectangle(
        (0, 0.76), 1, 0.24, transform=ax.transAxes, facecolor=COR_DESTAQUE, edgecolor="none",
    ))

    titulo_principal = linhas[0] if linhas else "Relatório"
    ax.text(
        0.5, 0.88, titulo_principal, transform=ax.transAxes, fontsize=22, fontweight="bold",
        color="white", ha="center", va="center", family="sans-serif",
    )

    metadados = linhas[1:]
    if metadados:
        ax.text(
            0.5, 0.62, "\n".join(metadados), transform=ax.transAxes, fontsize=11,
            color="#333333", ha="center", va="top", family="sans-serif", linespacing=2.0,
        )

    ax.text(
        0.5, 0.05, "Calculadora Estatística — relatório gerado automaticamente",
        transform=ax.transAxes, fontsize=8, color="#999999", ha="center", va="bottom",
    )

    pdf.savefig(fig)
    plt.close(fig)


def _eh_cabecalho_secao(linha: str) -> bool:
    """Reconhece uma linha no formato "==== TÍTULO ====" usada para marcar seções do relatório."""
    texto = linha.strip()
    return len(texto) > 8 and texto.startswith("====") and texto.endswith("====")


def _preparar_linhas_prosa(linhas_originais: list[str]) -> list[tuple[str, bool]]:
    """Quebra as linhas na largura da página, preservando cabeçalhos de seção ("==== X ====")
    intactos e marcados para renderização destacada. Retorna pares (texto, eh_cabecalho)."""
    preparadas: list[tuple[str, bool]] = []
    for linha in linhas_originais:
        if _eh_cabecalho_secao(linha):
            preparadas.append((linha.strip().strip("=").strip(), True))
        else:
            for quebrada in textwrap.wrap(linha, LARGURA_COLUNA_TEXTO) or [""]:
                preparadas.append((quebrada, False))

    return preparadas


def _adicionar_paginas_prosa(pdf: PdfPages, linhas_originais: list[str]) -> None:
    """Divide as linhas de prosa em páginas, respeitando um peso máximo por página (cabeçalhos pesam mais)."""
    itens = _preparar_linhas_prosa(linhas_originais)
    peso_maximo_por_pagina = (TOPO_CONTEUDO - RODAPE_CONTEUDO) / ALTURA_LINHA_PROSA

    pagina: list[tuple[str, bool]] = []
    peso_usado = 0.0

    for item in itens:
        peso = 3.0 if item[1] else 1.0
        if pagina and peso_usado + peso > peso_maximo_por_pagina:
            _renderizar_pagina_prosa(pdf, pagina)
            pagina = []
            peso_usado = 0.0
        pagina.append(item)
        peso_usado += peso

    if pagina or not itens:
        _renderizar_pagina_prosa(pdf, pagina)


def _renderizar_pagina_prosa(pdf: PdfPages, itens: list[tuple[str, bool]]) -> None:
    """Desenha uma única página de texto corrido, destacando cabeçalhos de seção com linha divisória."""
    fig = plt.figure(figsize=(LARGURA_PAGINA_POL, ALTURA_PAGINA_POL))
    fig.patch.set_facecolor("white")
    ax = fig.add_axes((0, 0, 1, 1))
    ax.axis("off")

    y = TOPO_CONTEUDO
    for texto, eh_cabecalho in itens:
        if eh_cabecalho:
            y -= ALTURA_LINHA_PROSA * 0.6
            ax.text(
                MARGEM_ESQUERDA, y, texto, transform=ax.transAxes, fontsize=12,
                fontweight="bold", color=COR_DESTAQUE, family="sans-serif", va="top",
            )
            y -= ALTURA_LINHA_PROSA * 1.3
            ax.plot(
                [MARGEM_ESQUERDA, MARGEM_DIREITA], [y, y],
                transform=ax.transAxes, color=COR_DESTAQUE, linewidth=0.8,
            )
            y -= ALTURA_LINHA_PROSA * 1.1
        else:
            ax.text(
                MARGEM_ESQUERDA, y, texto, transform=ax.transAxes, fontsize=8,
                family="monospace", color="#222222", va="top",
            )
            y -= ALTURA_LINHA_PROSA

    pdf.savefig(fig)
    plt.close(fig)


def _adicionar_paginas_codigo(pdf: PdfPages, titulo: str, linhas: list[str]) -> None:
    """Renderiza um bloco de código-fonte em uma ou mais páginas (fonte monoespaçada, fundo destacado)."""
    for inicio in range(0, len(linhas) or 1, LINHAS_CODIGO_POR_PAGINA):
        bloco = linhas[inicio:inicio + LINHAS_CODIGO_POR_PAGINA]
        continuacao = " (continuação)" if inicio > 0 else ""

        fig = plt.figure(figsize=(LARGURA_PAGINA_POL, ALTURA_PAGINA_POL))
        fig.patch.set_facecolor("white")
        ax = fig.add_axes((0, 0, 1, 1))
        ax.axis("off")
        ax.add_patch(plt.Rectangle(
            (0.03, 0.02), 0.94, 0.96, transform=ax.transAxes,
            facecolor=COR_CODIGO_FUNDO, edgecolor=COR_CODIGO_BORDA, linewidth=0.8,
        ))
        if titulo:
            ax.text(
                0.05, 0.965, f"{titulo}{continuacao}", transform=ax.transAxes,
                fontsize=9, fontweight="bold", color=COR_DESTAQUE, family="monospace", va="top",
            )
        ax.text(
            0.05, 0.93, "\n".join(bloco), transform=ax.transAxes,
            fontsize=7, family="monospace", va="top",
        )
        pdf.savefig(fig)
        plt.close(fig)


def _adicionar_paginas_tabela(pdf: PdfPages, titulo: str, linhas: list[str]) -> None:
    """Mesmo esquema de paginação de _adicionar_paginas_codigo, mas com um estilo visual
    próprio (azul claro) para diferenciar prévias de base de dados de código-fonte."""
    for inicio in range(0, len(linhas) or 1, LINHAS_CODIGO_POR_PAGINA):
        bloco = linhas[inicio:inicio + LINHAS_CODIGO_POR_PAGINA]
        continuacao = " (continuação)" if inicio > 0 else ""

        fig = plt.figure(figsize=(LARGURA_PAGINA_POL, ALTURA_PAGINA_POL))
        fig.patch.set_facecolor("white")
        ax = fig.add_axes((0, 0, 1, 1))
        ax.axis("off")
        ax.add_patch(plt.Rectangle(
            (0.03, 0.02), 0.94, 0.96, transform=ax.transAxes,
            facecolor=COR_TABELA_FUNDO, edgecolor=COR_TABELA_BORDA, linewidth=0.8,
        ))
        if titulo:
            ax.text(
                0.05, 0.965, f"{titulo}{continuacao}", transform=ax.transAxes,
                fontsize=10, fontweight="bold", color=COR_DESTAQUE, family="sans-serif", va="top",
            )
        ax.text(
            0.05, 0.92, "\n".join(bloco), transform=ax.transAxes,
            fontsize=7.5, family="monospace", va="top",
        )
        pdf.savefig(fig)
        plt.close(fig)


def _adicionar_paginas_graficos(pdf: PdfPages, graficos: dict[str, str]) -> None:
    """Adiciona uma página por gráfico .png gerado na sessão, ignorando os que não existem/falham ao abrir."""
    for nome, caminho in graficos.items():
        if not Path(caminho).exists():
            continue

        try:
            imagem = mpimg.imread(caminho)
            fig, ax = plt.subplots(figsize=(LARGURA_PAGINA_POL, ALTURA_PAGINA_POL * 0.7))
            ax.imshow(imagem)
            ax.axis("off")
            ax.set_title(nome, fontsize=10)
            pdf.savefig(fig)
            plt.close(fig)
        except Exception:
            # Uma imagem corrompida/incompleta não deve impedir os demais gráficos
            # (nem o restante do relatório) de serem incluídos no PDF — o PIL pode
            # lançar vários tipos de erro (SyntaxError, OSError, ValueError, etc.)
            # para arquivos de imagem inválidos, então o catch aqui é intencionalmente amplo.
            plt.close("all")
            continue
