import tkinter as tk
from tkinter import ttk


class MainView(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Calculadora Estatistica")
        self.geometry("600x600")
        self.controller = None
        self.criar_interface()

    def set_controller(self, controller):
        self.controller = controller


    def criar_interface(self):
        frame = ttk.Frame(self, padding="20")
        frame.pack(fill=tk.BOTH, expand=True)

        ttk.Label(frame, text="Digite números separados por vírgula:").pack(anchor=tk.W, pady=(0, 5))
        self.entry_dados = ttk.Entry(frame, width=40)
        self.entry_dados.pack(fill=tk.X, pady=(0, 15))

        btn_calcular = ttk.Button(frame, text="Calcular", command=self.on_btn_calcular_click)
        btn_calcular.pack(pady=(0, 15))

        self.resultado_label = ttk.Label(frame, text="Resultado: -", font=("Arial", 10, "bold"))
        self.resultado_label.pack(anchor=tk.W)


    def on_btn_calcular_click(self):
        if self.controller:
            self.controller.processar_calculos(self.entry_dados.get())


    def exibir_resultado(self, texto: str):
        self.resultado_label.config(text=f"Resultado:\n{texto}")

