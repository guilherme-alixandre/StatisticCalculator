from __future__ import annotations

from dataclasses import dataclass, field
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
from interface.relatorio_metodologia import METODOLOGIA_TEXTOS
from services.correlacao_model import RegressaoLinearModel
from services.distribuicao_model import AjusteDistribuicaoModel
from services.statistic_service import interpretar_assimetria, interpretar_curtose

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


    def processar_entrada_manual(self, entrada_bruta: str):
        try:
            if not entrada_bruta or not isinstance(entrada_bruta, str):
                raise ValueError("Entrada inválida")

            numeros = [float(x.strip()) for x in entrada_bruta.split(",") if x.strip()]

            if not numeros:
                raise ValueError("Nenhum número fornecido")

            resultado = self.service.calcular_estatisticas(numeros)
            tipo = tipoVariavel.DISCRETA if all(n.is_integer() for n in numeros) else tipoVariavel.CONTINUA

            self._topicos_formula_atual = {"estatisticas_descritivas", "frequencias"}
            self.analises_realizadas.update(self._topicos_formula_atual)

            bloco_separatrizes = self._formatar_bloco_separatrizes(numeros)
            if bloco_separatrizes:
                self._topicos_formula_atual.add("separatrizes")
                self.analises_realizadas.add("separatrizes")

            saida_resultado = (
                f"Média: {resultado.media:.2f}\n"
                f"Desvio Padrão: {resultado.desvio_padrao:.2f}\n"
                f"\n{bloco_separatrizes}"
                f"\n{self._formatar_bloco_frequencia(numeros, tipo)}"
                f"\n\n{self._formatar_bloco_formulas_usadas()}"
            )

            self.view.exibir_resultado(saida_resultado)

            self.dados_numericos = {"Entrada Manual": numeros}
            self.view.habilitar_consulta_regiao(list(self.dados_numericos.keys()))
            self.view.habilitar_gerador_univariado(list(self.dados_numericos.keys()))
            self.view.habilitar_detector(list(self.dados_numericos.keys()))

            fig = grafico_service.gerar_grafico_coluna(pd.Series(numeros), tipo, "Entrada Manual")
            caminho = grafico_service.salvar_grafico(fig, PASTA_GRAFICOS_PADRAO, "entrada_manual")
            self.view.exibir_graficos_gerados({"Entrada Manual": caminho})

        except (ValueError, ZeroDivisionError, AttributeError, TypeError):
            self.view.exibir_resultado("Erro: Digite numeros validos")


    def processar_entrada_arquivo(self, caminho_arquivo: str):
        try:
            if not caminho_arquivo or not isinstance(caminho_arquivo, str):
                raise ValueError("Caminho de arquivo inválido")

            data_frame = ler_arquivo(caminho_arquivo)
            self.data_frame, self.relatorio_limpeza = limpar_dados(data_frame)

            self.view.iniciar_perguntas()

        except (ValueError, FileNotFoundError, AttributeError, TypeError):
            self.view.exibir_resultado("Erro: Não foi possível ler o arquivo")


    def processar_dados_ordinais(self, colunas_ordinais: list[str]):
        if self.data_frame is None:
            self.view.exibir_resultado(
                "Erro: processe um arquivo antes de responder as perguntas"
            )
            return

        try:
            self.classificacao_colunas = variable_type(self.data_frame, colunas_ordinais)
            resultado_texto = self._montar_resultado(self.classificacao_colunas)
            self.view.exibir_resultado(resultado_texto)

            self.dados_numericos = {
                coluna: self.data_frame[coluna].dropna().tolist()
                for coluna in self.classificacao_colunas
                if pd.api.types.is_numeric_dtype(self.data_frame[coluna])
            }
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
                self.data_frame, self.classificacao_colunas, PASTA_GRAFICOS_PADRAO
            )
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

            if modo_texto == MODO_UNIVARIADO_NOVOS_PARAMETROS:
                media = float(media_texto)
                desvio = float(desvio_texto)
                dados = gerador_service.gerar_dados_parametros_informados(n, media, desvio)
            else:
                if coluna_origem not in self.dados_numericos:
                    raise ValueError("Selecione uma coluna de origem válida")

                originais = self.dados_numericos[coluna_origem]
                if modo_texto == MODO_UNIVARIADO_PARAMETRICO:
                    dados = gerador_service.gerar_dados_preservando_estatisticas(originais, n)
                elif modo_texto == MODO_UNIVARIADO_BOOTSTRAP:
                    dados = gerador_service.gerar_dados_bootstrap_jitter(originais, n)
                else:
                    raise ValueError("Modo inválido")

            self.dados_gerados_univariado = dados
            self.analises_realizadas.add("gerador")
            resultado = self.service.calcular_estatisticas(dados)

            texto = (
                f"Dados gerados: n={n}\n"
                f"Média: {resultado.media:.4f} | Desvio Padrão: {resultado.desvio_padrao:.4f}\n"
                f"Assimetria: {resultado.assimetria:.4f} | Curtose: {resultado.curtose:.4f}"
            )
            self.view.exibir_resultado_gerador_univariado(texto, METODOLOGIA_TEXTOS["gerador"])

            fig = grafico_service.gerar_grafico_coluna(
                pd.Series(dados), tipoVariavel.CONTINUA, "Dados Gerados (Univariado)"
            )
            caminho = grafico_service.salvar_grafico(fig, PASTA_GRAFICOS_PADRAO, "gerado_univariado")
            self.view.exibir_graficos_gerados({"Dados Gerados (Univariado)": caminho})

        except (ValueError, TypeError, KeyError):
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

            if modo_texto == MODO_BIVARIADO_PRESERVAR:
                if coluna_x not in self.dados_numericos or coluna_y not in self.dados_numericos:
                    raise ValueError("Selecione colunas válidas")

                subconjunto = self.data_frame[[coluna_x, coluna_y]].dropna()
                x, y = gerador_service.gerar_dados_bivariados_preservando_correlacao(
                    subconjunto[coluna_x].tolist(), subconjunto[coluna_y].tolist(), n
                )
            elif modo_texto == MODO_BIVARIADO_NOVOS_PARAMETROS:
                x, y = gerador_service.gerar_dados_bivariados_correlacionados(
                    n,
                    float(parametros["media_x"]),
                    float(parametros["desvio_x"]),
                    float(parametros["media_y"]),
                    float(parametros["desvio_y"]),
                    float(parametros["correlacao"]),
                )
            else:
                raise ValueError("Modo inválido")

            self.dados_gerados_bivariado = (x, y)
            self.analises_realizadas.add("gerador")
            r_obtido = correlacao_service.calcular_correlacao_pearson(x, y)

            texto = f"n={n}\nCorrelação obtida: {r_obtido:.4f}"
            self.view.exibir_resultado_gerador_bivariado(texto, METODOLOGIA_TEXTOS["gerador"])

            fig = grafico_service.gerar_grafico_dispersao(x, y, "X gerado", "Y gerado")
            caminho = grafico_service.salvar_grafico(fig, PASTA_GRAFICOS_PADRAO, "gerado_bivariado")
            self.view.exibir_graficos_gerados({"Dados Gerados (Bivariado)": caminho})

        except (ValueError, TypeError, KeyError):
            self.view.exibir_resultado_gerador_bivariado("Erro: parâmetros inválidos para geração")


    def detectar_coluna(self, coluna: str, coluna_correlacao_opcional: str | None = None):
        try:
            if coluna not in self.dados_numericos:
                raise ValueError("Coluna inválida")

            valores = self.dados_numericos[coluna]

            if coluna == "Entrada Manual":
                tipo = tipoVariavel.DISCRETA if all(float(v).is_integer() for v in valores) else tipoVariavel.CONTINUA
            else:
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
        return "\n\n".join(
            METODOLOGIA_TEXTOS[chave] for chave in METODOLOGIA_TEXTOS if chave in self.analises_realizadas
        )


    def montar_relatorio_completo(self, texto_resultado_atual: str, uso_de_ia_texto: str = "") -> str:
        secao_metodologia = self.montar_secao_metodologia()
        uso_de_ia = uso_de_ia_texto.strip() or (
            "[Descreva aqui onde/como ferramentas de IA foram usadas: geração de código, "
            "revisão, dúvidas conceituais, etc.]"
        )

        partes = [texto_resultado_atual]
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

        if pd.api.types.is_numeric_dtype(self.data_frame[coluna]):
            resultado = self.service.calcular_estatisticas(valores)
            self.analises_realizadas.add("estatisticas_descritivas")
            self._topicos_formula_atual.add("estatisticas_descritivas")
            modas_str = ", ".join(f"{m:.2f}" for m in resultado.moda)

            partes.append(
                f"   • Média: {resultado.media:.2f}\n"
                f"   • Mediana: {resultado.mediana:.2f}\n"
                f"   • Moda: [{modas_str}]\n"
                f"   • Variância: {resultado.variancia:.2f}\n"
                f"   • Desvio Padrão: {resultado.desvio_padrao:.2f}\n"
                f"   • Amplitude: {resultado.amplitude:.2f}\n"
                f"   • IQR: {resultado.iqr:.2f}\n"
                f"   • Coef. Variação: {resultado.coeficiente_variacao:.2f}%\n"
                f"   • Assimetria: {resultado.assimetria:.2f} "
                f"({interpretar_assimetria(resultado.assimetria)})\n"
                f"   • Curtose: {resultado.curtose:.2f} "
                f"({interpretar_curtose(resultado.curtose)})"
            )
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

        partes.append(self._formatar_bloco_frequencia(valores, tipo))
        self.analises_realizadas.add("frequencias")
        self._topicos_formula_atual.add("frequencias")

        return "\n".join(parte for parte in partes if parte)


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
