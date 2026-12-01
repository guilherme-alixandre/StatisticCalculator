from __future__ import annotations

import copy
import os
from dataclasses import dataclass, field
from datetime import datetime
from typing import TYPE_CHECKING

import pandas as pd

from interface.modelo_protocol import CalculadoraProtocol
from interface.utils.funcoes_limpeza import MODO_OUTLIERS_LIMITAR, limpar_dados
from interface.utils.leitor_entrada import ler_arquivo
from interface.variaveis.separatriz_enum import TipoSeparatriz
from interface.variaveis.variable_type_service import variable_type
from interface.variaveis.variables_enum import tipoVariavel
from services import (
    correlacao_service,
    detector_service,
    distribuicao_service,
    frequency_service,
    gerador_service,
    grafico_service,
    separatriz_service,
)
from interface.relatorio_metodologia import (
    GLOSSARIO_TEXTOS,
    METODOLOGIA_TEXTOS,
    TITULOS_METODOLOGIA,
    montar_bloco_codigo,
)
from services.correlacao_model import RegressaoLinearModel
from services.distribuicao_model import AjusteDistribuicaoModel
from services.statistic_service import (
    calcular_mediana,
    calcular_moda,
    interpretar_assimetria,
    interpretar_curtose,
)

if TYPE_CHECKING:
    from interface.main_view import MainView

# O Presenter (padrão MVP): recebe eventos da MainView, orquestra leitura/limpeza do
# arquivo, classificação de colunas, chamadas aos services/* para cálculo, formatação
# do texto de resultado e montagem do relatório final. Não desenha nenhuma tela — isso
# é responsabilidade exclusiva de MainView.

PASTA_GRAFICOS_PADRAO = "graficos_gerados"

# Colunas com poucos valores distintos: uma tabela de frequência faz sentido.
LIMITE_VALORES_DISTINTOS_PARA_FREQUENCIA = 20

NOMES_PLURAL_SEPARATRIZ = {
    TipoSeparatriz.QUARTIL: "Quartis",
    TipoSeparatriz.DECIL: "Decis",
    TipoSeparatriz.PERCENTIL: "Percentis",
}

DECLARACAO_USO_DE_IA = (
    "IA foi utilizada no desenvolvimento desta calculadora para: formular e implementar "
    "os cálculos estatísticos em código Python; e gerar/ajustar a impressão dos "
    "relatórios e gráficos produzidos pela aplicação."
)

LIMITE_N_GERADOR = 100_000

# Prévia da base no relatório: limitada em linhas/colunas para não virar um dump gigante
# quando a base for grande demais para caber de forma legível.
LINHAS_PREVIEW_BASE = 12
COLUNAS_PREVIEW_BASE = 8

# Tendências centrais/dispersão/distribuição completas (média, variância, assimetria,
# curtose, ajuste de distribuição) só fazem sentido em escala intervalar/razão.
TIPOS_QUANTITATIVOS = (tipoVariavel.DISCRETA, tipoVariavel.CONTINUA, tipoVariavel.BINARIA)

# Linha divisória exibida entre o bloco de cada coluna no painel "Resultado", para
# deixar claro onde uma coluna termina e a próxima começa.
SEPARADOR_COLUNAS = "\n\n" + "=" * 70 + "\n\n"

MODO_UNIVARIADO_PARAMETRICO = "Preservar estatísticas (paramétrico)"
MODO_UNIVARIADO_BOOTSTRAP = "Preservar estatísticas (bootstrap+ruído)"
MODO_UNIVARIADO_NOVOS_PARAMETROS = "Novos parâmetros"

MODO_BIVARIADO_PRESERVAR = "Preservar correlação original (paramétrico)"
MODO_BIVARIADO_BOOTSTRAP = "Preservar correlação original (bootstrap+ruído)"
MODO_BIVARIADO_NOVOS_PARAMETROS = "Novos parâmetros"


