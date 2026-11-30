# Calculadora Estatística

Aplicação desktop (Tkinter) para carregar uma base de dados (CSV, XLSX, JSON, TSV ou TXT), classificar automaticamente o tipo de cada coluna e calcular estatística descritiva, separatrizes, correlação/regressão, geração de dados sintéticos, detecção de dados artificiais e gráficos — tudo isso culminando em um relatório exportável em `.txt` e `.pdf`.

O projeto é organizado em camadas:

- **`src/interface`** — a view (Tkinter) e o presenter que orquestra as chamadas aos serviços (padrão MVP).
- **`src/services`** — a lógica de cálculo pura (estatística, correlação, separatrizes, distribuição, geração de dados, detecção de dados artificiais, gráficos e relatório em PDF).
- **`src/tests`** — testes unitários (pytest) de cada serviço/presenter.

## Como o sistema funciona (visão geral do fluxo)

1. **Entrada de dados**: o usuário seleciona ou arrasta um arquivo. O arquivo é lido (`leitor_entrada.py`) e passa por uma limpeza automática (`funcoes_limpeza.py`):
   - remove linhas duplicadas;
   - preenche valores faltantes (mediana para colunas numéricas, moda para categóricas);
   - trata outliers por IQR (1,5×IQR), limitando (*clip*) os valores fora da faixa.
2. **Classificação de variáveis**: cada coluna é classificada automaticamente (`variable_type_service.py`) em um destes tipos:
   - **Binária** — exatamente 2 valores distintos;
   - **Quantitativa Contínua** — numérica de ponto flutuante;
   - **Quantitativa Discreta** — numérica inteira;
   - **Qualitativa Nominal** — texto sem ordem;
   - **Qualitativa Ordinal** — definida manualmente pelo usuário na aba "Perguntas" (categorias com ordem, mas sem distância numérica definida, ex.: Baixa < Média < Alta).
3. **Perguntas dinâmicas**: antes de calcular, o sistema pergunta se existem colunas ordinais e, se sim, pede os nomes e a ordem das categorias de cada uma (necessário para calcular mediana/moda/separatrizes de dados ordinais textuais).
4. **Cálculo e exibição**: com as colunas classificadas, o sistema calcula estatísticas, gera gráficos automaticamente para cada coluna e libera as demais abas (Separatrizes, Correlação, Geradores, Detector).
5. **Relatório**: a qualquer momento, o conteúdo do painel "Resultado" pode ser salvo — o sistema anexa a metodologia (fórmulas/lógica) de cada análise realizada na sessão, uma declaração fixa de como a IA foi usada no desenvolvimento da calculadora e gera tanto um `.txt` quanto um `.pdf` (com os gráficos embutidos).

## Tecnologias utilizadas

- **Python 3** + **Tkinter** (`tkinterdnd2` para arrastar e soltar arquivos) — interface gráfica.
- **pandas** / **numpy** — leitura, limpeza e manipulação dos dados.
- **matplotlib** — geração dos gráficos.
- **openpyxl** — leitura de arquivos `.xlsx`.
- **pytest** — testes automatizados.

Toda a matemática estatística (média, variância, assimetria, curtose, separatrizes, correlação de Pearson, regressão linear, ajuste de distribuição Normal/Binomial, heurísticas de detecção) é implementada manualmente nos serviços em `src/services`, sem depender de bibliotecas estatísticas de alto nível — por isso o relatório consegue exibir a fórmula/lógica e até o código-fonte de cada cálculo usado.

## Como executar

### Pré-requisitos

- Python 3.11+ instalado.
- Dependências do `requirements.txt`.

### Instalação

```powershell
# (opcional, mas recomendado) crie e ative um ambiente virtual
python -m venv .venv
.venv\Scripts\activate

# instale as dependências
pip install -r requirements.txt
```

### Rodando a aplicação

A partir da raiz do projeto:

```powershell
python src/main.py
```

> O ponto de entrada fica em `src/main.py`. Os módulos internos usam imports como `from interface...` e `from services...` (sem prefixo `src.`), então rode sempre apontando para `src/main.py` — o próprio Python já inclui a pasta do script (`src`) no caminho de busca de módulos.

A janela "Calculadora Estatística" abrirá com 7 abas à esquerda e o painel de "Resultado" à direita.

