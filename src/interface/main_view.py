from __future__ import annotations

import os
import tkinter as tk
from tkinter import filedialog, messagebox, scrolledtext, ttk
from typing import TYPE_CHECKING

from tkinterdnd2 import DND_FILES, TkinterDnD

from services import relatorio_pdf_service

if TYPE_CHECKING:
    from main_presenter import MainPresenter


class MainView(TkinterDnD.Tk):
    """A View (Tkinter) do padrão MVP: monta a janela, todas as abas e widgets, e
    repassa cada ação do usuário ao `controller` (o MainPresenter). Não contém
    lógica de cálculo — só desenho de tela e leitura/escrita de widgets."""

    def __init__(self):
        # Estado de UI puro (nada de regra de negócio): caminho do arquivo escolhido,
        # pilha de perguntas dinâmicas, ordem das categorias ordinais e gráficos já gerados.
        super().__init__()
        self.title("Calculadora Estatistica")
        self.geometry("1400x820")
        self.minsize(950, 680)
        self.controller = None
        self.caminho_arquivo = None
        self.pilha_perguntas = []
        self.colunas_ordinais = []
        self.ordens_categorias_ordinais = {}
        self.graficos_disponiveis = {}
        self.pasta_graficos_atual = None

        self._aplicar_estilo()
        self.criar_interface()

    def set_controller(self, controller: MainPresenter):
        """Injeta o Presenter depois da View já construída (ver main.py) — quebra o
        ciclo de dependência entre View e Presenter na criação dos dois objetos."""
        self.controller = controller

    # --- MONTAGEM DA INTERFACE ---

    def _aplicar_estilo(self):
        # Tema ttk mais próximo do visual nativo do Windows disponível, com fontes
        # e paddings padronizados para toda a aplicação.
        estilo = ttk.Style(self)
        for tema in ("vista", "clam"):
            if tema in estilo.theme_names():
                estilo.theme_use(tema)
                break

        fonte_padrao = ("Segoe UI", 10)
        estilo.configure(".", font=fonte_padrao)
        estilo.configure("TButton", padding=6)
        estilo.configure("TLabelframe.Label", font=("Segoe UI", 10, "bold"))


    def criar_interface(self):
        # Monta o layout raiz (painel de abas à esquerda + painel de resultado à
        # direita) e delega a construção de cada aba a um método próprio.
        main_frame = ttk.Frame(self, padding="15")
        main_frame.pack(fill=tk.BOTH, expand=True)

        paned = ttk.PanedWindow(main_frame, orient=tk.HORIZONTAL)
        paned.pack(fill=tk.BOTH, expand=True)

        frame_abas = ttk.Frame(paned)
        frame_resultado = ttk.Frame(paned)
        paned.add(frame_abas, weight=3)
        paned.add(frame_resultado, weight=2)

        self.notebook = ttk.Notebook(frame_abas)
        self.notebook.pack(fill=tk.BOTH, expand=True)

        self._criar_aba_arquivo(self.notebook)
        self._criar_aba_perguntas(self.notebook)
        self._criar_aba_geradores(self.notebook)
        self._criar_aba_separatrizes(self.notebook)
        self._criar_aba_correlacao(self.notebook)
        self._criar_aba_detector(self.notebook)
        self._criar_aba_graficos(self.notebook)
        self._criar_area_resultado(frame_resultado)


    def _criar_aba_arquivo(self, notebook: ttk.Notebook):
        # Monta a aba "Entrada por Arquivo": instrução, área de drag-and-drop e botão "Processar Arquivo".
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
        # Monta a caixa de drag-and-drop e registra o label/frame como alvo de drop
        # (tkinterdnd2) e o botão alternativo de busca manual pelo explorador de arquivos.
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
            widget.drop_target_register(DND_FILES)  # type: ignore
            widget.dnd_bind("<<Drop>>", self.ao_soltar_arquivo)  # type: ignore

        ttk.Button(
            self.frame_dnd,
            text="Buscar no Computador",
            command=self.buscar_arquivo,
        ).pack(pady=5)


    def _criar_aba_perguntas(self, notebook: ttk.Notebook):
        # Monta a aba "Perguntas" vazia; o conteúdo real (perguntas dinâmicas sobre
        # colunas ordinais) só é preenchido por iniciar_perguntas() após processar um arquivo.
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
        # Monta a aba "Separatrizes": combos de coluna/tipo, campo de valor e botão de consulta.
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

        self.lbl_resultado_regiao = ttk.Label(aba, text="", wraplength=480, font=("Segoe UI", 10, "bold"))
        self.lbl_resultado_regiao.pack(anchor=tk.W, pady=(0, 10))

        self.lbl_formula_separatriz = ttk.Label(
            aba, text="", wraplength=480, foreground="#555555", font=("Segoe UI", 8)
        )
        self.lbl_formula_separatriz.pack(anchor=tk.W)


    def _consultar_regiao(self):
        # Handler do botão "Consultar Região": valida os campos e delega ao controller.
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
        # Handler do botão "Abrir pasta de gráficos": abre a pasta no explorador do SO.
        if self.pasta_graficos_atual:
            os.startfile(self.pasta_graficos_atual)


    def habilitar_consulta_regiao(self, colunas: list[str]):
        # Chamado pelo controller após processar um arquivo (ou gerar/remover dados):
        # popula o combo de colunas e libera os campos da aba "Separatrizes".
        self.combo_coluna_separatriz.config(values=colunas)
        self.combo_coluna_separatriz.config(state="readonly" if colunas else "disabled")
        if colunas:
            self.combo_coluna_separatriz.current(0)

        self.combo_tipo_separatriz.config(state="readonly" if colunas else "disabled")
        if colunas:
            self.combo_tipo_separatriz.current(0)

        self.entry_valor_separatriz.config(state="normal" if colunas else "disabled")
        self.btn_consultar_regiao.config(state="normal" if colunas else "disabled")


    def exibir_resultado_regiao(self, texto: str, formula: str = ""):
        # Chamado pelo controller com o resultado da consulta de região e a fórmula/lógica.
        self.lbl_resultado_regiao.config(text=texto)
        self.lbl_formula_separatriz.config(text=formula)


    def exibir_graficos_gerados(self, caminhos: dict):
        # Chamado pelo controller sempre que novos gráficos são salvos: registra os
        # caminhos, libera o combo/botão da aba "Gráficos" e já mostra o último gerado.
        if not caminhos:
            return

        self.graficos_disponiveis.update(caminhos)
        self.pasta_graficos_atual = os.path.dirname(next(iter(caminhos.values())))
        self.btn_abrir_pasta_graficos.config(state="normal")

        nomes = list(self.graficos_disponiveis.keys())
        self.combo_grafico_atual.config(values=nomes, state="readonly")

        ultimo_nome = list(caminhos.keys())[-1]
        self.combo_grafico_atual.set(ultimo_nome)
        self._exibir_grafico_selecionado()


    def _criar_aba_graficos(self, notebook: ttk.Notebook):
        # Monta a aba "Gráficos": combo de seleção, botão para abrir a pasta e área de preview da imagem.
        aba = ttk.Frame(notebook, padding="15")
        notebook.add(aba, text="Gráficos")

        frame_topo = ttk.Frame(aba)
        frame_topo.pack(fill=tk.X, pady=(0, 10))

        ttk.Label(frame_topo, text="Gráfico:").pack(side=tk.LEFT)
        self.combo_grafico_atual = ttk.Combobox(frame_topo, state="disabled", width=40)
        self.combo_grafico_atual.pack(side=tk.LEFT, padx=(10, 10))
        self.combo_grafico_atual.bind("<<ComboboxSelected>>", self._exibir_grafico_selecionado)

        self.btn_abrir_pasta_graficos = ttk.Button(
            frame_topo, text="Abrir pasta de gráficos", command=self._abrir_pasta_graficos, state="disabled"
        )
        self.btn_abrir_pasta_graficos.pack(side=tk.LEFT)

        frame_imagem = ttk.Frame(aba, relief="solid", borderwidth=1)
        frame_imagem.pack(fill=tk.BOTH, expand=True)

        self.lbl_imagem_grafico = ttk.Label(
            frame_imagem,
            text="Nenhum gráfico gerado ainda — processe um arquivo ou use alguma das análises.",
            anchor=tk.CENTER,
            justify=tk.CENTER,
        )
        self.lbl_imagem_grafico.pack(fill=tk.BOTH, expand=True)


    def _exibir_grafico_selecionado(self, event=None):
        # Carrega o PNG do gráfico escolhido no combo e o reduz (subsample) se for
        # largo demais para a área de preview, para não distorcer o layout da aba.
        nome = self.combo_grafico_atual.get()
        caminho = self.graficos_disponiveis.get(nome)

        if not caminho or not os.path.exists(caminho):
            return

        imagem = tk.PhotoImage(file=caminho)
        fator = max(1, imagem.width() // 700)
        if fator > 1:
            imagem = imagem.subsample(fator)

        self._imagem_grafico_atual = imagem  # mantém referência viva (evita garbage collection)
        self.lbl_imagem_grafico.config(image=imagem, text="")


    def _criar_aba_correlacao(self, notebook: ttk.Notebook):
        # Monta a aba "Correlação": combos de coluna X/Y, botão de cálculo e, abaixo, o campo de previsão de Y.
        aba = ttk.Frame(notebook, padding="15")
        notebook.add(aba, text="Correlação")

        ttk.Label(
            aba, text="Calcule a correlação e a regressão linear entre duas colunas numéricas:"
        ).pack(anchor=tk.W, pady=(0, 10))

        frame_form = ttk.Frame(aba)
        frame_form.pack(fill=tk.X)

        ttk.Label(frame_form, text="Coluna X:").grid(row=0, column=0, sticky=tk.W, pady=3)
        self.combo_coluna_x_correlacao = ttk.Combobox(frame_form, state="disabled", width=25)
        self.combo_coluna_x_correlacao.grid(row=0, column=1, padx=(10, 0))

        ttk.Label(frame_form, text="Coluna Y:").grid(row=1, column=0, sticky=tk.W, pady=3)
        self.combo_coluna_y_correlacao = ttk.Combobox(frame_form, state="disabled", width=25)
        self.combo_coluna_y_correlacao.grid(row=1, column=1, padx=(10, 0))

        self.btn_calcular_correlacao = ttk.Button(
            aba, text="Calcular Correlação", command=self._calcular_correlacao, state="disabled"
        )
        self.btn_calcular_correlacao.pack(anchor=tk.W, pady=(15, 5))

        self.lbl_resultado_correlacao = ttk.Label(aba, text="", wraplength=480, justify=tk.LEFT)
        self.lbl_resultado_correlacao.pack(anchor=tk.W, pady=(0, 5))

        self.lbl_formula_correlacao = ttk.Label(
            aba, text="", wraplength=480, foreground="#555555", font=("Segoe UI", 8)
        )
        self.lbl_formula_correlacao.pack(anchor=tk.W, pady=(0, 15))

        ttk.Separator(aba, orient="horizontal").pack(fill=tk.X, pady=(0, 15))

        frame_previsao = ttk.Frame(aba)
        frame_previsao.pack(fill=tk.X)

        ttk.Label(frame_previsao, text="Prever Y a partir de X:").grid(row=0, column=0, sticky=tk.W)
        self.entry_valor_previsao = ttk.Entry(frame_previsao, width=20, state="disabled")
        self.entry_valor_previsao.grid(row=0, column=1, padx=(10, 0))

        self.btn_prever = ttk.Button(
            frame_previsao, text="Prever", command=self._prever, state="disabled"
        )
        self.btn_prever.grid(row=0, column=2, padx=(10, 0))

        self.lbl_resultado_previsao = ttk.Label(aba, text="", font=("Arial", 10, "bold"))
        self.lbl_resultado_previsao.pack(anchor=tk.W, pady=(10, 0))


    def _calcular_correlacao(self):
        # Handler do botão "Calcular Correlação": valida os campos e delega ao controller.
        if not self.controller:
            return

        coluna_x = self.combo_coluna_x_correlacao.get()
        coluna_y = self.combo_coluna_y_correlacao.get()

        if not coluna_x or not coluna_y:
            messagebox.showwarning("Aviso", "Selecione as duas colunas.")
            return

        self.controller.consultar_correlacao(coluna_x, coluna_y)


    def _prever(self):
        # Handler do botão "Prever": valida o campo de X e delega ao controller.
        if not self.controller:
            return

        valor = self.entry_valor_previsao.get()
        if not valor.strip():
            messagebox.showwarning("Aviso", "Informe um valor de X.")
            return

        self.controller.prever_valor_y(valor)


    def habilitar_correlacao(self, colunas: list[str]):
        # Chamado pelo controller quando há ao menos 2 colunas numéricas disponíveis;
        # libera os combos de X/Y e o botão de cálculo da aba "Correlação".
        estado = "readonly" if colunas else "disabled"

        self.combo_coluna_x_correlacao.config(values=colunas, state=estado)
        self.combo_coluna_y_correlacao.config(values=colunas, state=estado)
        if colunas:
            self.combo_coluna_x_correlacao.current(0)
            self.combo_coluna_y_correlacao.current(min(1, len(colunas) - 1))

        self.btn_calcular_correlacao.config(state="normal" if colunas else "disabled")

        if not colunas:
            self.entry_valor_previsao.config(state="disabled")
            self.btn_prever.config(state="disabled")


    def exibir_resultado_correlacao(self, texto: str, formula: str = ""):
        # Chamado pelo controller com o resultado da correlação/regressão; o campo de
        # previsão só é liberado se o cálculo não terminou em erro.
        self.lbl_resultado_correlacao.config(text=texto)
        self.lbl_formula_correlacao.config(text=formula)

        estado = "disabled" if texto.startswith("Erro") else "normal"
        self.entry_valor_previsao.config(state=estado)
        self.btn_prever.config(state=estado)


    def exibir_resultado_previsao(self, texto: str):
        # Chamado pelo controller com o valor de Y previsto a partir do X informado.
        self.lbl_resultado_previsao.config(text=texto)


    def _criar_aba_geradores(self, notebook: ttk.Notebook):
        # Monta a aba "Geradores": seção univariada seguida da seção bivariada.
        aba = ttk.Frame(notebook, padding="15")
        notebook.add(aba, text="Geradores")

        self._criar_secao_gerador_univariado(aba)
        ttk.Separator(aba, orient="horizontal").pack(fill=tk.X, pady=15)
        self._criar_secao_gerador_bivariado(aba)


    def _criar_secao_gerador_univariado(self, aba: ttk.Frame):
        # Monta o painel "Gerador Univariado": coluna de origem, modo, campos de média/desvio-alvo e N.
        frame = ttk.LabelFrame(aba, text=" Gerador Univariado ", padding=10)
        frame.pack(fill=tk.X)

        ttk.Label(frame, text="Coluna de origem:").grid(row=0, column=0, sticky=tk.W, pady=3)
        self.combo_coluna_origem_gerador = ttk.Combobox(frame, state="disabled", width=22)
        self.combo_coluna_origem_gerador.grid(row=0, column=1, padx=(10, 0))

        ttk.Label(frame, text="Modo:").grid(row=1, column=0, sticky=tk.W, pady=3)
        self.combo_modo_univariado = ttk.Combobox(
            frame,
            state="disabled",
            width=35,
            values=[
                "Preservar estatísticas (paramétrico)",
                "Preservar estatísticas (bootstrap+ruído)",
                "Novos parâmetros",
            ],
        )
        self.combo_modo_univariado.grid(row=1, column=1, columnspan=2, padx=(10, 0), sticky=tk.W)
        self.combo_modo_univariado.bind("<<ComboboxSelected>>", self._alternar_campos_univariado)

        ttk.Label(frame, text="Média desejada da coluna final (se novos parâmetros):").grid(
            row=2, column=0, sticky=tk.W, pady=3
        )
        self.entry_media_gerador = ttk.Entry(frame, width=15, state="disabled")
        self.entry_media_gerador.grid(row=2, column=1, padx=(10, 0), sticky=tk.W)

        ttk.Label(frame, text="Desvio desejado da coluna final (se novos parâmetros):").grid(
            row=3, column=0, sticky=tk.W, pady=3
        )
        self.entry_desvio_gerador = ttk.Entry(frame, width=15, state="disabled")
        self.entry_desvio_gerador.grid(row=3, column=1, padx=(10, 0), sticky=tk.W)

        ttk.Label(frame, text="N (quantidade a gerar):").grid(row=4, column=0, sticky=tk.W, pady=3)
        self.entry_n_gerador = ttk.Entry(frame, width=15, state="disabled")
        self.entry_n_gerador.grid(row=4, column=1, padx=(10, 0), sticky=tk.W)

        self.btn_gerar_univariado = ttk.Button(
            frame, text="Gerar", command=self._gerar_univariado, state="disabled"
        )
        self.btn_gerar_univariado.grid(row=5, column=0, pady=(10, 0), sticky=tk.W)

        self.btn_remover_gerado_univariado = ttk.Button(
            frame,
            text="Remover dados gerados",
            command=self._remover_dados_gerados_univariado,
            state="disabled",
        )
        self.btn_remover_gerado_univariado.grid(row=5, column=1, pady=(10, 0), sticky=tk.W)

        self.lbl_resultado_gerador_univariado = ttk.Label(frame, text="", wraplength=480, justify=tk.LEFT)
        self.lbl_resultado_gerador_univariado.grid(row=6, column=0, columnspan=3, sticky=tk.W, pady=(10, 0))

        self.lbl_formula_gerador_univariado = ttk.Label(
            frame, text="", wraplength=480, foreground="#555555", font=("Segoe UI", 8)
        )
        self.lbl_formula_gerador_univariado.grid(row=7, column=0, columnspan=3, sticky=tk.W, pady=(5, 0))


    def _criar_secao_gerador_bivariado(self, aba: ttk.Frame):
        # Monta o painel "Gerador Bivariado": colunas X/Y, modo, campos de médias/desvios/correlação-alvo e N.
        frame = ttk.LabelFrame(aba, text=" Gerador Bivariado ", padding=10)
        frame.pack(fill=tk.X)

        ttk.Label(frame, text="Coluna X:").grid(row=0, column=0, sticky=tk.W, pady=3)
        self.combo_coluna_x_gerador = ttk.Combobox(frame, state="disabled", width=22)
        self.combo_coluna_x_gerador.grid(row=0, column=1, padx=(10, 0))

        ttk.Label(frame, text="Coluna Y:").grid(row=1, column=0, sticky=tk.W, pady=3)
        self.combo_coluna_y_gerador = ttk.Combobox(frame, state="disabled", width=22)
        self.combo_coluna_y_gerador.grid(row=1, column=1, padx=(10, 0))

        ttk.Label(frame, text="Modo:").grid(row=2, column=0, sticky=tk.W, pady=3)
        self.combo_modo_bivariado = ttk.Combobox(
            frame,
            state="disabled",
            width=35,
            values=["Preservar correlação original", "Novos parâmetros"],
        )
        self.combo_modo_bivariado.grid(row=2, column=1, columnspan=2, padx=(10, 0), sticky=tk.W)
        self.combo_modo_bivariado.bind("<<ComboboxSelected>>", self._alternar_campos_bivariado)

        campos = [
            ("Média X desejada (coluna final):", "entry_media_x_gerador"),
            ("Desvio X desejado (coluna final):", "entry_desvio_x_gerador"),
            ("Média Y desejada (coluna final):", "entry_media_y_gerador"),
            ("Desvio Y desejado (coluna final):", "entry_desvio_y_gerador"),
            ("Correlação alvo da coluna final (-1 a 1):", "entry_correlacao_gerador"),
        ]
        for indice, (rotulo, nome_atributo) in enumerate(campos, start=3):
            ttk.Label(frame, text=rotulo).grid(row=indice, column=0, sticky=tk.W, pady=3)
            entry = ttk.Entry(frame, width=15, state="disabled")
            entry.grid(row=indice, column=1, padx=(10, 0), sticky=tk.W)
            setattr(self, nome_atributo, entry)

        ttk.Label(frame, text="N (quantidade a gerar):").grid(row=8, column=0, sticky=tk.W, pady=3)
        self.entry_n_bivariado = ttk.Entry(frame, width=15, state="disabled")
        self.entry_n_bivariado.grid(row=8, column=1, padx=(10, 0), sticky=tk.W)

        self.btn_gerar_bivariado = ttk.Button(
            frame, text="Gerar", command=self._gerar_bivariado, state="disabled"
        )
        self.btn_gerar_bivariado.grid(row=9, column=0, pady=(10, 0), sticky=tk.W)

        self.btn_remover_gerado_bivariado = ttk.Button(
            frame,
            text="Remover dados gerados",
            command=self._remover_dados_gerados_bivariado,
            state="disabled",
        )
        self.btn_remover_gerado_bivariado.grid(row=9, column=1, pady=(10, 0), sticky=tk.W)

        self.lbl_resultado_gerador_bivariado = ttk.Label(frame, text="", wraplength=480, justify=tk.LEFT)
        self.lbl_resultado_gerador_bivariado.grid(row=10, column=0, columnspan=3, sticky=tk.W, pady=(10, 0))

        self.lbl_formula_gerador_bivariado = ttk.Label(
            frame, text="", wraplength=480, foreground="#555555", font=("Segoe UI", 8)
        )
        self.lbl_formula_gerador_bivariado.grid(row=11, column=0, columnspan=3, sticky=tk.W, pady=(5, 0))


    def _alternar_campos_univariado(self, event=None):
        # A coluna de origem/destino fica sempre selecionável — mesmo em "Novos
        # parâmetros" os dados novos são somados a ela (nunca criam coluna nova),
        # e os parâmetros informados passam a ser a meta da coluna final combinada.
        novos_parametros = self.combo_modo_univariado.get() == "Novos parâmetros"
        estado = "normal" if novos_parametros else "disabled"

        self.entry_media_gerador.config(state=estado)
        self.entry_desvio_gerador.config(state=estado)


    def _alternar_campos_bivariado(self, event=None):
        novos_parametros = self.combo_modo_bivariado.get() == "Novos parâmetros"
        estado = "normal" if novos_parametros else "disabled"

        for nome_atributo in (
            "entry_media_x_gerador", "entry_desvio_x_gerador",
            "entry_media_y_gerador", "entry_desvio_y_gerador", "entry_correlacao_gerador",
        ):
            getattr(self, nome_atributo).config(state=estado)


    def _gerar_univariado(self):
        # Handler do botão "Gerar" (univariado): valida modo/N e delega ao controller.
        if not self.controller:
            return

        n_texto = self.entry_n_gerador.get()
        modo_texto = self.combo_modo_univariado.get()
        if not modo_texto or not n_texto.strip():
            messagebox.showwarning("Aviso", "Informe o modo e o N.")
            return

        self.controller.gerar_dados_univariado(
            self.combo_coluna_origem_gerador.get() or None,
            n_texto,
            modo_texto,
            self.entry_media_gerador.get() or None,
            self.entry_desvio_gerador.get() or None,
        )


    def _gerar_bivariado(self):
        # Handler do botão "Gerar" (bivariado): valida modo/N e delega ao controller.
        if not self.controller:
            return

        n_texto = self.entry_n_bivariado.get()
        modo_texto = self.combo_modo_bivariado.get()
        if not modo_texto or not n_texto.strip():
            messagebox.showwarning("Aviso", "Informe o modo e o N.")
            return

        parametros = {
            "media_x": self.entry_media_x_gerador.get(),
            "desvio_x": self.entry_desvio_x_gerador.get(),
            "media_y": self.entry_media_y_gerador.get(),
            "desvio_y": self.entry_desvio_y_gerador.get(),
            "correlacao": self.entry_correlacao_gerador.get(),
        }

        self.controller.gerar_dados_bivariado(
            self.combo_coluna_x_gerador.get() or None,
            self.combo_coluna_y_gerador.get() or None,
            n_texto,
            modo_texto,
            parametros,
        )


    def _remover_dados_gerados_univariado(self):
        # Handler do botão "Remover dados gerados" (univariado).
        if self.controller:
            self.controller.remover_dados_gerados_univariado()


    def _remover_dados_gerados_bivariado(self):
        # Handler do botão "Remover dados gerados" (bivariado).
        if self.controller:
            self.controller.remover_dados_gerados_bivariado()


    def habilitar_gerador_univariado(self, colunas: list[str]):
        # Chamado pelo controller após processar um arquivo (ou gerar/remover dados):
        # popula o combo de coluna de origem e libera os campos do gerador univariado.
        self.combo_coluna_origem_gerador.config(values=colunas, state="readonly" if colunas else "disabled")
        if colunas:
            self.combo_coluna_origem_gerador.current(0)

        self.combo_modo_univariado.config(state="readonly")
        self.combo_modo_univariado.current(0)
        self.entry_n_gerador.config(state="normal")
        self.btn_gerar_univariado.config(state="normal")
        self.btn_remover_gerado_univariado.config(state="disabled")
        self._alternar_campos_univariado()


    def habilitar_gerador_bivariado(self, colunas: list[str]):
        # Chamado pelo controller quando há ao menos 2 colunas numéricas disponíveis:
        # popula os combos de X/Y e libera os campos do gerador bivariado.
        estado = "readonly" if colunas else "disabled"

        self.combo_coluna_x_gerador.config(values=colunas, state=estado)
        self.combo_coluna_y_gerador.config(values=colunas, state=estado)
        if colunas:
            self.combo_coluna_x_gerador.current(0)
            self.combo_coluna_y_gerador.current(min(1, len(colunas) - 1))

        self.combo_modo_bivariado.config(state="readonly" if colunas else "disabled")
        if colunas:
            self.combo_modo_bivariado.current(0)

        self.entry_n_bivariado.config(state="normal" if colunas else "disabled")
        self.btn_gerar_bivariado.config(state="normal" if colunas else "disabled")
        self.btn_remover_gerado_bivariado.config(state="disabled")
        self._alternar_campos_bivariado()


    def exibir_resultado_gerador_univariado(self, texto: str, formula: str = ""):
        # Chamado pelo controller com o resultado da geração/remoção univariada.
        self.lbl_resultado_gerador_univariado.config(text=texto)
        self.lbl_formula_gerador_univariado.config(text=formula)


    def exibir_resultado_gerador_bivariado(self, texto: str, formula: str = ""):
        # Chamado pelo controller com o resultado da geração/remoção bivariada.
        self.lbl_resultado_gerador_bivariado.config(text=texto)
        self.lbl_formula_gerador_bivariado.config(text=formula)


    def habilitar_remover_gerado_univariado(self):
        # Chamado pelo controller após uma geração univariada bem-sucedida.
        self.btn_remover_gerado_univariado.config(state="normal")


    def habilitar_remover_gerado_bivariado(self):
        # Chamado pelo controller após uma geração bivariada bem-sucedida.
        self.btn_remover_gerado_bivariado.config(state="normal")


    def confirmar_geracao_distorcida(self, detalhes: str) -> bool:
        """Chamado pelo controller quando os dados gerados ficariam muito distantes da
        dispersão original: pede confirmação explícita do usuário antes de aplicá-los."""
        return messagebox.askyesno(
            "Dados gerados muito distantes do original",
            f"{detalhes}\n\nContinuar mesmo assim?",
        )


    def _criar_aba_detector(self, notebook: ttk.Notebook):
        # Monta a aba "Detector": combos de coluna, botões de detecção e área de texto do resultado.
        aba = ttk.Frame(notebook, padding="15")
        notebook.add(aba, text="Detector")

        ttk.Label(
            aba, text="Analise uma coluna em busca de indícios de dados artificiais:"
        ).pack(anchor=tk.W, pady=(0, 10))

        frame_form = ttk.Frame(aba)
        frame_form.pack(fill=tk.X)

        ttk.Label(frame_form, text="Coluna:").grid(row=0, column=0, sticky=tk.W, pady=3)
        self.combo_coluna_detector = ttk.Combobox(frame_form, state="disabled", width=25)
        self.combo_coluna_detector.grid(row=0, column=1, padx=(10, 0))

        ttk.Label(frame_form, text="2ª coluna (correlação, opcional):").grid(row=1, column=0, sticky=tk.W, pady=3)
        self.combo_coluna_correlacao_detector = ttk.Combobox(frame_form, state="disabled", width=25)
        self.combo_coluna_correlacao_detector.grid(row=1, column=1, padx=(10, 0))

        frame_botoes = ttk.Frame(aba)
        frame_botoes.pack(fill=tk.X, pady=(10, 10))

        self.btn_detectar = ttk.Button(
            frame_botoes, text="Detectar", command=self._detectar, state="disabled"
        )
        self.btn_detectar.pack(side=tk.LEFT)

        self.btn_detectar_todas_colunas = ttk.Button(
            frame_botoes,
            text="Detectar todas as colunas",
            command=self._detectar_todas_colunas,
            state="disabled",
        )
        self.btn_detectar_todas_colunas.pack(side=tk.LEFT, padx=(10, 0))

        self.btn_testar_dados_gerados_univariado = ttk.Button(
            frame_botoes,
            text="Testar dados gerados (univariado)",
            command=lambda: self._testar_dados_gerados("univariado"),
        )
        self.btn_testar_dados_gerados_univariado.pack(side=tk.LEFT, padx=(10, 0))

        self.btn_testar_dados_gerados_bivariado = ttk.Button(
            frame_botoes,
            text="Testar dados gerados (bivariado)",
            command=lambda: self._testar_dados_gerados("bivariado"),
        )
        self.btn_testar_dados_gerados_bivariado.pack(side=tk.LEFT, padx=(10, 0))

        self.txt_resultado_detector = scrolledtext.ScrolledText(
            aba, font=("Arial", 9), wrap=tk.WORD, height=12, bd=1, relief="solid"
        )
        self.txt_resultado_detector.pack(fill=tk.BOTH, expand=True)
        self.txt_resultado_detector.insert(tk.END, "Nenhuma análise realizada ainda.")
        self.txt_resultado_detector.config(state="disabled")


    def _detectar(self):
        # Handler do botão "Detectar": valida a coluna e delega ao controller.
        if not self.controller:
            return

        coluna = self.combo_coluna_detector.get()
        if not coluna:
            messagebox.showwarning("Aviso", "Selecione uma coluna.")
            return

        coluna_correlacao = self.combo_coluna_correlacao_detector.get() or None
        self.controller.detectar_coluna(coluna, coluna_correlacao)


    def _testar_dados_gerados(self, qual: str):
        # Handler dos botões "Testar dados gerados (univariado/bivariado)".
        if not self.controller:
            return

        self.controller.detectar_dados_gerados(qual)


    def _detectar_todas_colunas(self):
        # Handler do botão "Detectar todas as colunas".
        if self.controller:
            self.controller.detectar_todas_colunas()


    def habilitar_detector(self, colunas: list[str]):
        # Chamado pelo controller após processar um arquivo (ou gerar/remover dados):
        # popula os combos e libera os botões da aba "Detector".
        estado = "readonly" if colunas else "disabled"

        self.combo_coluna_detector.config(values=colunas, state=estado)
        self.combo_coluna_correlacao_detector.config(values=[""] + colunas, state=estado)
        if colunas:
            self.combo_coluna_detector.current(0)

        self.btn_detectar.config(state="normal" if colunas else "disabled")
        self.btn_detectar_todas_colunas.config(state="normal" if colunas else "disabled")


    def exibir_resultado_deteccao(self, texto: str):
        # Chamado pelo controller com o resultado textual da detecção.
        self.txt_resultado_detector.config(state="normal")
        self.txt_resultado_detector.delete("1.0", tk.END)
        self.txt_resultado_detector.insert(tk.END, texto)
        self.txt_resultado_detector.config(state="disabled")


    def _criar_area_resultado(self, frame_resultado: ttk.Frame):
        # Monta o painel direito: área de texto com o resultado da análise e o botão "Salvar relatório".
        ttk.Label(
            frame_resultado, text="Resultado:", font=("Segoe UI", 10, "bold")
        ).pack(anchor=tk.W, pady=(5, 5))

        self.txt_resultado = scrolledtext.ScrolledText(
            frame_resultado,
            font=("Consolas", 10),
            wrap=tk.WORD,
            height=10,
            bd=1,
            relief="solid",
        )
        self.txt_resultado.pack(fill=tk.BOTH, expand=True)

        self.txt_resultado.insert(tk.END, "Nenhum resultado processado ainda.")
        self.txt_resultado.config(state="disabled")

        ttk.Button(
            frame_resultado,
            text="Salvar relatório",
            command=self._salvar_relatorio,
        ).pack(anchor=tk.W, pady=(10, 0))


    def _salvar_relatorio(self):
        """Handler do botão "Salvar relatório": pede ao controller o texto completo
        (com metodologia e declaração de uso de IA), anexa a lista de gráficos gerados,
        pede o caminho de salvamento e grava tanto o .txt quanto o .pdf correspondente."""
        texto = self.txt_resultado.get("1.0", tk.END).strip()
        if not texto:
            messagebox.showwarning("Aviso", "Não há resultado para salvar ainda.")
            return

        if self.controller:
            texto = self.controller.montar_relatorio_completo(texto)

        texto = self._anexar_secao_graficos(texto)

        caminho = filedialog.asksaveasfilename(
            title="Salvar relatório",
            defaultextension=".txt",
            filetypes=[("Arquivo de texto", "*.txt")],
            initialfile="relatorio.txt",
        )
        if not caminho:
            return

        with open(caminho, "w", encoding="utf-8") as arquivo:
            arquivo.write(texto)

        caminho_pdf = os.path.splitext(caminho)[0] + ".pdf"
        try:
            relatorio_pdf_service.gerar_relatorio_pdf(caminho_pdf, texto, self.graficos_disponiveis)
            mensagem = f"Relatório salvo em:\n{caminho}\n\nVersão em PDF (com gráficos) salva em:\n{caminho_pdf}"
        except OSError:
            mensagem = f"Relatório salvo em:\n{caminho}\n\n(Não foi possível gerar a versão em PDF com gráficos.)"

        messagebox.showinfo("Relatório salvo", mensagem)


    def _anexar_secao_graficos(self, texto: str) -> str:
        # Lista os caminhos de todos os gráficos gerados na sessão ao final do relatório
        # em .txt (o .pdf embute as imagens de fato — ver relatorio_pdf_service).
        if not self.graficos_disponiveis:
            return texto

        linhas = ["==== GRÁFICOS GERADOS NESTA SESSÃO ===="]
        for nome, caminho in self.graficos_disponiveis.items():
            linhas.append(f"* {nome}: {os.path.abspath(caminho)}")
        linhas.append(
            "\n(Anexe as imagens acima ao documento final do trabalho — este "
            "relatório em texto não embute imagens.)"
        )

        return f"{texto}\n\n" + "\n".join(linhas)


    # --- FLUXO DE PERGUNTAS (aba dinâmica, empilha uma pergunta por vez) ---

    def iniciar_perguntas(self):
        # Chamado pelo controller após ler/limpar o arquivo: limpa qualquer pergunta
        # de uma sessão anterior e começa o fluxo do início (colunas ordinais).
        self.notebook.select(self.aba_perguntas)

        for widget in self.frame_perguntas.winfo_children():
            widget.destroy()
        self.pilha_perguntas = []

        self._perguntar_colunas_ordinais()


    def _empilhar_pergunta(self, frame_pergunta: ttk.Frame):
        # Exibe o frame de uma nova pergunta e o registra na pilha, para permitir
        # voltar e corrigir uma resposta anterior (ver _voltar_pergunta).
        frame_pergunta.pack(fill=tk.X, pady=(0, 10), anchor=tk.N)
        self.pilha_perguntas.append(frame_pergunta)


    def _voltar_pergunta(self, frame_atual: ttk.Frame):
        """Desfaz a pergunta atual e reabilita a anterior, para corrigir uma resposta errada."""
        if frame_atual not in self.pilha_perguntas:
            return

        indice = self.pilha_perguntas.index(frame_atual)
        if indice == 0:
            return

        self.pilha_perguntas.pop(indice)
        frame_atual.destroy()

        frame_anterior = self.pilha_perguntas[indice - 1]
        reativar = getattr(frame_anterior, "reativar_pergunta", None)
        if reativar:
            reativar()


    def _perguntar_colunas_ordinais(self):
        """Primeira pergunta do fluxo: existe alguma coluna ordinal? "Não" já dispara
        processar_dados_ordinais([]) direto; "Sim" avança para pedir os nomes delas."""
        frame = ttk.Frame(self.frame_perguntas)

        ttk.Label(
            frame,
            text=(
                "Dado ordinal é uma categoria com ordem/hierarquia natural entre os níveis, "
                "mas sem distância numérica definida entre eles "
                "(ex: escolaridade: Fundamental < Médio < Superior; "
                "satisfação: Baixa < Média < Alta)."
            ),
            wraplength=480,
            foreground="#555555",
            font=("Segoe UI", 8, "italic"),
            justify=tk.LEFT,
        ).pack(anchor=tk.W, pady=(0, 8))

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

        def reativar():
            btn_sim.config(state=tk.NORMAL)
            btn_nao.config(state=tk.NORMAL)

        frame.reativar_pergunta = reativar

        self._empilhar_pergunta(frame)


    def _perguntar_nomes_colunas_ordinais(self):
        """Segunda pergunta (só se houver ordinais): pede os nomes das colunas ordinais,
        separados por vírgula, e avança para perguntar a ordem de categorias de cada uma."""
        frame = ttk.Frame(self.frame_perguntas)

        ttk.Label(
            frame,
            text="Quais colunas são ordinais? Informe os nomes exatamente "
            "como aparecem (ex: Escolaridade, Satisfacao):",
        ).pack(anchor=tk.W)

        entry_colunas = ttk.Entry(frame, width=50)
        entry_colunas.pack(fill=tk.X, pady=(5, 5))

        frame_botoes = ttk.Frame(frame)
        frame_botoes.pack(anchor=tk.W)

        def confirmar():
            lista = self.extrair_nomes_colunas_ordinais(entry_colunas.get())
            if not lista:
                messagebox.showwarning("Aviso", "Informe ao menos um nome de coluna.")
                return

            entry_colunas.config(state=tk.DISABLED)
            btn_confirmar.config(state=tk.DISABLED)
            btn_voltar.config(state=tk.DISABLED)
            self.colunas_ordinais = lista

            self._perguntar_ordem_categoria_ordinal(lista)

        btn_confirmar = ttk.Button(frame_botoes, text="Confirmar", command=confirmar)
        btn_confirmar.pack(side=tk.LEFT, padx=(0, 5))

        btn_voltar = ttk.Button(frame_botoes, text="Voltar", command=lambda: self._voltar_pergunta(frame))
        btn_voltar.pack(side=tk.LEFT)

        def reativar():
            entry_colunas.config(state=tk.NORMAL)
            btn_confirmar.config(state=tk.NORMAL)
            btn_voltar.config(state=tk.NORMAL)

        frame.reativar_pergunta = reativar

        self._empilhar_pergunta(frame)


    def _perguntar_ordem_categoria_ordinal(
        self, colunas: list[str], indice: int = 0, ordens: dict[str, list[str]] | None = None
    ):
        """Terceira pergunta: uma rodada por coluna ordinal, pedindo a ordem das categorias
        (menor→maior); recursiva em `indice` até esgotar `colunas`, quando então delega ao
        controller (processar_dados_ordinais) com todas as ordens coletadas."""
        ordens = {} if ordens is None else ordens

        if indice >= len(colunas):
            self.ordens_categorias_ordinais = ordens
            if self.controller:
                self.controller.processar_dados_ordinais(self.colunas_ordinais, ordens)
            return

        coluna = colunas[indice]
        frame = ttk.Frame(self.frame_perguntas)

        ttk.Label(
            frame,
            text=(
                f'Qual a ordem das categorias de "{coluna}", da menor para a maior? '
                "Informe separado por vírgula, na ordem exata (ex: Baixa, Média, Alta). "
                "Deixe em branco se a coluna já vier codificada em números."
            ),
            wraplength=480,
            justify=tk.LEFT,
        ).pack(anchor=tk.W)

        entry_ordem = ttk.Entry(frame, width=50)
        entry_ordem.pack(fill=tk.X, pady=(5, 5))

        frame_botoes = ttk.Frame(frame)
        frame_botoes.pack(anchor=tk.W)

        def confirmar():
            texto = entry_ordem.get().strip()
            entry_ordem.config(state=tk.DISABLED)
            btn_confirmar.config(state=tk.DISABLED)
            btn_voltar.config(state=tk.DISABLED)

            ordem = self.extrair_nomes_colunas_ordinais(texto)
            if ordem:
                ordens[coluna] = ordem
            elif coluna in ordens:
                del ordens[coluna]

            self._perguntar_ordem_categoria_ordinal(colunas, indice + 1, ordens)

        btn_confirmar = ttk.Button(frame_botoes, text="Confirmar", command=confirmar)
        btn_confirmar.pack(side=tk.LEFT, padx=(0, 5))

        btn_voltar = ttk.Button(frame_botoes, text="Voltar", command=lambda: self._voltar_pergunta(frame))
        btn_voltar.pack(side=tk.LEFT)

        def reativar():
            entry_ordem.config(state=tk.NORMAL)
            btn_confirmar.config(state=tk.NORMAL)
            btn_voltar.config(state=tk.NORMAL)

        frame.reativar_pergunta = reativar

        self._empilhar_pergunta(frame)


    @staticmethod
    def extrair_nomes_colunas_ordinais(texto: str) -> list[str]:
        """Converte um texto separado por vírgulas (nomes de colunas ou categorias,
        com aspas opcionais) em uma lista de strings limpas, ignorando itens vazios."""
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
        # Callback de drop (tkinterdnd2): o SO envolve o caminho em {} quando há espaços.
        caminho = event.data.strip("{}")
        self.atualizar_arquivo_selecionado(caminho)


    def buscar_arquivo(self):
        # Handler do botão "Buscar no Computador": abre o diálogo nativo de seleção de arquivo.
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
        # Comum a drag-and-drop e busca manual: guarda o caminho escolhido e atualiza o label.
        self.caminho_arquivo = caminho
        nome_arquivo = os.path.basename(caminho)
        self.lbl_arquivo.config(
            text=f"Arquivo selecionado:\n{nome_arquivo}",
            font=("Arial", 10, "bold"),
        )


    def processar_entrada_arquivo(self):
        # Handler do botão "Processar Arquivo": valida que um arquivo foi escolhido e delega ao controller.
        if not self.controller:
            return

        if not self.caminho_arquivo:
            messagebox.showwarning(
                "Aviso", "Por favor, selecione ou arraste um arquivo primeiro."
            )
            return

        self.controller.processar_entrada_arquivo(self.caminho_arquivo)


    def exibir_resultado(self, texto: str):
        # Chamado pelo controller com o texto do resultado inicial (após processar o arquivo).
        self.txt_resultado.config(state="normal")
        self.txt_resultado.delete("1.0", tk.END)
        self.txt_resultado.insert(tk.END, texto)
        self.txt_resultado.config(state="disabled")