@dataclass
class MainPresenter:
    """Estado e lógica de aplicação de uma sessão: a base lida, as colunas classificadas,
    o modelo de regressão/geradores atuais e quais análises já foram realizadas (usado
    para decidir o que entra na seção de metodologia do relatório)."""

    view: MainView
    service: CalculadoraProtocol
    relatorio_limpeza: dict | None = None
    data_frame: pd.DataFrame | None = field(default=None, init=False)
    classificacao_colunas: dict = field(default_factory=dict, init=False)
    dados_numericos: dict = field(default_factory=dict, init=False)
    modelo_regressao_atual: RegressaoLinearModel | None = field(default=None, init=False)
    colunas_regressao_atual: tuple[str, str] | None = field(default=None, init=False)
    dados_gerados_univariado: list[float] = field(default_factory=list, init=False)
    dados_gerados_bivariado: tuple[list[float], list[float]] = field(default_factory=tuple, init=False)
    analises_realizadas: set[str] = field(default_factory=set, init=False)
    dados_numericos_originais: dict | None = field(default=None, init=False)
    data_frame_original: pd.DataFrame | None = field(default=None, init=False)
    coluna_afetada_gerador_univariado: str | None = field(default=None, init=False)
    colunas_afetadas_gerador_bivariado: tuple[str, str] | None = field(default=None, init=False)
    ordens_categorias_ordinais: dict[str, list[str]] = field(default_factory=dict, init=False)
    nome_arquivo_atual: str | None = field(default=None, init=False)
    # Colunas ordinais QUALITATIVAS (texto, não numéricas) com ordem de categorias
    # conhecida — separadas de dados_numericos porque não são números, mas ainda assim
    # o gerador univariado consegue gerar valores sintéticos para elas (ver
    # _gerar_univariado_textual): só o modo bootstrap+ruído, reamostrando as posições
    # codificadas pela ordem informada e traduzindo de volta para a palavra.
    valores_ordinais_texto: dict[str, list[str]] = field(default_factory=dict, init=False)
    valores_ordinais_texto_originais: dict | None = field(default=None, init=False)


    def processar_entrada_arquivo(self, caminho_arquivo: str, modo_outliers: str = MODO_OUTLIERS_LIMITAR):
        """Lê e limpa o arquivo selecionado pelo usuário e, se tudo der certo, manda a
        View abrir o fluxo de perguntas (colunas ordinais) antes de calcular qualquer coisa.
        `modo_outliers` ("limitar" ou "remover") vem da escolha do usuário na aba "Entrada
        por Arquivo" e decide como a limpeza trata valores fora da faixa do IQR."""
        try:
            if not caminho_arquivo or not isinstance(caminho_arquivo, str):
                raise ValueError("Caminho de arquivo inválido")

            data_frame = ler_arquivo(caminho_arquivo)
            self.data_frame, self.relatorio_limpeza = limpar_dados(data_frame, modo_outliers)
            self.nome_arquivo_atual = os.path.basename(caminho_arquivo)

            self.view.iniciar_perguntas()

        except (ValueError, FileNotFoundError, AttributeError, TypeError):
            self.view.exibir_resultado("Erro: Não foi possível ler o arquivo")


    def processar_dados_ordinais(
        self, colunas_ordinais: list[str], ordens_categorias: dict[str, list[str]] | None = None
    ):
        """Chamado após o fluxo de perguntas da View responder quais colunas são ordinais
        (e em que ordem). Classifica todas as colunas, calcula e exibe o resultado inicial,
        reinicia o estado de dados gerados da sessão anterior e libera as demais abas."""
        if self.data_frame is None:
            self.view.exibir_resultado(
                "Erro: processe um arquivo antes de responder as perguntas"
            )
            return

        self.ordens_categorias_ordinais = ordens_categorias or {}

        try:
            self.classificacao_colunas = variable_type(self.data_frame, colunas_ordinais)
            # Leitura, classificação de tipos, limpeza e o próprio recurso de relatório final
            # acontecem sempre que um arquivo é processado com sucesso — não são "análises"
            # opcionais como correlação/gerador/detector, então entram incondicionalmente.
            self.analises_realizadas.update(("leitura_arquivos", "tipos_variaveis", "limpeza", "relatorio_final"))
            resultado_texto = self._montar_resultado(self.classificacao_colunas)
            self.view.exibir_resultado(resultado_texto)

            self.dados_numericos = {
                coluna: self.data_frame[coluna].dropna().tolist()
                for coluna in self.classificacao_colunas
                if pd.api.types.is_numeric_dtype(self.data_frame[coluna])
            }
            self.valores_ordinais_texto = {
                coluna: self.data_frame[coluna].dropna().tolist()
                for coluna in self.ordens_categorias_ordinais
                if coluna not in self.dados_numericos
            }

            # Novo dataset processado: o backup original é (re)definido e qualquer
            # mescla de dados gerados de uma sessão anterior é descartada.
            self.dados_numericos_originais = copy.deepcopy(self.dados_numericos)
            self.valores_ordinais_texto_originais = copy.deepcopy(self.valores_ordinais_texto)
            self.data_frame_original = self.data_frame.copy(deep=True)
            self.dados_gerados_univariado = []
            self.dados_gerados_bivariado = tuple()
            self.coluna_afetada_gerador_univariado = None
            self.colunas_afetadas_gerador_bivariado = None

            colunas_univariado, colunas_univariado_somente_bootstrap = self._colunas_geradoras_univariado()
            colunas_bivariado, colunas_bivariado_somente_bootstrap = self._colunas_geradoras_bivariado()

            self.view.habilitar_consulta_regiao(list(self.dados_numericos.keys()))
            self.view.habilitar_correlacao(
                list(self.dados_numericos.keys()) if len(self.dados_numericos) >= 2 else []
            )
            self.view.habilitar_gerador_univariado(colunas_univariado, colunas_univariado_somente_bootstrap)
            self.view.habilitar_gerador_bivariado(
                colunas_bivariado if len(colunas_bivariado) >= 2 else [], colunas_bivariado_somente_bootstrap
            )
            self.view.habilitar_detector(list(self.dados_numericos.keys()))

            caminhos_graficos = grafico_service.gerar_graficos_dataframe(
                self.data_frame,
                self.classificacao_colunas,
                PASTA_GRAFICOS_PADRAO,
                self.ordens_categorias_ordinais,
            )
            self.analises_realizadas.add("graficos")
            self.view.exibir_graficos_gerados(caminhos_graficos)

        except (ValueError, AttributeError, TypeError, KeyError):
            self.view.exibir_resultado("Erro: Não foi possível classificar as colunas")


    def consultar_regiao_valor(self, coluna: str, tipo_texto: str, valor_texto: str):
        """Aba "Separatrizes": localiza em qual quartil/decil/percentil um valor informado
        pelo usuário se encaixa, dentro de uma coluna numérica já processada."""
        try:
            if coluna not in self.dados_numericos:
                raise ValueError("Coluna inválida")

            valores = self.dados_numericos[coluna]
            tipo = TipoSeparatriz(tipo_texto.strip().lower())
            valor = float(valor_texto)

            if not separatriz_service.separatriz_aplicavel(valores, tipo):
                self.view.exibir_resultado_regiao(
                    f"Dados insuficientes para calcular {NOMES_PLURAL_SEPARATRIZ[tipo]} nesta coluna "
                    f"(mínimo de {separatriz_service.TAMANHO_MINIMO_POR_TIPO[tipo]} valores)."
                )
                return

            regiao = separatriz_service.identificar_regiao(valores, valor, tipo)
            self.analises_realizadas.add("separatrizes")
            self.view.exibir_resultado_regiao(
                f"O valor {valor:g} está: {regiao.descricao}", METODOLOGIA_TEXTOS["separatrizes"]
            )

        except (ValueError, KeyError, TypeError):
            self.view.exibir_resultado_regiao("Erro: dados inválidos para consulta de região")


    def consultar_correlacao(self, coluna_x: str, coluna_y: str):
        """Aba "Correlação": calcula Pearson e regressão linear entre duas colunas, guarda
        o modelo resultante (para prever_valor_y) e gera o gráfico de dispersão com a reta."""
        try:
            if coluna_x not in self.dados_numericos or coluna_y not in self.dados_numericos:
                raise ValueError("Colunas inválidas")
            if coluna_x == coluna_y:
                raise ValueError("Escolha duas colunas diferentes")

            subconjunto = self.data_frame[[coluna_x, coluna_y]].dropna()
            x = subconjunto[coluna_x].tolist()
            y = subconjunto[coluna_y].tolist()

            modelo = correlacao_service.calcular_regressao_linear(x, y)
            self.modelo_regressao_atual = modelo
            self.colunas_regressao_atual = (coluna_x, coluna_y)
            self.analises_realizadas.add("correlacao_regressao")

            forca = correlacao_service.interpretar_forca_correlacao(modelo.coeficiente_correlacao)
            texto = (
                f"Correlação (r): {modelo.coeficiente_correlacao:.4f} ({forca})\n"
                f"Coeficiente de determinação (R²): {modelo.coeficiente_determinacao:.4f}\n"
                f"Equação da reta: {modelo.equacao}\n"
                f"n = {modelo.n}"
            )
            self.view.exibir_resultado_correlacao(texto, METODOLOGIA_TEXTOS["correlacao_regressao"])

            fig = grafico_service.gerar_grafico_dispersao(x, y, coluna_x, coluna_y, modelo)
            caminho = grafico_service.salvar_grafico(
                fig, PASTA_GRAFICOS_PADRAO, f"dispersao_{coluna_x}_{coluna_y}"
            )
            self.analises_realizadas.add("graficos")
            self.view.exibir_graficos_gerados({f"{coluna_x} x {coluna_y}": caminho})

        except (ValueError, KeyError, TypeError, ZeroDivisionError):
            self.view.exibir_resultado_correlacao("Erro: não foi possível calcular a correlação")


    def prever_valor_y(self, valor_x_texto: str):
        """Aplica a equação da reta do último modelo de regressão calculado (consultar_correlacao)
        a um novo valor de X informado pelo usuário."""
        try:
            if self.modelo_regressao_atual is None:
                raise ValueError("Calcule a correlação antes de prever um valor")

            valor_x = float(valor_x_texto)
            valor_y = correlacao_service.prever_y(self.modelo_regressao_atual, valor_x)

            _, coluna_y = self.colunas_regressao_atual
            self.view.exibir_resultado_previsao(f"{coluna_y} previsto: {valor_y:.4f}")

        except (ValueError, TypeError):
            self.view.exibir_resultado_previsao("Erro: valor inválido para previsão")


    def _colunas_geradoras_univariado(self) -> tuple[list[str], list[str]]:
        """Colunas elegíveis para o gerador univariado: as numéricas de sempre, mais as
        ordinais QUALITATIVAS (texto) com ordem de categorias conhecida — essas últimas
        só aceitam o modo bootstrap+ruído (ver _gerar_univariado_textual), então também
        devolve essa sublista separada para a View restringir o combo de modo."""
        colunas_texto = list(self.valores_ordinais_texto.keys())
        todas = list(self.dados_numericos.keys()) + colunas_texto
        return todas, colunas_texto


    def gerar_dados_univariado(
        self,
        coluna_origem: str | None,
        n_texto: str,
        modo_texto: str,
        media_texto: str | None = None,
        desvio_texto: str | None = None,
    ):
        """Aba "Geradores" (univariado): gera `n` valores sintéticos para `coluna_origem`
        no modo escolhido (paramétrico, bootstrap+ruído, ou mirando uma nova média/desvio
        para a coluna combinada) e, se aceito, mescla os dados gerados na coluna. Se
        `coluna_origem` for ordinal textual, delega para _gerar_univariado_textual."""
        try:
            n = int(n_texto)
            if not 1 <= n <= LIMITE_N_GERADOR:
                raise ValueError("N fora do intervalo permitido")

            if coluna_origem in self.valores_ordinais_texto:
                self._gerar_univariado_textual(coluna_origem, n, modo_texto)
                return

            if coluna_origem not in self.dados_numericos:
                raise ValueError("Selecione uma coluna de origem válida")

            originais = self.dados_numericos[coluna_origem]
            muito_distorcido = False

            if modo_texto == MODO_UNIVARIADO_NOVOS_PARAMETROS:
                media = float(media_texto)
                desvio = float(desvio_texto)
                dados, muito_distorcido = gerador_service.gerar_dados_para_atingir_meta(
                    originais, media, desvio, n
                )
            elif modo_texto == MODO_UNIVARIADO_PARAMETRICO:
                dados = gerador_service.gerar_dados_preservando_estatisticas(originais, n)
            elif modo_texto == MODO_UNIVARIADO_BOOTSTRAP:
                dados = gerador_service.gerar_dados_bootstrap_jitter(originais, n)
            else:
                raise ValueError("Modo inválido")

            if muito_distorcido and not self.view.confirmar_geracao_distorcida(
                f'Para a coluna "{coluna_origem}" atingir a média/desvio desejados, os {n} '
                "valores novos precisam ficar muito distantes da dispersão original dos dados."
            ):
                self.view.exibir_resultado_gerador_univariado("Geração cancelada pelo usuário.")
                return

            self.dados_gerados_univariado = dados
            self._desfazer_merge_univariado()
            self._mesclar_dados_univariado(coluna_origem, dados)
            self._atualizar_combos_apos_merge()
            self.view.habilitar_remover_gerado_univariado()
            self.analises_realizadas.add("gerador_univariado")
            resultado = self.service.calcular_estatisticas(dados)

            texto = (
                f"Dados gerados: n={n} (adicionados à coluna \"{coluna_origem}\")\n"
                f"Média: {resultado.media:.4f} | Desvio Padrão: {resultado.desvio_padrao:.4f}\n"
                f"Assimetria: {resultado.assimetria:.4f} | Curtose: {resultado.curtose:.4f}"
            )
            self.view.exibir_resultado_gerador_univariado(texto, METODOLOGIA_TEXTOS["gerador_univariado"])

            fig = grafico_service.gerar_grafico_coluna(
                pd.Series(dados), tipoVariavel.CONTINUA, "Dados Gerados (Univariado)"
            )
            caminho = grafico_service.salvar_grafico(fig, PASTA_GRAFICOS_PADRAO, "gerado_univariado")
            self.analises_realizadas.add("graficos")
            self.view.exibir_graficos_gerados({"Dados Gerados (Univariado)": caminho})

        except ValueError as exc:
            self.view.exibir_resultado_gerador_univariado(f"Erro: {exc}")
        except (TypeError, KeyError):
            self.view.exibir_resultado_gerador_univariado("Erro: parâmetros inválidos para geração")


    def _gerar_univariado_textual(self, coluna_origem: str, n: int, modo_texto: str):
        """Gera `n` categorias sintéticas para uma coluna ordinal QUALITATIVA (texto, com
        ordem de categorias conhecida — ver ordens_categorias_ordinais): codifica os
        valores atuais pela ordem informada (0, 1, 2...), reamostra essas posições via
        bootstrap+ruído, arredonda cada uma para o nível válido mais próximo e traduz de
        volta para a palavra correspondente. Só o modo bootstrap faz sentido aqui — os
        modos paramétrico/novos-parâmetros pressupõem uma escala contínua, que uma
        categoria ordinal não tem (daí a Normal arredondada não reproduzir bem as
        proporções reais de cada categoria, ao contrário da reamostragem)."""
        if modo_texto != MODO_UNIVARIADO_BOOTSTRAP:
            raise ValueError(
                'colunas ordinais qualitativas só podem ser geradas no modo '
                '"Preservar estatísticas (bootstrap+ruído)"'
            )

        ordem = self.ordens_categorias_ordinais[coluna_origem]
        valores_atuais = self.valores_ordinais_texto[coluna_origem]
        codigos = self._codificar_por_ordem(valores_atuais, ordem)
        if codigos is None:
            raise ValueError("a ordem de categorias informada não corresponde aos valores desta coluna")

        codigos_gerados = gerador_service.gerar_dados_bootstrap_jitter(codigos, n)
        limite_superior = len(ordem) - 1
        palavras_geradas = self._decodificar_por_ordem(codigos_gerados, ordem)

        self._desfazer_merge_univariado()
        self.valores_ordinais_texto[coluna_origem] = valores_atuais + palavras_geradas
        self.coluna_afetada_gerador_univariado = coluna_origem
        self.dados_gerados_univariado = palavras_geradas

        self._atualizar_combos_apos_merge()
        self.view.habilitar_remover_gerado_univariado()
        self.analises_realizadas.add("gerador_univariado")

        mediana_codigo = calcular_mediana(codigos_gerados)
        indice_mediana = min(max(round(mediana_codigo), 0), limite_superior)
        modas = calcular_moda(palavras_geradas)

        texto = (
            f'Dados gerados: n={n} (adicionados à coluna "{coluna_origem}", ordinal qualitativa)\n'
            f"Mediana: {ordem[indice_mediana]} (posição {mediana_codigo:.2f})\n"
            f"Moda: [{', '.join(str(m) for m in modas)}]"
        )
        self.view.exibir_resultado_gerador_univariado(texto, METODOLOGIA_TEXTOS["gerador_univariado"])

        fig = grafico_service.gerar_grafico_coluna(
            pd.Series(palavras_geradas), tipoVariavel.ORDINAL, "Dados Gerados (Univariado)", ordem
        )
        caminho = grafico_service.salvar_grafico(fig, PASTA_GRAFICOS_PADRAO, "gerado_univariado")
        self.analises_realizadas.add("graficos")
        self.view.exibir_graficos_gerados({"Dados Gerados (Univariado)": caminho})


    def _colunas_geradoras_bivariado(self) -> tuple[list[str], list[str]]:
        """Colunas elegíveis para o gerador bivariado: as numéricas de sempre, mais as
        ordinais QUALITATIVAS (texto) com ordem conhecida — essas últimas só aceitam o
        modo bootstrap+ruído quando emparelhadas (ver gerar_dados_bivariado), já que os
        modos paramétrico/novos-parâmetros pressupõem uma escala contínua."""
        colunas_texto = list(self.valores_ordinais_texto.keys())
        todas = list(self.dados_numericos.keys()) + colunas_texto
        return todas, colunas_texto


    def gerar_dados_bivariado(
        self,
        coluna_x: str | None,
        coluna_y: str | None,
        n_texto: str,
        modo_texto: str,
        parametros: dict,
    ):
        """Aba "Geradores" (bivariado): gera `n` pares sintéticos para `coluna_x`/`coluna_y`,
        preservando a correlação original (de forma paramétrica ou por reamostragem conjunta
        dos pares — bootstrap+ruído) ou mirando novos parâmetros, e mescla os pares gerados
        no DataFrame. Se X ou Y for ordinal qualitativa (texto), só o bootstrap é aceito: os
        valores são codificados pela ordem informada antes de gerar, e traduzidos de volta
        para a categoria correspondente depois."""
        try:
            n = int(n_texto)
            if not 1 <= n <= LIMITE_N_GERADOR:
                raise ValueError("N fora do intervalo permitido")

            colunas_validas = set(self.dados_numericos) | set(self.valores_ordinais_texto)
            if coluna_x not in colunas_validas or coluna_y not in colunas_validas:
                raise ValueError("Selecione colunas válidas")
            if coluna_x == coluna_y:
                raise ValueError("Escolha duas colunas diferentes")

            ordem_x = self.ordens_categorias_ordinais.get(coluna_x) if coluna_x in self.valores_ordinais_texto else None
            ordem_y = self.ordens_categorias_ordinais.get(coluna_y) if coluna_y in self.valores_ordinais_texto else None

            if (ordem_x or ordem_y) and modo_texto != MODO_BIVARIADO_BOOTSTRAP:
                raise ValueError(
                    'quando X ou Y é uma coluna ordinal qualitativa, só o modo "Preservar '
                    'correlação original (bootstrap+ruído)" está disponível'
                )

            subconjunto = self.data_frame[[coluna_x, coluna_y]].dropna()
            x_brutos = subconjunto[coluna_x].tolist()
            y_brutos = subconjunto[coluna_y].tolist()

            x_originais = self._codificar_por_ordem(x_brutos, ordem_x) if ordem_x else x_brutos
            y_originais = self._codificar_por_ordem(y_brutos, ordem_y) if ordem_y else y_brutos
            if x_originais is None or y_originais is None:
                raise ValueError("a ordem de categorias informada não corresponde aos valores desta coluna")

            muito_distorcido = False

            if modo_texto == MODO_BIVARIADO_BOOTSTRAP:
                x, y = gerador_service.gerar_dados_bivariados_bootstrap_jitter(x_originais, y_originais, n)
            elif modo_texto == MODO_BIVARIADO_PRESERVAR:
                x, y = gerador_service.gerar_dados_bivariados_preservando_correlacao(
                    x_originais, y_originais, n
                )
            elif modo_texto == MODO_BIVARIADO_NOVOS_PARAMETROS:
                x, y, muito_distorcido = gerador_service.gerar_dados_bivariados_para_atingir_meta(
                    x_originais,
                    y_originais,
                    float(parametros["media_x"]),
                    float(parametros["desvio_x"]),
                    float(parametros["media_y"]),
                    float(parametros["desvio_y"]),
                    float(parametros["correlacao"]),
                    n,
                )
            else:
                raise ValueError("Modo inválido")

            if muito_distorcido and not self.view.confirmar_geracao_distorcida(
                f'Para as colunas "{coluna_x}"/"{coluna_y}" atingirem as médias/desvios/correlação '
                f"desejados, os {n} pares novos precisam ficar muito distantes da dispersão original."
            ):
                self.view.exibir_resultado_gerador_bivariado("Geração cancelada pelo usuário.")
                return

            r_obtido = correlacao_service.calcular_correlacao_pearson(x, y)

            fig = grafico_service.gerar_grafico_dispersao(
                x, y, coluna_x, coluna_y,
                categorias_x=ordem_x, categorias_y=ordem_y,
            )
            caminho = grafico_service.salvar_grafico(fig, PASTA_GRAFICOS_PADRAO, "gerado_bivariado")

            # Decodifica de volta para a categoria (string) só depois de calcular correlação
            # e gerar o gráfico com as posições — o que de fato é mesclado na base é a palavra.
            x_para_mesclar = self._decodificar_por_ordem(x, ordem_x) if ordem_x else x
            y_para_mesclar = self._decodificar_por_ordem(y, ordem_y) if ordem_y else y

            self.dados_gerados_bivariado = (x_para_mesclar, y_para_mesclar)
            self._desfazer_merge_bivariado()
            self._mesclar_dados_bivariado(coluna_x, coluna_y, x_para_mesclar, y_para_mesclar)
            self._atualizar_combos_apos_merge()
            self.view.habilitar_remover_gerado_bivariado()
            self.analises_realizadas.add("gerador_bivariado")
            self.analises_realizadas.add("graficos")
            self.view.exibir_graficos_gerados({"Dados Gerados (Bivariado)": caminho})

            aviso_ordinal = " (correlação calculada sobre as posições codificadas)" if (ordem_x or ordem_y) else ""
            texto = (
                f'n={n} (adicionados às colunas "{coluna_x}"/"{coluna_y}")\n'
                f"Correlação obtida: {r_obtido:.4f}{aviso_ordinal}"
            )
            self.view.exibir_resultado_gerador_bivariado(texto, METODOLOGIA_TEXTOS["gerador_bivariado"])

        except ValueError as exc:
            self.view.exibir_resultado_gerador_bivariado(f"Erro: {exc}")
        except (TypeError, KeyError):
            self.view.exibir_resultado_gerador_bivariado("Erro: parâmetros inválidos para geração")


    def _mesclar_dados_univariado(self, coluna_origem: str, dados: list[float]):
        # Soma os valores gerados à lista de dados_numericos da coluna de origem (nunca
        # cria coluna nova); guarda qual coluna foi afetada para poder desfazer depois.
        nova_lista = list(self.dados_numericos[coluna_origem])
        nova_lista.extend(dados)
        self.dados_numericos[coluna_origem] = nova_lista
        self.coluna_afetada_gerador_univariado = coluna_origem


    def _desfazer_merge_univariado(self):
        # Restaura a coluna afetada a partir do backup original — chamado antes de uma
        # nova geração (para não acumular gerações antigas) e ao remover dados. A coluna
        # pode ter sido numérica (dados_numericos) ou ordinal qualitativa/texto
        # (valores_ordinais_texto, ver _gerar_univariado_textual) — nunca as duas.
        coluna = self.coluna_afetada_gerador_univariado
        if coluna is None:
            return

        if self.dados_numericos_originais is not None and coluna in self.dados_numericos_originais:
            self.dados_numericos[coluna] = list(self.dados_numericos_originais[coluna])
        elif self.valores_ordinais_texto_originais is not None and coluna in self.valores_ordinais_texto_originais:
            self.valores_ordinais_texto[coluna] = list(self.valores_ordinais_texto_originais[coluna])

        self.coluna_afetada_gerador_univariado = None


    def _mesclar_dados_bivariado(self, coluna_x: str, coluna_y: str, x: list, y: list):
        # Soma os pares gerados ao dicionário certo de cada coluna (numérica ou ordinal
        # qualitativa/texto — nunca os dois) e também a self.data_frame.
        for coluna, valores in ((coluna_x, x), (coluna_y, y)):
            if coluna in self.dados_numericos:
                self.dados_numericos[coluna] = list(self.dados_numericos[coluna]) + list(valores)
            elif coluna in self.valores_ordinais_texto:
                self.valores_ordinais_texto[coluna] = list(self.valores_ordinais_texto[coluna]) + list(valores)

        # O bivariado precisa afetar `data_frame` (além de dados_numericos/valores_ordinais_texto)
        # porque consultar_correlacao/detectar_coluna usam data_frame[[x, y]].dropna() para obter
        # pares sincronizados — o univariado nunca lê data_frame, por isso não precisa desse passo.
        linhas_novas = pd.DataFrame({coluna_x: x, coluna_y: y})
        self.data_frame = pd.concat([self.data_frame, linhas_novas], ignore_index=True)

        self.colunas_afetadas_gerador_bivariado = (coluna_x, coluna_y)


    def _desfazer_merge_bivariado(self):
        # Restaura dados_numericos/valores_ordinais_texto e data_frame das colunas afetadas
        # a partir dos backups originais — mesmo papel de _desfazer_merge_univariado, mas
        # para o par X/Y (que pode misturar uma coluna numérica com uma ordinal textual).
        if self.colunas_afetadas_gerador_bivariado is None:
            return

        for coluna in self.colunas_afetadas_gerador_bivariado:
            if self.dados_numericos_originais is not None and coluna in self.dados_numericos_originais:
                self.dados_numericos[coluna] = list(self.dados_numericos_originais[coluna])
            elif self.valores_ordinais_texto_originais is not None and coluna in self.valores_ordinais_texto_originais:
                self.valores_ordinais_texto[coluna] = list(self.valores_ordinais_texto_originais[coluna])

        if self.data_frame_original is not None:
            self.data_frame = self.data_frame_original.copy(deep=True)

        self.colunas_afetadas_gerador_bivariado = None


    def _atualizar_combos_apos_merge(self):
        # Reenvia a lista atual de colunas numéricas para a View, para os combos de
        # todas as abas refletirem o tamanho novo das colunas após gerar/remover dados.
        colunas = list(self.dados_numericos.keys())
        colunas_univariado, colunas_univariado_somente_bootstrap = self._colunas_geradoras_univariado()
        colunas_bivariado, colunas_bivariado_somente_bootstrap = self._colunas_geradoras_bivariado()

        self.view.habilitar_consulta_regiao(colunas)
        self.view.habilitar_correlacao(colunas if len(colunas) >= 2 else [])
        self.view.habilitar_gerador_univariado(colunas_univariado, colunas_univariado_somente_bootstrap)
        self.view.habilitar_gerador_bivariado(
            colunas_bivariado if len(colunas_bivariado) >= 2 else [], colunas_bivariado_somente_bootstrap
        )
        self.view.habilitar_detector(colunas)


    def remover_dados_gerados_univariado(self):
        """Botão "Remover dados gerados" (univariado): descarta os valores sintéticos
        e restaura a coluna afetada ao estado original."""
        self._desfazer_merge_univariado()
        self.dados_gerados_univariado = []
        self._atualizar_combos_apos_merge()
        self.view.exibir_resultado_gerador_univariado("Dados gerados removidos; dados originais restaurados.")


    def remover_dados_gerados_bivariado(self):
        """Botão "Remover dados gerados" (bivariado): descarta os pares sintéticos
        e restaura as colunas afetadas ao estado original."""
        self._desfazer_merge_bivariado()
        self.dados_gerados_bivariado = tuple()
        self._atualizar_combos_apos_merge()
        self.view.exibir_resultado_gerador_bivariado("Dados gerados removidos; dados originais restaurados.")


    def detectar_coluna(self, coluna: str, coluna_correlacao_opcional: str | None = None):
        """Aba "Detector": roda as heurísticas de dados artificiais em `coluna`; se uma
        segunda coluna for informada, inclui também a heurística de correlação exata."""
        try:
            if coluna not in self.dados_numericos:
                raise ValueError("Coluna inválida")

            valores = self.dados_numericos[coluna]
            tipo = self.classificacao_colunas.get(coluna, tipoVariavel.CONTINUA)

            par = None
            if (
                coluna_correlacao_opcional
                and self.data_frame is not None
                and coluna_correlacao_opcional in self.dados_numericos
                and coluna_correlacao_opcional != coluna
            ):
                subconjunto = self.data_frame[[coluna, coluna_correlacao_opcional]].dropna()
                par = (subconjunto[coluna].tolist(), subconjunto[coluna_correlacao_opcional].tolist())

            relatorio = detector_service.detectar_dados_artificiais(valores, tipo, par)
            self.analises_realizadas.add("detector")
            self.view.exibir_resultado_deteccao(self._formatar_relatorio_deteccao(relatorio))

        except (ValueError, KeyError, TypeError):
            self.view.exibir_resultado_deteccao("Erro: não foi possível analisar a coluna selecionada")


    def detectar_todas_colunas(self):
        """Botão "Detectar todas as colunas": roda o detector em cada coluna numérica e
        resume o veredito de todas em uma única listagem."""
        try:
            if not self.dados_numericos:
                raise ValueError("Nenhuma coluna numérica disponível para detectar")

            linhas = ["==== RESUMO POR COLUNA ===="]
            for coluna, valores in self.dados_numericos.items():
                tipo = self.classificacao_colunas.get(coluna, tipoVariavel.CONTINUA)
                relatorio = detector_service.detectar_dados_artificiais(valores, tipo)
                linhas.append(
                    f" {coluna} ({tipo.value}): {relatorio.quantidade_suspeitas} heurística(s) "
                    f"suspeita(s) — {relatorio.veredito}"
                )

            self.analises_realizadas.add("detector")
            self.view.exibir_resultado_deteccao("\n".join(linhas))

        except (ValueError, KeyError, TypeError):
            self.view.exibir_resultado_deteccao("Erro: não foi possível analisar as colunas")


    def detectar_dados_gerados(self, qual: str):
        """Botões "Testar dados gerados": roda o detector só sobre os valores sintéticos
        da última geração (`qual` = "univariado" ou "bivariado"), não sobre a coluna toda."""
        try:
            if qual == "univariado":
                valores = self.dados_gerados_univariado
                par = None
            elif qual == "bivariado":
                if not self.dados_gerados_bivariado:
                    raise ValueError("Nenhum dado bivariado gerado ainda")
                x, y = self.dados_gerados_bivariado
                valores = x
                par = (x, y)
            else:
                raise ValueError("Tipo de dado gerado inválido")

            if not valores:
                raise ValueError("Nenhum dado gerado ainda")

            relatorio = detector_service.detectar_dados_artificiais(valores, tipoVariavel.CONTINUA, par)
            self.analises_realizadas.add("detector")
            self.view.exibir_resultado_deteccao(self._formatar_relatorio_deteccao(relatorio))

        except (ValueError, KeyError, TypeError):
            self.view.exibir_resultado_deteccao("Erro: nenhum dado gerado disponível para testar")


    @staticmethod
    def _formatar_relatorio_deteccao(relatorio) -> str:
        """Formata um RelatorioDeteccaoModel em texto: uma linha [SUSPEITO]/[OK] por
        heurística, seguida do veredito final e da fórmula/lógica do detector."""
        linhas = []

        for h in relatorio.heuristicas:
            marca = "[SUSPEITO]" if h.suspeito else "[OK]"
            valor_str = f"{h.valor_medido:.4f}" if h.valor_medido is not None else "N/A"
            linhas.append(f"{marca} {h.nome}: valor={valor_str} (referência: {h.referencia})\n   {h.explicacao}")

        linhas.append(
            f"\nVeredito: {relatorio.quantidade_suspeitas} heurística(s) suspeita(s) — {relatorio.veredito}"
        )
        linhas.append(f"[Fórmula/lógica] {METODOLOGIA_TEXTOS['detector']}")

        return "\n\n".join(linhas)


    def montar_secao_metodologia(self) -> str:
        """Monta a seção "METODOLOGIA" do relatório: um bloco (título + glossário +
        fórmula/lógica + código-fonte) para cada tópico que de fato foi usado nesta
        sessão (`self.analises_realizadas`) — tópicos não usados não aparecem."""
        blocos = []

        for chave in METODOLOGIA_TEXTOS:
            if chave not in self.analises_realizadas:
                continue

            titulo = TITULOS_METODOLOGIA.get(chave, chave)
            glossario = GLOSSARIO_TEXTOS.get(chave, "")
            formula = METODOLOGIA_TEXTOS[chave]

            bloco = f"--- {titulo} ---"
            if glossario:
                bloco += f"\n\n{glossario}"
            bloco += f"\n\n[Fórmula/lógica] {formula}"

            codigo = montar_bloco_codigo(chave)
            if codigo:
                bloco = f"{bloco}\n\n[Código-fonte das funções usadas]\n\n{codigo}"

            blocos.append(bloco)

        return "\n\n".join(blocos)


    def _montar_cabecalho_relatorio(self) -> str:
        # Bloco ```titulo (ver relatorio_pdf_service): primeira linha vira o título da
        # capa do PDF, as demais vão como metadados (arquivo, dimensões, data/hora).
        linhas = ["RELATÓRIO DE ANÁLISE ESTATÍSTICA"]

        if self.nome_arquivo_atual:
            linhas.append(f"Base de dados: {self.nome_arquivo_atual}")
        if self.data_frame is not None:
            n_linhas, n_colunas = self.data_frame.shape
            linhas.append(f"Linhas: {n_linhas} | Colunas: {n_colunas}")
        linhas.append(f"Gerado em: {datetime.now().strftime('%d/%m/%Y %H:%M')}")

        return "```titulo\n" + "\n".join(linhas) + "\n```"


    def _formatar_preview_base(self, data_frame: pd.DataFrame) -> tuple[str, str]:
        """Retorna (titulo_com_dimensoes, tabela_formatada) para exibir uma prévia da base
        no relatório — limitada em linhas/colunas para caber de forma legível na página."""
        total_linhas, total_colunas = data_frame.shape
        colunas_exibidas = list(data_frame.columns[:COLUNAS_PREVIEW_BASE])
        preview = data_frame[colunas_exibidas].head(LINHAS_PREVIEW_BASE)

        avisos = []
        if total_linhas > LINHAS_PREVIEW_BASE:
            avisos.append(f"{LINHAS_PREVIEW_BASE} de {total_linhas} linhas")
        if total_colunas > COLUNAS_PREVIEW_BASE:
            avisos.append(f"{COLUNAS_PREVIEW_BASE} de {total_colunas} colunas")

        titulo = f"{total_linhas} linha(s) × {total_colunas} coluna(s)"
        if avisos:
            titulo += f" — exibindo {', '.join(avisos)}"

        return titulo, preview.to_string(index=False)


    def _formatar_preview_univariado_gerado(self) -> str:
        # O gerador univariado só estende a lista de valores de uma coluna (dados_numericos);
        # ele nunca cria linhas novas em self.data_frame (ver _mesclar_dados_univariado), então
        # não há uma "base modificada" completa para exibir — só os valores novos em si.
        coluna = self.coluna_afetada_gerador_univariado
        valores = self.dados_gerados_univariado
        amostra = valores[:LINHAS_PREVIEW_BASE]

        aviso = f" (exibindo {len(amostra)} de {len(valores)})" if len(valores) > len(amostra) else ""
        # Numéricos (gerador numérico) viram "12.3400"; palavras (gerador ordinal
        # qualitativo — ver _gerar_univariado_textual) ficam como estão.
        tabela = "\n".join(f"{valor:.4f}" if isinstance(valor, (int, float)) else str(valor) for valor in amostra)

        return (
            f'Valores sintéticos gerados para "{coluna}"{aviso} — o gerador univariado só '
            "estende essa coluna, sem criar linhas completas na base:\n"
            f"```tabela\n{tabela}\n```"
        )


    def montar_secao_bases(self) -> str:
        """Monta a seção "BASE DE DADOS" do relatório: prévia da base original (já limpa)
        e, se algum gerador foi usado na sessão, também uma prévia dos dados sintéticos."""
        if self.data_frame_original is None:
            return ""

        partes = ["==== BASE DE DADOS ===="]

        titulo_original, tabela_original = self._formatar_preview_base(self.data_frame_original)
        partes.append(
            f"Base original (após limpeza automática) — {titulo_original}\n"
            f"```tabela\n{tabela_original}\n```"
        )

        if self.dados_gerados_bivariado and self.colunas_afetadas_gerador_bivariado and self.data_frame is not None:
            x, _ = self.dados_gerados_bivariado
            coluna_x, coluna_y = self.colunas_afetadas_gerador_bivariado
            descricao = f'{len(x)} par(es) adicionado(s) a "{coluna_x}"/"{coluna_y}"'
            titulo_modificada, tabela_modificada = self._formatar_preview_base(self.data_frame)
            partes.append(
                f"Base com dados gerados ({descricao}) — {titulo_modificada}\n"
                f"```tabela\n{tabela_modificada}\n```"
            )
        elif self.dados_gerados_univariado and self.coluna_afetada_gerador_univariado:
            partes.append(self._formatar_preview_univariado_gerado())

        return "\n\n".join(partes)


    def montar_relatorio_completo(self, texto_resultado_atual: str) -> str:
        """Chamado pela View ao clicar em "Salvar relatório": junta cabeçalho, o texto
        de resultado já exibido na tela, a prévia das bases, a metodologia das análises
        realizadas e a declaração fixa de uso de IA em um único texto exportável."""
        cabecalho = self._montar_cabecalho_relatorio()
        secao_bases = self.montar_secao_bases()
        secao_metodologia = self.montar_secao_metodologia()

        partes = [cabecalho, texto_resultado_atual]
        if secao_bases:
            partes.append(secao_bases)
        if secao_metodologia:
            partes.append(f"==== METODOLOGIA ====\n{secao_metodologia}")
        partes.append(f"==== USO DE IA NESTE TRABALHO ====\n{DECLARACAO_USO_DE_IA}")

        return "\n\n".join(partes)


    def _montar_resultado(self, classificacao_colunas: dict) -> str:
        """Monta o texto exibido no painel "Resultado" logo após processar o arquivo:
        um bloco por coluna (separados por uma linha divisória, ver SEPARADOR_COLUNAS),
        o relatório da limpeza automática e as fórmulas/lógica dos cálculos usados nesta
        passada (consultado por `_formatar_bloco_formulas_usadas`)."""
        self._topicos_formula_atual = set()
        blocos_colunas = []

        for coluna, tipo in classificacao_colunas.items():
            bloco = self._montar_bloco_coluna(coluna, tipo)
            if bloco:
                blocos_colunas.append(bloco)

        if not blocos_colunas:
            return "Nenhuma coluna numérica encontrada no arquivo"

        linhas_resultado = [SEPARADOR_COLUNAS.join(blocos_colunas)]
        linhas_resultado.append(self._montar_bloco_relatorio_limpeza())

        formulas = self._formatar_bloco_formulas_usadas()
        if formulas:
            linhas_resultado.append(formulas)

        return "\n\n".join(linhas_resultado)


    def _formatar_bloco_formulas_usadas(self) -> str:
        # Mostra, junto do resultado na tela (antes de salvar o relatório), as fórmulas dos
        # tópicos tocados nesta chamada de _montar_resultado (self._topicos_formula_atual).
        topicos = getattr(self, "_topicos_formula_atual", set())
        textos = [METODOLOGIA_TEXTOS[chave] for chave in METODOLOGIA_TEXTOS if chave in topicos]

        if not textos:
            return ""

        return "\n\n".join(["==== FÓRMULAS/LÓGICA UTILIZADAS ===="] + textos)


    def _montar_bloco_coluna(self, coluna: str, tipo: tipoVariavel) -> str | None:
        # Decide qual conjunto de estatísticas calcular para a coluna de acordo com o
        # tipoVariavel: quantitativa, ordinal numérica, ordinal textual (com/sem ordem
        # informada) ou nominal/binária — cada caminho tem um nível diferente de cálculo
        # bem definido para a escala de medida da coluna.
        valores = self.data_frame[coluna].dropna().tolist()
        if not valores:
            return None

        partes = [f" Coluna: {coluna} ({tipo.value})"]
        numerica = pd.api.types.is_numeric_dtype(self.data_frame[coluna])

        if numerica and tipo in TIPOS_QUANTITATIVOS:
            partes.append(self._formatar_bloco_quantitativo(valores, tipo))
        elif numerica and tipo == tipoVariavel.ORDINAL:
            partes.append(self._formatar_bloco_ordinal(valores))
        elif tipo == tipoVariavel.ORDINAL and coluna in self.ordens_categorias_ordinais:
            # Ordinal textual com ordem de categorias informada nas perguntas:
            # ranqueia pela ordem dada para poder calcular mediana/separatrizes.
            ordem = self.ordens_categorias_ordinais[coluna]
            codificados = self._codificar_por_ordem(valores, ordem)
            if codificados is not None:
                partes.append(self._formatar_bloco_ordinal(codificados, legenda_ordem=ordem))
            else:
                partes.append(self._formatar_bloco_categorico(
                    valores,
                    "a ordem de categorias informada não corresponde aos valores encontrados "
                    "nesta coluna — apenas a moda foi calculada",
                ))
        elif tipo == tipoVariavel.ORDINAL:
            partes.append(self._formatar_bloco_categorico(
                valores,
                "mediana e separatrizes exigiriam a ordem das categorias, que não foi informada",
            ))
        else:
            # Nominal, ou binária sem codificação numérica: só a moda é bem definida.
            partes.append(self._formatar_bloco_categorico(valores))

        partes.append(self._formatar_bloco_frequencia(valores, tipo))
        self.analises_realizadas.add("frequencias")
        self._topicos_formula_atual.add("frequencias")

        return "\n".join(parte for parte in partes if parte)


    def _formatar_bloco_quantitativo(self, valores: list[float], tipo: tipoVariavel) -> str:
        # Coluna quantitativa (ou binária): calcula tendência central, dispersão, forma da
        # distribuição, separatrizes e sugere um ajuste de distribuição teórica.
        resultado = self.service.calcular_estatisticas(valores)
        self.analises_realizadas.update(("tendencias_centrais", "dispersao", "assimetria_curtose"))
        self._topicos_formula_atual.update(("tendencias_centrais", "dispersao", "assimetria_curtose"))
        modas_str = ", ".join(f"{m:.2f}" for m in resultado.moda)

        partes = [
            "   Tendência central:\n"
            f"   • Média: {resultado.media:.2f}\n"
            f"   • Mediana: {resultado.mediana:.2f}\n"
            f"   • Moda: [{modas_str}]\n"
            "   Dispersão:\n"
            f"   • Variância: {resultado.variancia:.2f}\n"
            f"   • Desvio Padrão: {resultado.desvio_padrao:.2f}\n"
            f"   • Amplitude: {resultado.amplitude:.2f}\n"
            f"   • IQR (Q3-Q1): {resultado.iqr:.2f}\n"
            f"   • Coef. Variação: {resultado.coeficiente_variacao:.2f}%\n"
            "   Forma da distribuição:\n"
            f"   • Assimetria: {resultado.assimetria:.2f} "
            f"({interpretar_assimetria(resultado.assimetria)})\n"
            f"   • Curtose: {resultado.curtose:.2f} "
            f"({interpretar_curtose(resultado.curtose)})"
        ]

        bloco_separatrizes = self._formatar_bloco_separatrizes(valores)
        if bloco_separatrizes:
            partes.append(bloco_separatrizes)
            self.analises_realizadas.add("separatrizes")
            self._topicos_formula_atual.add("separatrizes")

        ajuste = distribuicao_service.sugerir_distribuicao(valores, tipo)
        if ajuste is not None:
            partes.append(self._formatar_bloco_distribuicao(ajuste))
            if ajuste.aplicavel:
                self.analises_realizadas.add("distribuicao")
                self._topicos_formula_atual.add("distribuicao")

        return "\n".join(partes)


    def _formatar_bloco_ordinal(self, valores: list[float], legenda_ordem: list[str] | None = None) -> str:
        # Ordinal tem ordem mas não distância numérica definida entre categorias:
        # mediana/moda/separatrizes fazem sentido; média/variância/assimetria/
        # curtose/ajuste de distribuição não (exigem escala intervalar/razão).
        self.analises_realizadas.add("tendencias_centrais")
        self._topicos_formula_atual.add("tendencias_centrais")

        mediana = calcular_mediana(valores)
        modas = calcular_moda(valores)
        cabecalho = ""

        if legenda_ordem is None:
            mediana_str = f"{mediana:.2f}"
            modas_str = ", ".join(f"{m:.2f}" for m in modas)
        else:
            def rotular(posicao: float) -> str:
                indice = round(posicao)
                return legenda_ordem[indice] if 0 <= indice < len(legenda_ordem) else f"{posicao:.2f}"

            legenda = ", ".join(f"{i}={categoria}" for i, categoria in enumerate(legenda_ordem))
            cabecalho = f"   (categorias codificadas pela ordem informada: {legenda})\n"
            mediana_str = f"{rotular(mediana)} (posição {mediana:.2f})"
            modas_str = ", ".join(rotular(m) for m in modas)

        partes = [
            f"{cabecalho}"
            f"   • Mediana: {mediana_str}\n"
            f"   • Moda: [{modas_str}]\n"
            f"   (ordinal: média, variância e ajuste de distribuição não são calculados "
            f"— escala sem distância numérica definida entre categorias)"
        ]

        bloco_separatrizes = self._formatar_bloco_separatrizes(valores)
        if bloco_separatrizes:
            partes.append(bloco_separatrizes)
            self.analises_realizadas.add("separatrizes")
            self._topicos_formula_atual.add("separatrizes")

        return "\n".join(partes)


    def _formatar_bloco_categorico(self, valores: list, aviso: str = "") -> str:
        # Nominal, ou ordinal sem ordem numérica utilizável: só a moda é bem definida
        # (sem ordem entre categorias não há como calcular mediana/separatrizes).
        self.analises_realizadas.add("tendencias_centrais")
        self._topicos_formula_atual.add("tendencias_centrais")
        modas_str = ", ".join(str(m) for m in calcular_moda(valores))

        bloco = f"   • Moda: [{modas_str}]"
        if aviso:
            bloco += f"\n   ({aviso})"

        return bloco


    @staticmethod
    def _codificar_por_ordem(valores: list, ordem: list[str]) -> list[float] | None:
        """Converte categorias textuais em posições numéricas (0, 1, 2...) segundo `ordem`,
        para permitir calcular mediana/separatrizes; devolve None se algum valor não
        constar em `ordem` (ordem informada não corresponde aos dados)."""
        posicao_por_categoria = {categoria: posicao for posicao, categoria in enumerate(ordem)}
        try:
            return [float(posicao_por_categoria[valor]) for valor in valores]
        except KeyError:
            return None


    @staticmethod
    def _decodificar_por_ordem(codigos: list[float], ordem: list[str]) -> list[str]:
        """Inverso de _codificar_por_ordem: arredonda cada posição codificada (pode ter
        vindo de uma geração com ruído) para o nível válido mais próximo e traduz de
        volta para a categoria correspondente — usado pelos geradores uni/bivariado
        quando a coluna de origem é ordinal qualitativa (texto)."""
        limite_superior = len(ordem) - 1
        return [ordem[min(max(round(codigo), 0), limite_superior)] for codigo in codigos]


    @staticmethod
    def _formatar_bloco_separatrizes(valores: list[float]) -> str:
        """Formata quartis e decis (quando houver dados suficientes) em texto; percentis
        não são listados aqui — ficam disponíveis por consulta na aba "Separatrizes"."""
        linhas = ["   Separatrizes:"]

        for tipo in (TipoSeparatriz.QUARTIL, TipoSeparatriz.DECIL):
            if not separatriz_service.separatriz_aplicavel(valores, tipo):
                continue

            separatrizes = separatriz_service.calcular_separatrizes(valores, tipo)
            prefixo = "Q" if tipo == TipoSeparatriz.QUARTIL else "D"
            valores_fmt = ", ".join(f"{prefixo}{k}={v:.2f}" for k, v in separatrizes.items())
            linhas.append(f"     • {NOMES_PLURAL_SEPARATRIZ[tipo]}: {valores_fmt}")

        if separatriz_service.separatriz_aplicavel(valores, TipoSeparatriz.PERCENTIL):
            linhas.append('     • Percentis: disponíveis na aba "Separatrizes" (consulta por valor)')

        return "\n".join(linhas) if len(linhas) > 1 else ""


    @staticmethod
    def _formatar_bloco_distribuicao(ajuste: AjusteDistribuicaoModel) -> str:
        """Formata o resultado de distribuicao_service.sugerir_distribuicao em texto:
        motivo de não-aplicabilidade, ou distribuição/parâmetros/fórmula/erro de ajuste."""
        if not ajuste.aplicavel:
            return f"   Distribuição ajustada: não aplicável ({ajuste.motivo})"

        parametros_fmt = ", ".join(f"{nome}={valor:.3g}" for nome, valor in ajuste.parametros.items())

        return (
            f"   Distribuição ajustada: {ajuste.distribuicao.value} ({parametros_fmt})\n"
            f"     • {ajuste.formula}\n"
            f"     • Erro médio de aderência: {ajuste.erro_medio_absoluto:.2f}%"
        )


    @staticmethod
    def _formatar_bloco_frequencia(valores: list, tipo: tipoVariavel) -> str:
        """Formata a tabela de frequência (absoluta/relativa/acumulada) de uma coluna;
        omite a tabela se houver valores distintos demais para caber de forma legível."""
        if tipo != tipoVariavel.CONTINUA and len(set(valores)) > LIMITE_VALORES_DISTINTOS_PARA_FREQUENCIA:
            return "   Distribuição de frequência: muitos valores distintos, tabela omitida"

        distribuicao = frequency_service.calcular_distribuicao_frequencia_por_tipo(valores, tipo)
        linhas = ["   Distribuição de frequência:"]

        for item in distribuicao:
            linhas.append(
                f"     • {item.valor}: absoluta={item.absoluta}, "
                f"relativa={item.relativa:.1f}%, acumulada={item.acumulada}, "
                f"acumulada%={item.acumulada_relativa:.1f}%"
            )

        return "\n".join(linhas)


    def _montar_bloco_relatorio_limpeza(self) -> str:
        # Resume as contagens produzidas por funcoes_limpeza.limpar_dados (duplicados,
        # nulos preenchidos, outliers ajustados) para o texto exibido na tela. O rótulo
        # da linha de outliers varia conforme o modo escolhido pelo usuário (ver
        # funcoes_limpeza.tratar_valores_fora_de_faixa): "limitar" ajusta valores sem
        # descartar linhas, "remover" descarta a linha inteira.
        relatorio = self.relatorio_limpeza or {}
        modo_outliers = relatorio.get("modo_outliers", MODO_OUTLIERS_LIMITAR)
        rotulo_outliers = (
            "linhas removidas por outliers" if modo_outliers == "remover" else "outliers limitados (clip)"
        )

        return (
            "\n==== RELATÓRIO DA LIMPEZA ====\n"
            f"* duplicados removidos: {relatorio.get('duplicados_removidos', 0)}\n"
            f"* nulos preenchidos: {relatorio.get('valores_faltantes_tratados', 0)}\n"
            f"* {rotulo_outliers}: {relatorio.get('outliers_ajustados', 0)}"
        )
