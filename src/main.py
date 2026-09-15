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
    csv  = "Entradas/arquivos_teste/arquivo.csv"  # v
    tsv  = "Entradas/arquivos_teste/arquivo.tsv"  # v
    json = "Entradas/arquivos_teste/arquivo.json" # v
    txt  = "Entradas/arquivos_teste/arquivo.txt"  # v
    xlsx = "Entradas/arquivos_teste/arquivo.xlsx" # 

    resultado = ler_arquivo(xlsx)
    print(resultado['titulos'])
    print(resultado['valores'])

    


    # não apagar daqui pra baixo
    main()
