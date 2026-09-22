from dataclasses import dataclass

import pandas as pd

from enums.variables_enum import tipoVariavel
from services import statistic_service as service
from services.variable_type_service import variable_type
from entradas.leitor_entrada import ler_arquivo
from views.main_view import MainView


@dataclass
class MainController:
    view: MainView
    data_frame: pd.DataFrame | None = None

    def processar_entrada_arquivo(self, caminhoArquivo: str):
        """Fluxo da aba 'Entrada por Arquivo': lê o arquivo e inicia as perguntas sobre as colunas."""
        try:
            if not caminhoArquivo or not isinstance(caminhoArquivo, str):
                raise ValueError("Caminho de arquivo inválido")

            self.data_frame = ler_arquivo(caminhoArquivo)

            self.view.iniciar_perguntas()

        except (ValueError, FileNotFoundError, AttributeError, TypeError):
            self.view.exibir_resultado("Erro: Não foi possível ler o arquivo")


    def processar_dados_ordinais(self, colunas_ordinais: list[str]):
        """Fluxo da aba 'Perguntas': recebe as colunas ordinais e processa o arquivo já carregado."""
        if self.data_frame is None:
            self.view.exibir_resultado(
                "Erro: processe um arquivo antes de responder as perguntas"
            )
            return

        classificacao_colunas = variable_type(self.data_frame, colunas_ordinais)

        self.view.exibir_resultado(self._montar_resultado(classificacao_colunas))


    def _montar_resultado(self, classificacao_colunas: dict) -> str:
        linhas_resultado = []

        for coluna, tipo in classificacao_colunas.items():
            linha = f"{coluna} -> {tipo.value}"

            if tipo in (tipoVariavel.DISCRETA, tipoVariavel.CONTINUA):
                numeros = self.data_frame[coluna].dropna().tolist()
                if numeros:
                    resultado = service.calcular_estatisticas(numeros)
                    linha += (
                        f" | Média: {resultado.media:.2f} | "
                        f"Desvio Padrão: {resultado.desvio_padrao:.2f}"
                    )

            linhas_resultado.append(linha)

        if not linhas_resultado:
            return "Nenhuma coluna encontrada no arquivo"

        return "\n".join(linhas_resultado)
