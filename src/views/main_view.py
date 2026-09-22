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
        self.notebook = notebook = ttk.Notebook(main_frame)
        notebook.pack(fill=tk.X, pady=(0, 20))

        # --- ABA 1: Entrada por Arquivo (COM DRAG & DROP) ---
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

        # --- ABA 2: Perguntas (empilhadas conforme o fluxo avança) ---
        self.aba_perguntas = aba_manual = ttk.Frame(notebook, padding="15")
        notebook.add(aba_manual, text="Perguntas")

        self.frame_perguntas = ttk.Frame(aba_manual)
        self.frame_perguntas.pack(fill=tk.BOTH, expand=True)

        self.pilha_perguntas = []
        self.colunas_ordinais = []

        ttk.Label(
            self.frame_perguntas,
            text='Processe um arquivo na aba "Entrada por Arquivo" para começar.',
            font=("Arial", 10, "italic"),
        ).pack(anchor=tk.W)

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


    def iniciar_perguntas(self):
        """Mostra a aba de perguntas, limpa a pilha e dispara a primeira pergunta do fluxo."""
        self.notebook.select(self.aba_perguntas)

        for widget in self.frame_perguntas.winfo_children():
            widget.destroy()
        self.pilha_perguntas = []

        self._perguntar_colunas_ordinais()


    def _empilhar_pergunta(self, frame_pergunta: ttk.Frame):
        """Adiciona uma nova pergunta ao final da pilha exibida na aba."""
        frame_pergunta.pack(fill=tk.X, pady=(0, 10), anchor=tk.N)
        self.pilha_perguntas.append(frame_pergunta)


    def _perguntar_colunas_ordinais(self):
        """Primeira pergunta do fluxo: existe alguma coluna com dados Ordinais?"""
        frame = ttk.Frame(self.frame_perguntas)

        ttk.Label(
            frame, text="Existe alguma coluna com dados Ordinais?"
        ).pack(anchor=tk.W)

        frame_botoes = ttk.Frame(frame)
        frame_botoes.pack(anchor=tk.W, pady=(5, 0))

        def responder(tem_ordinal: bool):
            btn_sim.config(state=tk.DISABLED)
            btn_nao.config(state=tk.DISABLED)

            if tem_ordinal:
                self._perguntar_nomes_colunas_ordinais()
            else:
                self.colunas_ordinais = []
                if self.controller:
                    self.controller.processar_dados_ordinais([])

        btn_sim = ttk.Button(frame_botoes, text="Sim", command=lambda: responder(True))
        btn_sim.pack(side=tk.LEFT, padx=(0, 5))

        btn_nao = ttk.Button(frame_botoes, text="Não", command=lambda: responder(False))
        btn_nao.pack(side=tk.LEFT)

        self._empilhar_pergunta(frame)


    def _perguntar_nomes_colunas_ordinais(self):
        """Pergunta de acompanhamento: quais colunas são ordinais."""
        frame = ttk.Frame(self.frame_perguntas)

        ttk.Label(
            frame,
            text="Quais colunas são ordinais? Informe os nomes exatamente "
                 "como aparecem (ex: Escolaridade, Satisfacao):",
        ).pack(anchor=tk.W)

        entry_colunas = ttk.Entry(frame, width=50)
        entry_colunas.pack(fill=tk.X, pady=(5, 5))

        def confirmar():
            lista = self.extrair_nomes_colunas_ordinais(entry_colunas.get())
            if not lista:
                messagebox.showwarning(
                    "Aviso", "Informe ao menos um nome de coluna."
                )
                return

            entry_colunas.config(state=tk.DISABLED)
            btn_confirmar.config(state=tk.DISABLED)
            self.colunas_ordinais = lista

            if self.controller:
                self.controller.processar_dados_ordinais(lista)

        btn_confirmar = ttk.Button(frame, text="Confirmar", command=confirmar)
        btn_confirmar.pack(anchor=tk.W)

        self._empilhar_pergunta(frame)


    @staticmethod
    def extrair_nomes_colunas_ordinais(texto: str) -> list[str]:
        """Transforma 'Escolaridade, Satisfacao' em ['Escolaridade', 'Satisfacao']."""
        if not texto or not isinstance(texto, str):
            return []

        nomes = []
        for item in texto.split(","):
            nome = item.strip().strip("'\"")
            if nome:
                nomes.append(nome)

        return nomes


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
