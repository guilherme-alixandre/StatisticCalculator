# Funcionalidade do Projeto — Calculadora Estatística

Este documento descreve o que cada diretório e arquivo do projeto faz. Para uma visão geral
do fluxo de uso da aplicação, veja também o `README.md` na raiz.

O projeto segue o padrão **MVP (Model-View-Presenter)**:

- **View** (`src/interface/main_view.py`) — só desenha a interface e repassa eventos.
- **Presenter** (`src/interface/main_presenter.py`) — orquestra tudo: lê o arquivo, chama os
  serviços de cálculo, decide o que mostrar na View e monta o relatório final.
- **Model** — não é uma classe única, mas o conjunto de `dataclasses` e funções puras em
  `src/services/*`, acessadas pelo Presenter através dos `Protocol`s de `modelo_protocol.py`.

## Estrutura de diretórios

```
StatisticsCalculator/
├── README.md                  Visão geral do projeto e como executar
├── funcionalidade.md          Este arquivo
├── requirements.txt           Dependências Python do projeto
├── pytest.ini                 Configuração do pytest (raiz de import = src/)
├── graficos_gerados/          Gráficos .png de sessões rodadas com cwd na raiz do projeto
└── src/
    ├── main.py                 Ponto de entrada da aplicação
    ├── pyrightconfig.json      Configuração do Pyright (raiz de análise = src/)
    ├── entradas/                Arquivos de exemplo para testar a aplicação manualmente
    ├── graficos_gerados/        Gráficos .png de sessões rodadas com cwd em src/
    │
    ├── interface/               Camada MVP: View + Presenter + classificação de variáveis
    │   ├── main_view.py
    │   ├── main_presenter.py
    │   ├── modelo_protocol.py
    │   ├── relatorio_metodologia.py
    │   ├── utils/
    │   │   ├── leitor_entrada.py
    │   │   └── funcoes_limpeza.py
    │   └── variaveis/
    │       ├── variables_enum.py
    │       ├── variable_type_service.py
    │       ├── separatriz_enum.py
    │       └── distribuicao_enum.py
    │
    ├── services/                 Camada de cálculo puro (sem Tkinter, testável isoladamente)
    │   ├── statistic_model.py / statistic_service.py
    │   ├── correlacao_model.py / correlacao_service.py
    │   ├── separatriz_model.py / separatriz_service.py
    │   ├── frequency_model.py / frequency_service.py
    │   ├── distribuicao_model.py / distribuicao_service.py
    │   ├── detector_model.py / detector_service.py
    │   ├── gerador_service.py
    │   ├── grafico_service.py
    │   └── relatorio_pdf_service.py
    │
    └── tests/                    Testes automatizados (pytest), um arquivo por serviço/presenter
        ├── fixtures/              Arquivos de exemplo usados pelos testes
        └── test_*.py
```

## Raiz do projeto

| Arquivo | Função |
|---|---|
| `README.md` | Documentação de entrada do projeto: visão geral, fluxo de uso, tecnologias e como instalar/executar. |
| `funcionalidade.md` | Este arquivo — mapa de diretórios/arquivos e o que cada um faz. |
| `requirements.txt` | Lista de dependências Python fixadas por versão (pandas, numpy, matplotlib, tkinterdnd2, openpyxl, pytest, etc.). |
| `pytest.ini` | Diz ao pytest para tratar `src/` como raiz de import (`pythonpath = src`), permitindo `from interface...` e `from services...` nos testes. |
| `graficos_gerados/` | Pasta de saída padrão dos gráficos (`PASTA_GRAFICOS_PADRAO` em `main_presenter.py`) quando a aplicação é executada com o diretório de trabalho na raiz do projeto. |

## `src/` — raiz do código-fonte

| Arquivo/Pasta | Função |
|---|---|
| `main.py` | Ponto de entrada (`python src/main.py`). Cria a `MainView`, cria o `MainPresenter` injetando a View e o serviço de estatística (`statistic_service`), conecta os dois com `set_controller` e inicia o loop de eventos do Tkinter. |
| `pyrightconfig.json` | Configura o type-checker Pyright para considerar `src/` a raiz de execução/análise (mesmo propósito do `pythonpath` do pytest, mas para o editor/IDE). |
| `entradas/` | Arquivos de exemplo (`.csv`, `.xlsx`) usados manualmente durante o desenvolvimento para testar a leitura e as análises na interface — não são lidos por nenhum teste automatizado. |
| `graficos_gerados/` | Mesma função da pasta homônima na raiz, mas usada quando a aplicação roda com o diretório de trabalho em `src/`. |

## `src/interface/` — View, Presenter e classificação de variáveis

