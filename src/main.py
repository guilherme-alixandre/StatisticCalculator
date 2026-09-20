from controllers.main_controller import MainController
from views.main_view import MainView


def main():
    view = MainView()
    controller = MainController(view)

    view.set_controller(controller)
    view.mainloop()


if __name__ == "__main__":
    main()
