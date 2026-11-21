import os
import tkinter as tk
from tkinter import filedialog, messagebox, scrolledtext, ttk

from tkinterdnd2 import DND_FILES, TkinterDnD


class MainView(TkinterDnD.Tk):
    def __init__(self):
        super().__init__()
        self.title("Calculadora Estatistica")
        self.geometry("600x600")
        self.controller = None
        self.caminho_arquivo = None
        self.pilha_perguntas = []
        self.colunas_ordinais = []

        self.criar_interface()

    def set_controller(self, controller):
        self.controller = controller

    # --- MONTAGEM DA INTERFACE ---

    def criar_interface(self):
        main_frame = ttk.Frame(self, padding="20")
        main_frame.pack(fill=tk.BOTH, expand=True)

        self.notebook = ttk.Notebook(main_frame)
        self.notebook.pack(fill=tk.X, pady=(0, 20))

        self._criar_aba_manual(self.notebook)
        self._criar_aba_arquivo(self.notebook)
        self._criar_aba_perguntas(self.notebook)
        self._criar_aba_separatrizes(self.notebook)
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

    def _criar_aba_perguntas(self, notebook: ttk.Notebook):
        self.aba_perguntas = ttk.Frame(notebook, padding="15")
        notebook.add(self.aba_perguntas, text="Perguntas")

        self.frame_perguntas = ttk.Frame(self.aba_perguntas)
        self.frame_perguntas.pack(fill=tk.BOTH, expand=True)

        ttk.Label(
            self.frame_perguntas,
            text='Processe um arquivo na aba "Entrada por Arquivo" para começar.',
            font=("Arial", 10, "italic"),
        ).pack(anchor=tk.W)

    def _criar_aba_separatrizes(self, notebook: ttk.Notebook):
        aba = ttk.Frame(notebook, padding="15")
        notebook.add(aba, text="Separatrizes")

        ttk.Label(
            aba, text="Consulte em qual região (quartil/decil/percentil) um valor está:"
        ).pack(anchor=tk.W, pady=(0, 10))

        frame_form = ttk.Frame(aba)
        frame_form.pack(fill=tk.X)

        ttk.Label(frame_form, text="Coluna:").grid(row=0, column=0, sticky=tk.W, pady=3)
        self.combo_coluna_separatriz = ttk.Combobox(frame_form, state="disabled", width=25)
        self.combo_coluna_separatriz.grid(row=0, column=1, padx=(10, 0))

        ttk.Label(frame_form, text="Tipo:").grid(row=1, column=0, sticky=tk.W, pady=3)
        self.combo_tipo_separatriz = ttk.Combobox(
            frame_form,
            state="disabled",
            width=25,
            values=["Quartil", "Decil", "Percentil"],
        )
        self.combo_tipo_separatriz.grid(row=1, column=1, padx=(10, 0))

        ttk.Label(frame_form, text="Valor:").grid(row=2, column=0, sticky=tk.W, pady=3)
        self.entry_valor_separatriz = ttk.Entry(frame_form, width=27, state="disabled")
        self.entry_valor_separatriz.grid(row=2, column=1, padx=(10, 0))

        self.btn_consultar_regiao = ttk.Button(
            aba, text="Consultar Região", command=self._consultar_regiao, state="disabled"
        )
        self.btn_consultar_regiao.pack(anchor=tk.W, pady=(15, 5))

        self.lbl_resultado_regiao = ttk.Label(aba, text="", wraplength=480, font=("Arial", 10, "bold"))
        self.lbl_resultado_regiao.pack(anchor=tk.W, pady=(0, 20))

        ttk.Separator(aba, orient="horizontal").pack(fill=tk.X, pady=(0, 15))

        self.btn_abrir_graficos = ttk.Button(
            aba, text="Abrir pasta de gráficos gerados", command=self._abrir_pasta_graficos, state="disabled"
        )
        self.btn_abrir_graficos.pack(anchor=tk.W)

    def _consultar_regiao(self):
        if not self.controller:
            return

        coluna = self.combo_coluna_separatriz.get()
        tipo = self.combo_tipo_separatriz.get()
        valor = self.entry_valor_separatriz.get()

        if not coluna or not tipo or not valor.strip():
            messagebox.showwarning("Aviso", "Selecione a coluna, o tipo e informe um valor.")
            return

        self.controller.consultar_regiao_valor(coluna, tipo, valor)

    def _abrir_pasta_graficos(self):
        if getattr(self, "pasta_graficos_atual", None):
            os.startfile(self.pasta_graficos_atual)

    def habilitar_consulta_regiao(self, colunas: list[str]):
        self.combo_coluna_separatriz.config(values=colunas)
        self.combo_coluna_separatriz.config(state="readonly" if colunas else "disabled")
        if colunas:
            self.combo_coluna_separatriz.current(0)

        self.combo_tipo_separatriz.config(state="readonly" if colunas else "disabled")
        if colunas:
            self.combo_tipo_separatriz.current(0)

        self.entry_valor_separatriz.config(state="normal" if colunas else "disabled")
        self.btn_consultar_regiao.config(state="normal" if colunas else "disabled")

    def exibir_resultado_regiao(self, texto: str):
        self.lbl_resultado_regiao.config(text=texto)

    def exibir_graficos_gerados(self, caminhos: dict):
        if not caminhos:
            self.btn_abrir_graficos.config(state="disabled")
            return

        self.pasta_graficos_atual = os.path.dirname(next(iter(caminhos.values())))
        self.btn_abrir_graficos.config(state="normal")

    def _criar_area_resultado(self, main_frame: ttk.Frame):
        frame_resultado = ttk.Frame(main_frame)
        frame_resultado.pack(fill=tk.BOTH, expand=True)

        ttk.Separator(frame_resultado, orient="horizontal").pack(
            fill=tk.X, pady=(0, 10)
        )

        ttk.Label(
            frame_resultado, text="Resultado:", font=("Arial", 10, "bold")
        ).pack(anchor=tk.W, pady=(0, 5))

        self.txt_resultado = scrolledtext.ScrolledText(
            frame_resultado,
            font=("Arial", 10),
            wrap=tk.WORD,
            height=10,
            bd=1,
            relief="solid",
        )
        self.txt_resultado.pack(fill=tk.BOTH, expand=True)

        self.txt_resultado.insert(tk.END, "Nenhum resultado processado ainda.")
        self.txt_resultado.config(state="disabled")

    # --- FLUXO DE PERGUNTAS (aba dinâmica, empilha uma pergunta por vez) ---

    def iniciar_perguntas(self):
        """Chamado pelo controller assim que um arquivo é lido e limpo com sucesso."""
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
                messagebox.showwarning("Aviso", "Informe ao menos um nome de coluna.")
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
        self.txt_resultado.config(state="normal")
        self.txt_resultado.delete("1.0", tk.END)
        self.txt_resultado.insert(tk.END, texto)
        self.txt_resultado.config(state="disabled")
