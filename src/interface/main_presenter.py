from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

from interface.modelo_protocol import CalculadoraProtocol
from interface.utils.funcoes_limpeza import limpar_dados
from interface.utils.leitor_entrada import ler_arquivo
from interface.variaveis.variable_type_service import variable_type
from interface.variaveis.variables_enum import tipoVariavel

if TYPE_CHECKING:
    from main_view import MainView


@dataclass
class MainPresenter:
    view: MainView
    service: CalculadoraProtocol
    relatorio_limpeza: dict | None = None


    def processar_entrada_manual(self, entrada_bruta: str):
        try:
            if not entrada_bruta or not isinstance(entrada_bruta, str):
                raise ValueError("Entrada inválida")

            numeros = [float(x.strip()) for x in entrada_bruta.split(",") if x.strip()]

            if not numeros:
                raise ValueError("Nenhum número fornecido")

            resultado = self.service.calcular_estatisticas(numeros)

            saida_resultado = (
                f"Média: {resultado.media:.2f}\n"
                f"Desvio Padrão: {resultado.desvio_padrao:.2f}\n"
            )

            self.view.exibir_resultado(saida_resultado)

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
            classificacao_colunas = variable_type(self.data_frame, colunas_ordinais)
            resultado_texto = self._montar_resultado(classificacao_colunas)
            self.view.exibir_resultado(resultado_texto)

        except (ValueError, AttributeError, TypeError, KeyError):
            self.view.exibir_resultado("Erro: Não foi possível classificar as colunas")


    def _montar_resultado(self, classificacao_colunas: dict) -> str:
        linhas_resultado = []

        for coluna, tipo in classificacao_colunas.items():
            bloco = self._montar_bloco_coluna(coluna, tipo)
            if bloco:
                linhas_resultado.append(bloco)

        if not linhas_resultado:
            return "Nenhuma coluna numérica encontrada no arquivo"

        linhas_resultado.append(self._montar_bloco_relatorio_limpeza())

        return "\n\n".join(linhas_resultado)


    def _montar_bloco_coluna(self, coluna: str, tipo: tipoVariavel) -> str | None:
        if tipo not in (tipoVariavel.DISCRETA, tipoVariavel.CONTINUA):
            return f" Coluna: {coluna}\n   • Classificação: {tipo.value}"

        numeros = self.data_frame[coluna].dropna().tolist()
        if not numeros:
            return None

        resultado = self.service.calcular_estatisticas(numeros)
        modas_str = ", ".join(f"{m:.2f}" for m in resultado.moda)

        return (
            f" Coluna: {coluna} ({tipo.value})\n"
            f"   • Média: {resultado.media:.2f}\n"
            f"   • Mediana: {resultado.mediana:.2f}\n"
            f"   • Moda: [{modas_str}]\n"
            f"   • Variância: {resultado.variancia:.2f}\n"
            f"   • Desvio Padrão: {resultado.desvio_padrao:.2f}\n"
            f"   • Amplitude: {resultado.amplitude:.2f}\n"
            f"   • IQR: {resultado.iqr:.2f}\n"
            f"   • Coef. Variação: {resultado.coeficiente_variacao:.2f}%"
        )


    def _montar_bloco_relatorio_limpeza(self) -> str:
        relatorio = self.relatorio_limpeza or {}

        return (
            "\n==== RELATÓRIO DA LIMPEZA ====\n"
            f"* duplicados removidos: {relatorio.get('duplicados_removidos', 0)}\n"
            f"* nulos preenchidos: {relatorio.get('valores_faltantes_tratados', 0)}\n"
            f"* outliers arrumados: {relatorio.get('outliers_ajustados', 0)}"
        )