### Arquivo de teste

A pasta `src/entradas/` tem arquivos de exemplo para testar a aplicação, incluindo `dados_teste_ordinal.csv` (e sua versão `dados_teste_ordinal.xlsx`), que contém:

- `Idade` (discreta), `Altura (m)` e `Peso (kg)` (contínuas), `Faz Faculdade` (binária), `Cor Preferida` (nominal);
- `Escolaridade` (Fundamental/Médio/Superior) e `Satisfacao` (Baixa/Média/Alta) — duas colunas **ordinais**, para exercitar o fluxo da aba "Perguntas".

Ao processar esse arquivo, responda "Sim" para a pergunta sobre colunas ordinais, informe `Escolaridade, Satisfacao` como nomes e, na ordem das categorias, digite `Fundamental, Médio, Superior` e `Baixa, Média, Alta`, respectivamente.

### Rodando os testes

```powershell
pytest
```

(O `pytest.ini` já configura `pythonpath = src`, então os testes encontram os módulos automaticamente.)

## Passo a passo de uso de cada aba

A interface é dividida em um **Notebook** (abas) à esquerda e um painel de **Resultado** fixo à direita, que concentra o texto gerado pelas análises e permite salvar o relatório final.

### 1. Entrada por Arquivo

Ponto de partida obrigatório — as demais abas ficam desabilitadas até um arquivo ser processado.

1. Arraste um arquivo (`.csv`, `.xlsx`, `.txt`, `.json`, `.tsv`) para a área indicada, **ou** clique em "Buscar no Computador" e selecione o arquivo.
2. Clique em **"Processar Arquivo"**.
3. O sistema lê o arquivo, aplica a limpeza automática (duplicados, nulos, outliers) e abre automaticamente a aba **Perguntas**.

### 2. Perguntas

Aba dinâmica que aparece sozinha após processar o arquivo (não precisa ser clicada manualmente).

1. Responda **"Sim"** ou **"Não"** para "Existe alguma coluna com dados Ordinais?".
2. Se **"Sim"**: informe os nomes exatos das colunas ordinais separados por vírgula (ex.: `Escolaridade, Satisfacao`) e confirme.
3. Para cada coluna ordinal informada, digite a ordem das categorias da menor para a maior, separada por vírgula (ex.: `Baixa, Média, Alta`). Deixe em branco se a coluna já vier codificada em números.
4. Ao finalizar, o sistema classifica todas as colunas, calcula as estatísticas de cada uma, gera os gráficos automáticos e exibe tudo no painel de **Resultado**, liberando as abas Separatrizes, Correlação, Geradores e Detector.

O resultado exibido por coluna inclui (conforme o tipo da variável):

- Tendência central (média, mediana, moda), dispersão (variância, desvio padrão, amplitude, IQR, coeficiente de variação) e forma da distribuição (assimetria, curtose) — para variáveis quantitativas;
- Mediana e moda — para variáveis ordinais;
- Apenas moda — para nominais/binárias sem codificação numérica;
- Separatrizes (quartis e decis) quando aplicável;
- Sugestão de distribuição ajustada (Normal ou Binomial), com fórmula e erro médio de aderência;
- Tabela de distribuição de frequência (absoluta, relativa, acumulada);
- Um resumo do relatório de limpeza (duplicados removidos, nulos tratados, outliers ajustados).

### 3. Geradores

Permite criar dados sintéticos a partir de uma coluna já existente (útil para simular um aumento de amostra). Possui duas seções independentes:

**Gerador Univariado**

1. Escolha a **Coluna de origem**.
2. Escolha o **Modo**:
   - *Preservar estatísticas (paramétrico)* — gera dados de uma Normal com a mesma média/desvio da coluna original;
   - *Preservar estatísticas (bootstrap+ruído)* — reamostra os valores originais e adiciona um pequeno ruído;
   - *Novos parâmetros* — você informa a média/desvio que a coluna **combinada** (original + novos) deve atingir, e o sistema calcula os valores novos necessários para isso.
3. Informe **N** (quantidade de valores a gerar, máx. 100.000).
4. Clique em **"Gerar"**. Os dados são somados à coluna de origem (nunca criam uma coluna nova) e um histograma é gerado automaticamente na aba Gráficos.
5. Se a meta pedida for muito distante da dispersão original, o sistema pede confirmação antes de continuar.
6. Use **"Remover dados gerados"** para desfazer e restaurar a coluna original.

