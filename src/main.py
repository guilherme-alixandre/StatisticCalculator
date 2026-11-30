# Ponto de entrada da aplicação: monta a View (Tkinter) e o Presenter (padrão MVP),
# conecta os dois e inicia o loop de eventos da interface.
import services.statistic_service as service
from interface.main_presenter import MainPresenter
from interface.main_view import MainView


def main():
    """Cria a View e o Presenter (injetando o serviço de estatística como Model),
    conecta os dois e inicia o loop principal da interface Tkinter."""
    view = MainView()
    controller = MainPresenter(view, service)

    view.set_controller(controller)
    view.mainloop()


if __name__ == "__main__":
    main()
