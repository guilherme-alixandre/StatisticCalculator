import tkinter as tk
from tkinter import ttk

class MainView(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Calculadora Estatistica")
        self.geometry("600x450")

        self.controller = None
        self.criarInterface()

    def setController(self,controller):
        self.controller = controller

    def criarInterface(self):
        # Container centralizado
        frame = ttk.Frame(self, padding="20")
        frame.pack(fill=tk.BOTH, expand=True)

        # Rótulo e campo de entrada
        ttk.Label(frame, text="Digite números separados por vírgula:").pack(anchor=tk.W, pady=(0, 5))
        self.entry_dados = ttk.Entry(frame, width=40)
        self.entry_dados.pack(fill=tk.X, pady=(0, 15))

        # Botão Ação
        btn_calcular = ttk.Button(frame, text="Calcular", command=self.on_btn_calcular_click)
        btn_calcular.pack(pady=(0, 15))

        # Rótulo do Resultado
        self.lbl_resultado = ttk.Label(frame, text="Resultado: -", font=("Arial", 10, "bold"))
        self.lbl_resultado.pack(anchor=tk.W)

    def on_btn_calcular_click(self):
        if self.controller:
            self.controller.ProcessarCalculos(self.entry_dados.get())

    def exibirResultado(self, texto: str):
        self.lbl_resultado.config(text=f"Resultado:\n{texto}")