**Gerador Bivariado**

1. Escolha as colunas **X** e **Y**.
2. Escolha o **Modo**:
   - *Preservar correlação original* — gera pares novos mantendo média/desvio/correlação observados em X e Y;
   - *Novos parâmetros* — informe média X, desvio X, média Y, desvio Y e a correlação alvo (entre -1 e 1) desejados para as colunas combinadas.
3. Informe **N** (quantidade de pares a gerar).
4. Clique em **"Gerar"**. Os pares são adicionados a X e Y e um gráfico de dispersão é gerado.
5. Use **"Remover dados gerados"** para desfazer.

### 4. Separatrizes

Consulta em qual quartil, decil ou percentil um valor específico se encaixa.

1. Escolha a **Coluna** numérica.
2. Escolha o **Tipo** (Quartil, Decil ou Percentil).
3. Informe o **Valor** a consultar.
4. Clique em **"Consultar Região"** para ver em qual faixa o valor está (ex.: "está entre Q2 e Q3").

### 5. Correlação

Calcula a correlação de Pearson e a regressão linear entre duas colunas numéricas, e permite prever valores.

1. Escolha a **Coluna X** e a **Coluna Y**.
2. Clique em **"Calcular Correlação"** para ver o coeficiente de correlação (r), o coeficiente de determinação (R²), a equação da reta e um gráfico de dispersão com a reta ajustada (na aba Gráficos).
3. Opcionalmente, informe um valor de X em **"Prever Y a partir de X"** e clique em **"Prever"** para estimar o Y correspondente pela reta de regressão.

### 6. Detector

Analisa indícios de que os dados de uma coluna possam ser artificiais/fabricados, usando um conjunto de heurísticas (Lei de Benford, uniformidade do último dígito, proporção de valores redondos, assimetria/curtose próximas de zero, baixa cardinalidade e correlação batendo em valor "redondo").

1. Escolha a **Coluna** a analisar.
2. Opcionalmente, escolha uma **2ª coluna** para também checar se a correlação entre as duas bate exatamente em um valor "redondo" (indício de dado fabricado).
3. Clique em:
   - **"Detectar"** — analisa só a coluna selecionada;
   - **"Detectar todas as colunas"** — roda um resumo para todas as colunas numéricas de uma vez;
   - **"Testar dados gerados (univariado/bivariado)"** — roda a mesma análise sobre os dados sintéticos criados na aba Geradores (útil para comparar dados reais vs. gerados).
4. O resultado mostra, para cada heurística, se ficou `[SUSPEITO]` ou `[OK]`, o valor medido, o critério de referência e uma explicação, seguido de um veredito final.

### 7. Gráficos

Galeria de todos os gráficos gerados durante a sessão (histogramas/barras por coluna, dispersões de correlação, dados gerados etc.).

1. Use o combo **"Gráfico"** para escolher qual imagem visualizar.
2. Clique em **"Abrir pasta de gráficos"** para abrir no explorador de arquivos a pasta onde as imagens `.png` foram salvas (`graficos_gerados/`, criada automaticamente na raiz do projeto).

### Painel de Resultado e relatório final

Fixo à direita, mostra o texto da última análise relevante (classificação/estatísticas das colunas, após processar o arquivo).

1. Clique em **"Salvar relatório"**.
2. Uma janela perguntará como a IA foi usada no **desenvolvimento** desta calculadora (texto pré-preenchido e editável) — não é sobre o uso da ferramenta, mas sobre como ela foi construída.
3. Escolha onde salvar. O sistema grava:
   - um arquivo `.txt` com: título/data, o resultado atual, uma **prévia da base de dados** (original e, se algum gerador foi usado, também a versão com os dados sintéticos), a seção de **metodologia** de cada análise realizada na sessão (agora com uma explicação em linguagem simples do que é cada conceito — ex.: o que é um quartil, o que é "distribuição ajustada" — além da fórmula/lógica e do código-fonte), a seção de uso de IA e a lista de gráficos gerados;
   - um arquivo `.pdf` visualmente equivalente, mas com capa, seções destacadas, tabelas de prévia da base com estilo próprio e os gráficos da sessão embutidos como imagens.