| Arquivo | Função |
|---|---|
| `main_view.py` | A **View** (Tkinter). Monta a janela principal, todas as abas (Entrada por Arquivo, Perguntas, Geradores, Separatrizes, Correlação, Detector, Gráficos) e o painel de resultado/botão "Salvar relatório". Cada ação do usuário (clique, drag-and-drop, Enter) é repassada para o `controller` (o Presenter) — a View não contém lógica de cálculo, só desenho de tela e leitura/escrita de widgets. |
| `main_presenter.py` | O **Presenter**. Recebe eventos da View e orquestra: leitura do arquivo (`leitor_entrada`) → limpeza (`funcoes_limpeza`) → classificação de colunas (`variable_type_service`) → cálculo via os `services/*` → formatação do texto de resultado → geração/remoção de dados sintéticos → montagem do relatório final (texto + metodologia + declaração de uso de IA). É o maior arquivo do projeto porque concentra toda a lógica de aplicação que não é nem "puro cálculo estatístico" (isso fica em `services/`) nem "puro desenho de tela" (isso fica em `main_view.py`). |
| `modelo_protocol.py` | Define dois `typing.Protocol` (interfaces estruturais, sem herança obrigatória): `ModeloEstatisticoProtocol` (o formato esperado de um resultado de estatísticas) e `CalculadoraProtocol` (o formato esperado de um serviço de cálculo). O Presenter depende desses Protocols, não de uma classe concreta — por isso `statistic_service` pode ser passado como `service` no `main.py` sem herdar nada explicitamente (*duck typing* estruturalmente verificado). |
| `relatorio_metodologia.py` | Dados estáticos (não é lógica de cálculo): três dicionários — `TITULOS_METODOLOGIA` (título de cada um dos 15 tópicos do enunciado do trabalho), `GLOSSARIO_TEXTOS` (explicação em linguagem simples de cada tópico) e `METODOLOGIA_TEXTOS` (a fórmula/lógica técnica de cada tópico) — mais `METODOLOGIA_FUNCOES` (quais funções reais implementam cada tópico) e `montar_bloco_codigo()`, que usa `inspect.getsource` para extrair o código-fonte real dessas funções e embuti-lo no relatório final. |
| `utils/leitor_entrada.py` | Leitura de arquivos de entrada. `EXTENSOES` mapeia cada extensão suportada (`.csv`, `.xlsx`, `.json`, `.tsv`, `.txt`) para a função do pandas correspondente; `ler_arquivo`/`define_data_frame` escolhem a função certa pela extensão e devolvem sempre um `DataFrame` padronizado. |
| `utils/funcoes_limpeza.py` | Limpeza automática do `DataFrame` logo após a leitura, antes de qualquer cálculo: `remover_duplicados` (tira linhas repetidas), `tratar_valores_faltantes` (preenche com mediana em colunas numéricas e moda em categóricas) e `tratar_valores_fora_de_faixa` (ajusta outliers pela regra do IQR, 1,5×IQR). `limpar_dados` executa as três em sequência e devolve também um relatório com as contagens de cada ajuste. |
| `variaveis/variables_enum.py` | Enum `tipoVariavel` com os 5 tipos de coluna que o sistema reconhece: `NOMINAL`, `ORDINAL`, `DISCRETA`, `CONTINUA`, `BINARIA`. |
| `variaveis/variable_type_service.py` | `variable_type()` — classifica cada coluna de um `DataFrame` em um `tipoVariavel`, considerando primeiro as colunas que o usuário marcou como ordinais, depois a contagem de valores distintos e o dtype do pandas. |
| `variaveis/separatriz_enum.py` | Enum `TipoSeparatriz`: `QUARTIL`, `DECIL`, `PERCENTIL`. |
| `variaveis/distribuicao_enum.py` | Enum `TipoDistribuicao`: `NORMAL`, `BINOMIAL`. |

## `src/services/` — cálculo puro (sem Tkinter, 100% testável isoladamente)

Cada serviço estatístico é dividido em dois arquivos: um `*_model.py` (apenas a(s)
`dataclass`(es) que representam o resultado) e um `*_service.py` (as funções puras que
calculam esse resultado). Essa separação deixa o "formato do dado" independente de "como ele
é calculado".

