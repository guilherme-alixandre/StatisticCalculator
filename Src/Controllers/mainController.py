class MainController:
    def __init__(self, service, view):
        self.service = service
        self.view = view
        self.view.setController(self)

    def ProcessarCalculos(self, entradaBruta: str):
        try:
            numeros = [float(x.strip()) for x in entradaBruta.split(",") if x.strip()]

            resultado = self.service.CalcularEstatisticas(numeros)

            saidaResultado = (
                f"Média: {resultado.Media: .2f}\n"
                f"Desvio Padrão: {resultado.DesvioPadrao: .2f}\n"
            )
            self.view.exibirResultado(saidaResultado)

        except Exception as e:
            self.view.exibirResultado("Erro: Digite numeros validos")