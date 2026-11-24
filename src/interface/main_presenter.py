from __future__ import annotations

import copy
import os
from dataclasses import dataclass, field
from datetime import datetime
from typing import TYPE_CHECKING

import pandas as pd

from interface.modelo_protocol import CalculadoraProtocol
from interface.utils.funcoes_limpeza import limpar_dados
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

PASTA_GRAFICOS_PADRAO = "graficos_gerados"

# Colunas com poucos valores distintos: uma tabela de frequência faz sentido.
LIMITE_VALORES_DISTINTOS_PARA_FREQUENCIA = 20

NOMES_PLURAL_SEPARATRIZ = {
    TipoSeparatriz.QUARTIL: "Quartis",
    TipoSeparatriz.DECIL: "Decis",
    TipoSeparatriz.PERCENTIL: "Percentis",
}

LIMITE_N_GERADOR = 100_000

# Prévia da base no relatório: limitada em linhas/colunas para não virar um dump gigante
# quando a base for grande demais para caber de forma legível.
LINHAS_PREVIEW_BASE = 12
COLUNAS_PREVIEW_BASE = 8

# Tendências centrais/dispersão/distribuição completas (média, variância, assimetria,
# curtose, ajuste de distribuição) só fazem sentido em escala intervalar/razão.
TIPOS_QUANTITATIVOS = (tipoVariavel.DISCRETA, tipoVariavel.CONTINUA, tipoVariavel.BINARIA)

MODO_UNIVARIADO_PARAMETRICO = "Preservar estatísticas (paramétrico)"
MODO_UNIVARIADO_BOOTSTRAP = "Preservar estatísticas (bootstrap+ruído)"
MODO_UNIVARIADO_NOVOS_PARAMETROS = "Novos parâmetros"

MODO_BIVARIADO_PRESERVAR = "Preservar correlação original"
MODO_BIVARIADO_NOVOS_PARAMETROS = "Novos parâmetros"


