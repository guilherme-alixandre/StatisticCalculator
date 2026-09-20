from dataclasses import dataclass

import pandas as pd

import statistic_service as service
from entradas.leitor_entrada import ler_arquivo
from views.main_view import MainView


@dataclass
class MainController:
    view: MainView

    def processar_entrada_manual(self, entrada_bruta: str):
        """Fluxo da aba 'Entrada Manual': recebe uma string de números separados por vírgula."""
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
            )

            self.view.exibir_resultado(saidaResultado)

        except (ValueError, ZeroDivisionError, AttributeError, TypeError):
            self.view.exibir_resultado("Erro: Digite numeros validos")


    def processar_entrada_arquivo(self, caminhoArquivo: str):
        """Fluxo da aba 'Entrada por Arquivo': recebe o caminho de um arquivo e lê como tabela."""
        try:
            if not caminhoArquivo or not isinstance(caminhoArquivo, str):
                raise ValueError("Caminho de arquivo inválido")

            data_frame = ler_arquivo(caminhoArquivo)

            resultado_texto = self._calcular_estatisticas_do_dataframe(data_frame)

            self.view.exibir_resultado(resultado_texto)

        except (ValueError, FileNotFoundError, AttributeError, TypeError):
            self.view.exibir_resultado("Erro: Não foi possível ler o arquivo")


    def _calcular_estatisticas_do_dataframe(self, data_frame: pd.DataFrame) -> str:
        colunas_numericas = data_frame.select_dtypes(include="number").columns

        if len(colunas_numericas) == 0:
            return "Nenhuma coluna numérica encontrada no arquivo"

        linhas_resultado = []

        for coluna in colunas_numericas:
            numeros = data_frame[coluna].dropna().tolist()

            if not numeros:
                continue

            resultado = service.calcular_estatisticas(numeros)

            linhas_resultado.append(
                f"{coluna} -> Média: {resultado.media:.2f} | "
                f"Desvio Padrão: {resultado.desvio_padrao:.2f}"
            )

        if not linhas_resultado:
            return "Nenhum dado numérico válido encontrado"

        return "\n".join(linhas_resultado)
