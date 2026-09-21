import os
import tkinter as tk
from tkinter import filedialog, messagebox, ttk, scrolledtext

from tkinterdnd2 import DND_FILES, TkinterDnD


class MainView(TkinterDnD.Tk):
    def __init__(self):
        super().__init__()
        self.title("Calculadora Estatistica")
        self.geometry("600x600")
        self.controller = None
        self.caminho_arquivo = None

        self.criar_interface()

    def set_controller(self, controller):
        self.controller = controller

    def criar_interface(self):
        main_frame = ttk.Frame(self, padding="20")
        main_frame.pack(fill=tk.BOTH, expand=True)

        notebook = ttk.Notebook(main_frame)
        notebook.pack(fill=tk.X, pady=(0, 20))

        self._criar_aba_manual(notebook)
        self._criar_aba_arquivo(notebook)
        self._criar_area_resultado(main_frame)

    def _criar_aba_manual(self, notebook: ttk.Notebook):
        aba_manual = ttk.Frame(notebook, padding="15")
        notebook.add(aba_manual, text="Entrada Manual")

        ttk.Label(
            aba_manual, text="Digite números separados por vírgula:"
        ).pack(anchor=tk.W, pady=(0, 5))

        self.entry_dados = ttk.Entry(aba_manual, width=50)
        self.entry_dados.pack(fill=tk.X, pady=(0, 15))

        ttk.Button(
            aba_manual,
            text="Calcular Entrada",
            command=self.processar_entrada_manual,
        ).pack(anchor=tk.W)

    def _criar_aba_arquivo(self, notebook: ttk.Notebook):
        aba_arquivo = ttk.Frame(notebook, padding="15")
        notebook.add(aba_arquivo, text="Entrada por Arquivo")

        ttk.Label(
            aba_arquivo,
            text="Selecione ou arraste um arquivo (.csv, .xlsx, .txt, .json, .tsv):",
        ).pack(anchor=tk.W, pady=(0, 10))

        self._criar_area_drag_and_drop(aba_arquivo)

        ttk.Button(
            aba_arquivo,
            text="Processar Arquivo",
            command=self.processar_entrada_arquivo,
        ).pack(anchor=tk.W)

    def _criar_area_drag_and_drop(self, aba_arquivo: ttk.Frame):
        self.frame_dnd = tk.LabelFrame(
            aba_arquivo,
            text=" Área de Arquivo ",
            padx=20,
            pady=20,
            relief="groove",
        )
        self.frame_dnd.pack(fill=tk.X, pady=(0, 15))

        self.lbl_arquivo = tk.Label(
            self.frame_dnd,
            text="Arraste o arquivo aqui\nou clique no botão abaixo",
            font=("Arial", 10, "italic"),
            justify=tk.CENTER,
        )
        self.lbl_arquivo.pack(pady=10)

        for widget in (self.frame_dnd, self.lbl_arquivo):
            widget.drop_target_register(DND_FILES)
            widget.dnd_bind("<<Drop>>", self.ao_soltar_arquivo)

        ttk.Button(
            self.frame_dnd,
            text="Buscar no Computador",
            command=self.buscar_arquivo,
        ).pack(pady=5)

    def _criar_area_resultado(self, main_frame: ttk.Frame):
        frame_resultado = ttk.Frame(main_frame)
        frame_resultado.pack(fill=tk.BOTH, expand=True)

        ttk.Separator(frame_resultado, orient="horizontal").pack(
            fill=tk.X, pady=(0, 10)
        )

        ttk.Label(
            frame_resultado, text="Resultado:", font=("Arial", 10, "bold")
        ).pack(anchor=tk.W, pady=(0, 5))

        # Substituído a Label por ScrolledText para permitir rolagem vertical
        self.txt_resultado = scrolledtext.ScrolledText(
            frame_resultado,
            font=("Arial", 10),
            wrap=tk.WORD,
            height=10,
            bd=1,
            relief="solid"
        )
        self.txt_resultado.pack(fill=tk.BOTH, expand=True)
        
        # Insere texto inicial e bloqueia edição do usuário
        self.txt_resultado.insert(tk.END, "Nenhum resultado processado ainda.")
        self.txt_resultado.config(state="disabled")

    # --- MÉTODOS DE AÇÃO ---

    def ao_soltar_arquivo(self, event):
        """Método disparado quando o usuário solta um arquivo na janela"""
        caminho = event.data.strip("{}")
        self.atualizar_arquivo_selecionado(caminho)

    def buscar_arquivo(self):
        tipos = [
            ("Arquivos Suportados", "*.csv *.tsv *.xlsx *.json *.txt"),
            ("Todos os arquivos", "*.*"),
        ]
        caminho = filedialog.askopenfilename(
            title="Selecione o arquivo",
            filetypes=tipos,
            initialdir=os.path.expanduser("~"),
        )

        if caminho:
            self.atualizar_arquivo_selecionado(caminho)

    def atualizar_arquivo_selecionado(self, caminho: str):
        """Centraliza a atualização visual do nome do arquivo"""
        self.caminho_arquivo = caminho
        nome_arquivo = os.path.basename(caminho)
        self.lbl_arquivo.config(
            text=f"Arquivo selecionado:\n{nome_arquivo}",
            font=("Arial", 10, "bold"),
        )

    def processar_entrada_manual(self):
        if not self.controller:
            return

        texto_digitado = self.entry_dados.get()
        if not texto_digitado.strip():
            messagebox.showwarning(
                "Aviso", "Por favor, digite os números antes de calcular."
            )
            return

        self.controller.processar_entrada_manual(texto_digitado)

    def processar_entrada_arquivo(self):
        if not self.controller:
            return

        if not self.caminho_arquivo:
            messagebox.showwarning(
                "Aviso", "Por favor, selecione ou arraste um arquivo primeiro."
            )
            return

        self.controller.processar_entrada_arquivo(self.caminho_arquivo)

    def exibir_resultado(self, texto: str):
        # Desbloqueia a caixa de texto, substitui o conteúdo e bloqueia novamente
        self.txt_resultado.config(state="normal")
        self.txt_resultado.delete("1.0", tk.END)
        self.txt_resultado.insert(tk.END, texto)
        self.txt_resultado.config(state="disabled")
