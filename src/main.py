from Controllers.main_controller import MainController
from Entradas.entrada_csv import DadosArquivo
from Views.main_view import MainView


def main():
    view = MainView()
    controller = MainController(view)

    view.set_controller(controller)
    view.mainloop()


if __name__ == "__main__":
    # isso só mostra no terminal, apagar depois
    # agora estamos chegando em algum lugar
    arquivo = "Entradas/arquivo.csv"
    resultado = Leitor(arquivo)
    

    


    # não apagar daqui pra baixo
    main()
