from dataclasses import dataclass, field

import pandas as pd

import services.statistic_service as service
import services.frequency_service as frequency_service
import services.grafico_service as grafico_service
import services.separatriz_service as separatriz_service
import services.variable_type_service as variable_type_service
from entradas.leitor_entrada import ler_arquivo
from enums.separatriz_enum import TipoSeparatriz
from enums.variables_enum import tipoVariavel
from limpeza.funcoes_limpeza import limpar_dados
from views.main_view import MainView

# Colunas com poucos valores distintos: uma tabela de frequência faz sentido.
LIMITE_VALORES_DISTINTOS_PARA_FREQUENCIA = 20

PASTA_GRAFICOS_PADRAO = "graficos_gerados"

NOMES_PLURAL_SEPARATRIZ = {
    TipoSeparatriz.QUARTIL: "Quartis",
    TipoSeparatriz.DECIL: "Decis",
    TipoSeparatriz.PERCENTIL: "Percentis",
}


@dataclass
class MainController:
    view: MainView
    data_frame: pd.DataFrame | None = field(default=None, init=False)
    relatorio_limpeza: dict = field(default_factory=dict, init=False)
    classificacao_colunas: dict = field(default_factory=dict, init=False)
    dados_numericos: dict = field(default_factory=dict, init=False)

    def processar_entrada_manual(self, entrada_bruta: str):
        try:
            if not entrada_bruta or not isinstance(entrada_bruta, str):
                raise ValueError("Entrada inválida")

            numeros = [float(x.strip()) for x in entrada_bruta.split(",") if x.strip()]

            if not numeros:
                raise ValueError("Nenhum número fornecido")

            resultado = service.calcular_estatisticas(numeros)

            saidaResultado = (
                f"Média: {resultado.media:.2f}\n"
                f"Desvio Padrão: {resultado.desvio_padrao:.2f}\n"
                f"\n{self._formatar_bloco_separatrizes(numeros)}"
                f"\n{self._formatar_bloco_frequencia(numeros)}"
            )

            self.view.exibir_resultado(saidaResultado)

            self.dados_numericos = {"Entrada Manual": numeros}
            self.view.habilitar_consulta_regiao(list(self.dados_numericos.keys()))

            tipo = tipoVariavel.DISCRETA if all(n.is_integer() for n in numeros) else tipoVariavel.CONTINUA
            fig = grafico_service.gerar_grafico_coluna(pd.Series(numeros), tipo, "Entrada Manual")
            caminho = grafico_service.salvar_grafico(fig, PASTA_GRAFICOS_PADRAO, "entrada_manual")
            self.view.exibir_graficos_gerados({"Entrada Manual": caminho})

        except (ValueError, ZeroDivisionError, AttributeError, TypeError):
            self.view.exibir_resultado("Erro: Digite numeros validos")


    def processar_entrada_arquivo(self, caminhoArquivo: str):
        try:
            if not caminhoArquivo or not isinstance(caminhoArquivo, str):
                raise ValueError("Caminho de arquivo inválido")

            data_frame = ler_arquivo(caminhoArquivo)
            data_frame, relatorio = limpar_dados(data_frame)

            self.data_frame = data_frame
            self.relatorio_limpeza = relatorio

            self.view.iniciar_perguntas()

        except (ValueError, FileNotFoundError, AttributeError, TypeError):
            self.view.exibir_resultado("Erro: Não foi possível ler o arquivo")


    def processar_dados_ordinais(self, colunas_ordinais: list[str]):
        if self.data_frame is None:
            self.view.exibir_resultado("Erro: Não foi possível ler o arquivo")
            return

        try:
            self.classificacao_colunas = variable_type_service.variable_type(self.data_frame, colunas_ordinais)

            resultado_texto = self._calcular_estatisticas_do_dataframe(self.data_frame, self.relatorio_limpeza)
            self.view.exibir_resultado(resultado_texto)

            self.dados_numericos = {
                coluna: self.data_frame[coluna].dropna().tolist()
                for coluna in self.classificacao_colunas
                if pd.api.types.is_numeric_dtype(self.data_frame[coluna])
            }
            self.view.habilitar_consulta_regiao(list(self.dados_numericos.keys()))

            caminhos_graficos = grafico_service.gerar_graficos_dataframe(
                self.data_frame, self.classificacao_colunas, PASTA_GRAFICOS_PADRAO
            )
            self.view.exibir_graficos_gerados(caminhos_graficos)

        except (ValueError, AttributeError, TypeError):
            self.view.exibir_resultado("Erro: Não foi possível processar as colunas informadas")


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
            self.view.exibir_resultado_regiao(f"O valor {valor:g} está: {regiao.descricao}")

        except (ValueError, KeyError, TypeError):
            self.view.exibir_resultado_regiao("Erro: dados inválidos para consulta de região")


    def _calcular_estatisticas_do_dataframe(self, data_frame: pd.DataFrame, relatorio: dict) -> str:
        if not self.classificacao_colunas:
            return "Nenhuma coluna classificada"

        linhas_resultado = []

        for coluna, tipo in self.classificacao_colunas.items():
            valores = data_frame[coluna].dropna().tolist()

            if not valores:
                continue

            linhas_resultado.append(self._formatar_bloco_coluna(data_frame, coluna, tipo, valores))

        if len(linhas_resultado) == 0:
            return "Nenhum dado válido encontrado"

        linhas_resultado.append("\n==== RELATÓRIO DA LIMPEZA ====")
        linhas_resultado.append(f"* duplicados removidos: {relatorio.get('duplicados_removidos', 0)}")
        linhas_resultado.append(f"* nulos preenchidos: {relatorio.get('valores_faltantes_tratados', 0)}")
        linhas_resultado.append(f"* outliers arrumados: {relatorio.get('outliers_ajustados', 0)}")

        return "\n\n".join(linhas_resultado)


    def _formatar_bloco_coluna(self, data_frame: pd.DataFrame, coluna: str, tipo: tipoVariavel, valores: list) -> str:
        partes = [f" Coluna: {coluna} ({tipo.value})"]

        if pd.api.types.is_numeric_dtype(data_frame[coluna]):
            resultado = service.calcular_estatisticas(valores)
            modas_str = ", ".join(f"{m:.2f}" for m in resultado.moda)

            partes.append(
                f"   • Média: {resultado.media:.2f}\n"
                f"   • Mediana: {resultado.mediana:.2f}\n"
                f"   • Moda: [{modas_str}]\n"
                f"   • Variância: {resultado.variancia:.2f}\n"
                f"   • Desvio Padrão: {resultado.desvio_padrao:.2f}\n"
                f"   • Amplitude: {resultado.amplitude:.2f}\n"
                f"   • IQR: {resultado.iqr:.2f}\n"
                f"   • Coef. Variação: {resultado.coeficiente_variacao:.2f}%"
            )

            partes.append(self._formatar_bloco_separatrizes(valores))

        if tipo != tipoVariavel.CONTINUA:
            partes.append(self._formatar_bloco_frequencia(valores))

        return "\n".join(partes)


    @staticmethod
    def _formatar_bloco_separatrizes(valores: list[float]) -> str:
        linhas = ["   Separatrizes:"]
        prefixos = {TipoSeparatriz.QUARTIL: "Q", TipoSeparatriz.DECIL: "D"}

        for tipo in (TipoSeparatriz.QUARTIL, TipoSeparatriz.DECIL):
            if not separatriz_service.separatriz_aplicavel(valores, tipo):
                continue

            separatrizes = separatriz_service.calcular_separatrizes(valores, tipo)
            valores_fmt = ", ".join(f"{prefixos[tipo]}{k}={v:.2f}" for k, v in separatrizes.items())
            linhas.append(f"     • {NOMES_PLURAL_SEPARATRIZ[tipo]}: {valores_fmt}")

        if separatriz_service.separatriz_aplicavel(valores, TipoSeparatriz.PERCENTIL):
            linhas.append('     • Percentis: disponíveis na aba "Separatrizes" (consulta por valor)')

        return "\n".join(linhas) if len(linhas) > 1 else ""


    @staticmethod
    def _formatar_bloco_frequencia(valores: list) -> str:
        if len(set(valores)) > LIMITE_VALORES_DISTINTOS_PARA_FREQUENCIA:
            return "   Distribuição de frequência: muitos valores distintos, tabela omitida"

        distribuicao = frequency_service.calcular_distribuicao_frequencia(valores)
        linhas = ["   Distribuição de frequência:"]

        for item in distribuicao:
            linhas.append(
                f"     • {item.valor}: absoluta={item.absoluta}, "
                f"relativa={item.relativa:.1f}%, acumulada={item.acumulada}, "
                f"acumulada%={item.acumulada_relativa:.1f}%"
            )

        return "\n".join(linhas)