| Arquivo | Função |
|---|---|
| `statistic_model.py` | `ModeloEstatistico` — dataclass com o resultado consolidado de tendência central, dispersão e forma (média, mediana, moda, desvio padrão, variância, amplitude, IQR, coeficiente de variação, assimetria, curtose). |
| `statistic_service.py` | Cálculo de média, mediana, moda, variância, desvio padrão, amplitude, IQR, coeficiente de variação, assimetria (Fisher-Pearson ajustada) e curtose (excesso ajustada); `calcular_estatisticas()` monta um `ModeloEstatistico` completo a partir de uma lista de números; `interpretar_assimetria`/`interpretar_curtose` traduzem o valor numérico em uma descrição textual. |
| `correlacao_model.py` | `RegressaoLinearModel` — dataclass com r, R², intercepto, inclinação, n e a equação da reta já formatada como texto. |
| `correlacao_service.py` | Correlação de Pearson, regressão linear simples (mínimos quadrados), `prever_y()` (aplica a equação da reta a um novo X) e `interpretar_forca_correlacao()` (classifica |r| em fraca/moderada/forte etc., com o sinal). |
| `separatriz_model.py` | `RegiaoSeparatrizModel` — dataclass que descreve em qual "fatia" (quartil/decil/percentil) um valor consultado cai. |
| `separatriz_service.py` | `calcular_percentil()` (interpolação linear, mesmo método do NumPy), `calcular_separatrizes()` (todos os cortes de um tipo — ex. Q1..Q3) e `identificar_regiao()` (em qual intervalo entre duas separatrizes um valor específico se encaixa). |
| `frequency_model.py` | `FrequenciaModel` — dataclass com frequência absoluta, relativa, acumulada, acumulada relativa e (quando for uma classe de variável contínua) os limites inferior/superior do intervalo. |
| `frequency_service.py` | Tabela de frequência para valores discretos/categóricos (`calcular_distribuicao_frequencia`) e para variáveis contínuas agrupadas em classes pela regra de Sturges (`calcular_distribuicao_frequencia_classes`); `calcular_distribuicao_frequencia_por_tipo` escolhe automaticamente qual das duas usar. |
| `distribuicao_model.py` | `AjusteDistribuicaoModel` — dataclass com a distribuição escolhida, seus parâmetros estimados, a fórmula em texto, o erro médio de aderência e se o ajuste é aplicável aos dados. |
| `distribuicao_service.py` | Ajuste de distribuição **Normal** (método dos momentos: média/desvio) para variáveis contínuas e **Binomial** (n/p estimados a partir de média e variância) para variáveis discretas subdispersas; `sugerir_distribuicao()` decide automaticamente qual ajustar conforme o tipo da variável. |
| `detector_model.py` | `HeuristicaDeteccaoModel` (resultado de uma heurística isolada) e `RelatorioDeteccaoModel` (agregado de todas as heurísticas aplicadas a uma coluna, com veredito final). |
| `detector_service.py` | Seis heurísticas que indicam possível fabricação manual dos dados: Lei de Benford no 1º dígito, uniformidade do último dígito, proporção de valores redondos, assimetria/curtose suspeitosamente perto de zero, baixa cardinalidade em variável contínua e correlação batendo exatamente em um valor redondo. `detectar_dados_artificiais()` agrega todas em um veredito. |
| `gerador_service.py` | Geração de dados sintéticos: univariados (preservando média/desvio originais, de forma paramétrica ou por bootstrap+ruído, ou resolvendo algebricamente a meta de média/desvio da coluna **combinada**) e bivariados (correlacionados via decomposição de Cholesky, preservando ou impondo uma correlação-alvo entre os pares novos). |
| `grafico_service.py` | Escolhe automaticamente o tipo de gráfico de acordo com o `tipoVariavel` da coluna (histograma para contínua, barras ordenadas para discreta/ordinal, barras sem ordem para nominal/binária, dispersão com reta ajustada para correlação), aplica um estilo visual consistente e salva o resultado em `.png`. |
| `relatorio_pdf_service.py` | Converte o texto do relatório (que usa marcadores ```` ```python ````/```` ```tabela ````/```` ```titulo ```` para indicar blocos especiais) em um PDF visual paginado: página de capa, blocos de prosa com cabeçalhos de seção destacados, blocos de código-fonte e de tabela com estilo próprio, e uma página por gráfico gerado na sessão. |

## `src/tests/` — testes automatizados (pytest)

| Arquivo/Pasta | Função |
|---|---|
| `fixtures/` | Um arquivo de exemplo por formato suportado (`arquivo.csv`, `.tsv`, `.json`, `.txt`, `.xlsx`), usado pelos testes de `leitor_entrada`. |
| `test_statistic_service.py` | Testa `statistic_service.py` (média, mediana, moda, variância, desvio, assimetria, curtose etc.). |
| `test_correlacao_service.py` | Testa `correlacao_service.py` (Pearson, regressão linear, previsão, interpretação de força). |
| `test_separatriz_service.py` | Testa `separatriz_service.py` (percentil, separatrizes, identificação de região). |
| `test_frequency_service.py` | Testa `frequency_service.py` (frequência simples e por classes de Sturges). |
| `test_distribuicao_service.py` | Testa `distribuicao_service.py` (ajuste Normal/Binomial e sugestão automática). |
| `test_detector_service.py` | Testa `detector_service.py` (cada heurística isolada e o agregado). |
| `test_gerador_service.py` | Testa `gerador_service.py` (geração uni/bivariada em todos os modos). |
| `test_grafico_service.py` | Testa `grafico_service.py` (escolha do tipo de gráfico e salvamento em arquivo). |
| `test_relatorio_pdf_service.py` | Testa `relatorio_pdf_service.py` (segmentação do texto e geração do PDF). |
| `test_leitor_entrada.py` | Testa `leitor_entrada.py` contra cada arquivo de `fixtures/`. |
| `test_relatorio_metodologia.py` | Testa `relatorio_metodologia.py` e a montagem do relatório completo (`MainPresenter.montar_relatorio_completo`/`montar_secao_metodologia`). |
| `test_main_presenter_tipos_variavel.py` | Testa a classificação de tipos de variável feita pelo `MainPresenter`. |
| `test_main_presenter_analises.py` | Testa os fluxos de análise do `MainPresenter` (separatrizes, correlação, detector). |
| `test_main_presenter_geradores.py` | Testa os fluxos de geração/remoção de dados sintéticos do `MainPresenter`. |
