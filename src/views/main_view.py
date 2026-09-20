import os
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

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
        # Container principal
        main_frame = ttk.Frame(self, padding="20")
        main_frame.pack(fill=tk.BOTH, expand=True)

        # Sistema de Abas (Notebook)
        notebook = ttk.Notebook(main_frame)
        notebook.pack(fill=tk.X, pady=(0, 20))

        # --- ABA 1: Entrada Manual ---
        aba_manual = ttk.Frame(notebook, padding="15")
        notebook.add(aba_manual, text="Entrada Manual")

        ttk.Label(
            aba_manual, text="Digite números separados por vírgula:"
        ).pack(anchor=tk.W, pady=(0, 5))
        self.entry_dados = ttk.Entry(aba_manual, width=50)
        self.entry_dados.pack(fill=tk.X, pady=(0, 15))

        btn_calc_manual = ttk.Button(
            aba_manual,
            text="Calcular Entrada",
            command=self.processar_entrada_manual,
        )
        btn_calc_manual.pack(anchor=tk.W)

        # --- ABA 2: Entrada por Arquivo (COM DRAG & DROP) ---
        aba_arquivo = ttk.Frame(notebook, padding="15")
        notebook.add(aba_arquivo, text="Entrada por Arquivo")

        ttk.Label(
            aba_arquivo,
            text="Selecione ou arraste um arquivo (.csv, .xlsx, .txt, .json, .tsv):",
        ).pack(anchor=tk.W, pady=(0, 10))

        # Substituído ttk por tk puro no Frame e Label da caixa de arrastar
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

        # Registra o Drag & Drop tanto no container quanto no texto
        # ignore o erro, esses dois métodos drop_target e dnd_bind  ele não vai achar mesmo, mas funciona
        self.frame_dnd.drop_target_register(DND_FILES)
        self.frame_dnd.dnd_bind("<<Drop>>", self.ao_soltar_arquivo)

        self.lbl_arquivo.drop_target_register(DND_FILES)
        self.lbl_arquivo.dnd_bind("<<Drop>>", self.ao_soltar_arquivo)

        # Botão alternativo de busca
        btn_buscar = ttk.Button(
            self.frame_dnd,
            text="Buscar no Computador",
            command=self.buscar_arquivo,
        )
        btn_buscar.pack(pady=5)

        btn_calc_arquivo = ttk.Button(
            aba_arquivo,
            text="Processar Arquivo",
            command=self.processar_entrada_arquivo,
        )
        btn_calc_arquivo.pack(anchor=tk.W)

        # --- ÁREA COMUM: Resultados ---
        frame_resultado = ttk.Frame(main_frame)
        frame_resultado.pack(fill=tk.BOTH, expand=True)

        ttk.Separator(frame_resultado, orient="horizontal").pack(
            fill=tk.X, pady=(0, 15)
        )
        self.resultado_label = ttk.Label(
            frame_resultado, text="Resultado:\n-", font=("Arial", 10, "bold")
        )
        self.resultado_label.pack(anchor=tk.W)

    # --- MÉTODOS DE AÇÃO ---


    def ao_soltar_arquivo(self, event):
        """Método disparado quando o usuário solta um arquivo na janela"""
        # Trata caminhos que vêm envolvidos por chaves {} no Windows/Linux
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
            initialdir=os.path.expanduser("~"),  # Abre direto na Home do usuário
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
        self.resultado_label.config(text=f"Resultado:\n{texto}")
