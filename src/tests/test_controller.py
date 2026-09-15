import unittest
from unittest.mock import Mock, patch

from Controllers.main_controller import MainController


class TestMainController(unittest.TestCase):

    def setUp(self):
        self.mock_view = Mock()
        self.controller = MainController(view=self.mock_view)


    @patch('Controllers.main_controller.service')
    def test_processar_calculos_sucesso_padrao(self, mock_service):
        """Testa entrada padrão com inteiros, floats e espaços sobressalentes."""
        mock_resultado = Mock(media=10.5, desvio_padrao=2.0)
        mock_service.calcular_estatisticas.return_value = mock_resultado

        self.controller.processar_calculos(" 10.5 , 20.0, ")

        mock_service.calcular_estatisticas.assert_called_once_with([10.5, 20.0])
        esperado = "Média: 10.50\nDesvio Padrão: 2.00\n"
        self.mock_view.exibir_resultado.assert_called_once_with(esperado)


    @patch('Controllers.main_controller.service')
    def test_processar_calculos_sucesso_negativos_e_notacao_cientifica(self, mock_service):
        """Testa suporte a números negativos e notação científica (ex: 1e2 = 100.0)."""
        mock_resultado = Mock(media=-50.0, desvio_padrao=0.0)
        mock_service.calcular_estatisticas.return_value = mock_resultado

        self.controller.processar_calculos("-200, 1e2")

        mock_service.calcular_estatisticas.assert_called_once_with([-200.0, 100.0])

    def test_processar_calculos_erro_caracteres_invalidos(self):
        """Testa entrada com texto contendo letras."""
        self.controller.processar_calculos("10, abc, 30")
        self.mock_view.exibir_resultado.assert_called_once_with("Erro: Digite numeros validos")

    def test_processar_calculos_erro_string_vazia_ou_apenas_virgulas(self):
        """Testa entradas sem números válidos ("" ou ", , ")."""
        self.controller.processar_calculos("  , ,  ")
        self.mock_view.exibir_resultado.assert_called_once_with("Erro: Digite numeros validos")

    def test_processar_calculos_erro_entrada_nula(self):
        """Testa se o sistema lida com None sem quebrar o código."""
        self.controller.processar_calculos(None)
        self.mock_view.exibir_resultado.assert_called_once_with("Erro: Digite numeros validos")


    @patch('Controllers.main_controller.service')
    def test_processar_calculos_erro_value_error_no_servico(self, mock_service):
        """Testa quando o serviço estatístico falha por regra de negócio (ValueError)."""
        mock_service.calcular_estatisticas.side_effect = ValueError("Dados insuficientes")
        
        self.controller.processar_calculos("10")
        
        self.mock_view.exibir_resultado.assert_called_once_with("Erro: Digite numeros validos")


    @patch('Controllers.main_controller.service')
    def test_processar_calculos_erro_divisao_por_zero_no_servico(self, mock_service):
        """Testa se captura ZeroDivisionError vindo do cálculo de desvio padrão."""
        mock_service.calcular_estatisticas.side_effect = ZeroDivisionError("Divisão por zero")
        
        self.controller.processar_calculos("10")
        
        self.mock_view.exibir_resultado.assert_called_once_with("Erro: Digite numeros validos")


if __name__ == '__main__':
    unittest.main()
