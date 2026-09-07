from Services.StatisticService import StatisticService
from Views.MainView import MainView
from Controllers.mainController import MainController

def main():
    service = StatisticService()
    view = MainView()
    controller = MainController(service, view)

    view.mainloop()

if __name__ == "__main__":
    main()