@dataclass
class MainPresenter:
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


    def processar_entrada_arquivo(self, caminho_arquivo: str):
        try:
            if not caminho_arquivo or not isinstance(caminho_arquivo, str):
                raise ValueError("Caminho de arquivo inválido")

            data_frame = ler_arquivo(caminho_arquivo)
            self.data_frame, self.relatorio_limpeza = limpar_dados(data_frame)
            self.nome_arquivo_atual = os.path.basename(caminho_arquivo)

            self.view.iniciar_perguntas()

        except (ValueError, FileNotFoundError, AttributeError, TypeError):
            self.view.exibir_resultado("Erro: Não foi possível ler o arquivo")


    def processar_dados_ordinais(
        self, colunas_ordinais: list[str], ordens_categorias: dict[str, list[str]] | None = None
    ):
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

            # Novo dataset processado: o backup original é (re)definido e qualquer
            # mescla de dados gerados de uma sessão anterior é descartada.
            self.dados_numericos_originais = copy.deepcopy(self.dados_numericos)
            self.data_frame_original = self.data_frame.copy(deep=True)
            self.dados_gerados_univariado = []
            self.dados_gerados_bivariado = tuple()
            self.coluna_afetada_gerador_univariado = None
            self.colunas_afetadas_gerador_bivariado = None

            self.view.habilitar_consulta_regiao(list(self.dados_numericos.keys()))
            self.view.habilitar_correlacao(
                list(self.dados_numericos.keys()) if len(self.dados_numericos) >= 2 else []
            )
            self.view.habilitar_gerador_univariado(list(self.dados_numericos.keys()))
            self.view.habilitar_gerador_bivariado(
                list(self.dados_numericos.keys()) if len(self.dados_numericos) >= 2 else []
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
        try:
            if self.modelo_regressao_atual is None:
                raise ValueError("Calcule a correlação antes de prever um valor")

            valor_x = float(valor_x_texto)
            valor_y = correlacao_service.prever_y(self.modelo_regressao_atual, valor_x)

            _, coluna_y = self.colunas_regressao_atual
            self.view.exibir_resultado_previsao(f"{coluna_y} previsto: {valor_y:.4f}")

        except (ValueError, TypeError):
            self.view.exibir_resultado_previsao("Erro: valor inválido para previsão")


    def gerar_dados_univariado(
        self,
        coluna_origem: str | None,
        n_texto: str,
        modo_texto: str,
        media_texto: str | None = None,
        desvio_texto: str | None = None,
    ):
        try:
            n = int(n_texto)
            if not 1 <= n <= LIMITE_N_GERADOR:
                raise ValueError("N fora do intervalo permitido")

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


    def gerar_dados_bivariado(
        self,
        coluna_x: str | None,
        coluna_y: str | None,
        n_texto: str,
        modo_texto: str,
        parametros: dict,
    ):
        try:
            n = int(n_texto)
            if not 1 <= n <= LIMITE_N_GERADOR:
                raise ValueError("N fora do intervalo permitido")

            if coluna_x not in self.dados_numericos or coluna_y not in self.dados_numericos:
                raise ValueError("Selecione colunas válidas")
            if coluna_x == coluna_y:
                raise ValueError("Escolha duas colunas diferentes")

            subconjunto = self.data_frame[[coluna_x, coluna_y]].dropna()
            x_originais = subconjunto[coluna_x].tolist()
            y_originais = subconjunto[coluna_y].tolist()
            muito_distorcido = False

            if modo_texto == MODO_BIVARIADO_PRESERVAR:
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

            self.dados_gerados_bivariado = (x, y)
            self._desfazer_merge_bivariado()
            self._mesclar_dados_bivariado(coluna_x, coluna_y, x, y)
            self._atualizar_combos_apos_merge()
            self.view.habilitar_remover_gerado_bivariado()
            self.analises_realizadas.add("gerador_bivariado")
            r_obtido = correlacao_service.calcular_correlacao_pearson(x, y)

            texto = f'n={n} (adicionados às colunas "{coluna_x}"/"{coluna_y}")\nCorrelação obtida: {r_obtido:.4f}'
            self.view.exibir_resultado_gerador_bivariado(texto, METODOLOGIA_TEXTOS["gerador_bivariado"])

            fig = grafico_service.gerar_grafico_dispersao(x, y, coluna_x, coluna_y)
            caminho = grafico_service.salvar_grafico(fig, PASTA_GRAFICOS_PADRAO, "gerado_bivariado")
            self.analises_realizadas.add("graficos")
            self.view.exibir_graficos_gerados({"Dados Gerados (Bivariado)": caminho})

        except ValueError as exc:
            self.view.exibir_resultado_gerador_bivariado(f"Erro: {exc}")
        except (TypeError, KeyError):
            self.view.exibir_resultado_gerador_bivariado("Erro: parâmetros inválidos para geração")


    def _mesclar_dados_univariado(self, coluna_origem: str, dados: list[float]):
        nova_lista = list(self.dados_numericos[coluna_origem])
        nova_lista.extend(dados)
        self.dados_numericos[coluna_origem] = nova_lista
        self.coluna_afetada_gerador_univariado = coluna_origem


    def _desfazer_merge_univariado(self):
        if self.coluna_afetada_gerador_univariado is None or self.dados_numericos_originais is None:
            return

        coluna = self.coluna_afetada_gerador_univariado
        self.dados_numericos[coluna] = list(self.dados_numericos_originais[coluna])
        self.coluna_afetada_gerador_univariado = None


    def _mesclar_dados_bivariado(self, coluna_x: str, coluna_y: str, x: list[float], y: list[float]):
        self.dados_numericos[coluna_x] = list(self.dados_numericos[coluna_x]) + list(x)
        self.dados_numericos[coluna_y] = list(self.dados_numericos[coluna_y]) + list(y)

        # O bivariado precisa afetar `data_frame` (além de `dados_numericos`) porque
        # consultar_correlacao/detectar_coluna usam data_frame[[x, y]].dropna() para
        # obter pares sincronizados — o univariado nunca lê data_frame, por isso não
        # precisa desse passo.
        linhas_novas = pd.DataFrame({coluna_x: x, coluna_y: y})
        self.data_frame = pd.concat([self.data_frame, linhas_novas], ignore_index=True)

        self.colunas_afetadas_gerador_bivariado = (coluna_x, coluna_y)


    def _desfazer_merge_bivariado(self):
        if self.colunas_afetadas_gerador_bivariado is None or self.dados_numericos_originais is None:
            return

        coluna_x, coluna_y = self.colunas_afetadas_gerador_bivariado
        self.dados_numericos[coluna_x] = list(self.dados_numericos_originais[coluna_x])
        self.dados_numericos[coluna_y] = list(self.dados_numericos_originais[coluna_y])
        self.data_frame = self.data_frame_original.copy(deep=True)

        self.colunas_afetadas_gerador_bivariado = None


    def _atualizar_combos_apos_merge(self):
        colunas = list(self.dados_numericos.keys())
        self.view.habilitar_consulta_regiao(colunas)
        self.view.habilitar_correlacao(colunas if len(colunas) >= 2 else [])
        self.view.habilitar_gerador_univariado(colunas)
        self.view.habilitar_gerador_bivariado(colunas if len(colunas) >= 2 else [])
        self.view.habilitar_detector(colunas)


    def remover_dados_gerados_univariado(self):
        self._desfazer_merge_univariado()
        self.dados_gerados_univariado = []
        self._atualizar_combos_apos_merge()
        self.view.exibir_resultado_gerador_univariado("Dados gerados removidos; dados originais restaurados.")


    def remover_dados_gerados_bivariado(self):
        self._desfazer_merge_bivariado()
        self.dados_gerados_bivariado = tuple()
        self._atualizar_combos_apos_merge()
        self.view.exibir_resultado_gerador_bivariado("Dados gerados removidos; dados originais restaurados.")


    def detectar_coluna(self, coluna: str, coluna_correlacao_opcional: str | None = None):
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
        tabela = "\n".join(f"{valor:.4f}" for valor in amostra)

        return (
            f'Valores sintéticos gerados para "{coluna}"{aviso} — o gerador univariado só '
            "estende essa coluna, sem criar linhas completas na base:\n"
            f"```tabela\n{tabela}\n```"
        )


    def montar_secao_bases(self) -> str:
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


    def montar_relatorio_completo(self, texto_resultado_atual: str, uso_de_ia_texto: str = "") -> str:
        cabecalho = self._montar_cabecalho_relatorio()
        secao_bases = self.montar_secao_bases()
        secao_metodologia = self.montar_secao_metodologia()
        uso_de_ia = uso_de_ia_texto.strip() or (
            "[Descreva aqui como a IA foi usada no DESENVOLVIMENTO desta calculadora — "
            "ex.: formulação dos cálculos em código, geração/ajuste dos relatórios e gráficos.]"
        )

        partes = [cabecalho, texto_resultado_atual]
        if secao_bases:
            partes.append(secao_bases)
        if secao_metodologia:
            partes.append(f"==== METODOLOGIA ====\n{secao_metodologia}")
        partes.append(f"==== USO DE IA NESTE TRABALHO ====\n{uso_de_ia}")

        return "\n\n".join(partes)


    def _montar_resultado(self, classificacao_colunas: dict) -> str:
        self._topicos_formula_atual = set()
        linhas_resultado = []

        for coluna, tipo in classificacao_colunas.items():
            bloco = self._montar_bloco_coluna(coluna, tipo)
            if bloco:
                linhas_resultado.append(bloco)

        if not linhas_resultado:
            return "Nenhuma coluna numérica encontrada no arquivo"

        linhas_resultado.append(self._montar_bloco_relatorio_limpeza())

        formulas = self._formatar_bloco_formulas_usadas()
        if formulas:
            linhas_resultado.append(formulas)

        return "\n\n".join(linhas_resultado)


    def _formatar_bloco_formulas_usadas(self) -> str:
        topicos = getattr(self, "_topicos_formula_atual", set())
        textos = [METODOLOGIA_TEXTOS[chave] for chave in METODOLOGIA_TEXTOS if chave in topicos]

        if not textos:
            return ""

        return "\n\n".join(["==== FÓRMULAS/LÓGICA UTILIZADAS ===="] + textos)


    def _montar_bloco_coluna(self, coluna: str, tipo: tipoVariavel) -> str | None:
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
        self.analises_realizadas.add("tendencias_centrais")
        self._topicos_formula_atual.add("tendencias_centrais")
        modas_str = ", ".join(str(m) for m in calcular_moda(valores))

        bloco = f"   • Moda: [{modas_str}]"
        if aviso:
            bloco += f"\n   ({aviso})"

        return bloco


    @staticmethod
    def _codificar_por_ordem(valores: list, ordem: list[str]) -> list[float] | None:
        posicao_por_categoria = {categoria: posicao for posicao, categoria in enumerate(ordem)}
        try:
            return [float(posicao_por_categoria[valor]) for valor in valores]
        except KeyError:
            return None


    @staticmethod
    def _formatar_bloco_separatrizes(valores: list[float]) -> str:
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
        relatorio = self.relatorio_limpeza or {}

        return (
            "\n==== RELATÓRIO DA LIMPEZA ====\n"
            f"* duplicados removidos: {relatorio.get('duplicados_removidos', 0)}\n"
            f"* nulos preenchidos: {relatorio.get('valores_faltantes_tratados', 0)}\n"
            f"* outliers arrumados: {relatorio.get('outliers_ajustados', 0)}"
        )
