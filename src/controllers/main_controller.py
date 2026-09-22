from dataclasses import dataclass

import pandas as pd

import services.statistic_service as service
from entradas.leitor_entrada import ler_arquivo
from limpeza.funcoes_limpeza import limpar_dados
from views.main_view import MainView


@dataclass
class MainController:
    view: MainView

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
            )

            self.view.exibir_resultado(saidaResultado)

        except (ValueError, ZeroDivisionError, AttributeError, TypeError):
            self.view.exibir_resultado("Erro: Digite numeros validos")


    def processar_entrada_arquivo(self, caminhoArquivo: str):
        try:
            if not caminhoArquivo or not isinstance(caminhoArquivo, str):
                raise ValueError("Caminho de arquivo inválido")

            data_frame = ler_arquivo(caminhoArquivo)
            data_frame, relatorio = limpar_dados(data_frame)

            resultado_texto = self._calcular_estatisticas_do_dataframe(data_frame, relatorio)

            self.view.exibir_resultado(resultado_texto)

        except (ValueError, FileNotFoundError, AttributeError, TypeError):
            self.view.exibir_resultado("Erro: Não foi possível ler o arquivo")


    def _calcular_estatisticas_do_dataframe(self, data_frame: pd.DataFrame, relatorio: dict) -> str:
        colunas_numericas = data_frame.select_dtypes(include="number").columns

        if len(colunas_numericas) == 0:
            return "Nenhuma coluna numérica encontrada no arquivo"

        linhas_resultado = []

        for coluna in colunas_numericas:
            numeros = data_frame[coluna].dropna().tolist()

            if not numeros:
                continue

            resultado = service.calcular_estatisticas(numeros)

            modas_str = ", ".join(f"{m:.2f}" for m in resultado.moda)

            # Adicionadas as novas métricas do Ponto 7 aqui:
            bloco_colunas = (
                f" Coluna: {coluna}\n"
                f"   • Média: {resultado.media:.2f}\n"
                f"   • Mediana: {resultado.mediana:.2f}\n"
                f"   • Moda: [{modas_str}]\n"
                f"   • Variância: {resultado.variancia:.2f}\n"
                f"   • Desvio Padrão: {resultado.desvio_padrao:.2f}\n"
                f"   • Amplitude: {resultado.amplitude:.2f}\n"
                f"   • IQR: {resultado.iqr:.2f}\n"
                f"   • Coef. Variação: {resultado.coeficiente_variacao:.2f}%"
            )

            linhas_resultado.append(bloco_colunas)

        # Corrigido para 0: Se a lista estiver vazia, não achou dados numéricos válidos
        if len(linhas_resultado) == 0:
            return "Nenhum dado numérico válido encontrado"

        linhas_resultado.append("\n==== RELATÓRIO DA LIMPEZA ====")
        linhas_resultado.append(f"* duplicados removidos: {relatorio.get('duplicados_removidos', 0)}")
        linhas_resultado.append(f"* nulos preenchidos: {relatorio.get('valores_faltantes_tratados', 0)}")
        linhas_resultado.append(f"* outliers arrumados: {relatorio.get('outliers_ajustados', 0)}")

        # Mudei para "\n\n".join para dar um espaço (linha em branco) entre uma coluna e outra na tela
        return "\n\n".join(linhas_resultado)

