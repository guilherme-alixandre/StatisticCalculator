from Controllers.main_controller import MainController
from Entradas.leitor_entrada import ler_arquivo
from Views.main_view import MainView


def main():
    view = MainView()
    controller = MainController(view)

    view.set_controller(controller)
    view.mainloop()


if __name__ == "__main__":
    # o que eu pensei, apagar depois
    arquivo = "Entradas/arquivos_teste/arquivo.csv"
    
    resultado = ler_arquivo(arquivo)
    print(resultado['titulos'])
    print(resultado['valores'])

    


    # não apagar daqui pra baixo
    main()
