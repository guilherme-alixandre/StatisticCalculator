from interface.main_presenter import MainPresenter
from interface.main_view import MainView


def main():
    view = MainView()
    controller = MainPresenter(view)

    view.set_controller(controller)
    view.mainloop()


if __name__ == "__main__":
    main()
