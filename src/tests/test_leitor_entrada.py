from pathlib import Path
from unittest.mock import patch

import pandas as pd
import pytest

from interface.utils.leitor_entrada import define_data_frame, ler_arquivo


@patch("interface.utils.leitor_entrada.define_data_frame")
def test_ler_arquivo_delega_para_define_data_frame(mock_define):
    """CAMINHO FELIZ: ler_arquivo converte o caminho em Path e devolve o DataFrame como está."""
    df_esperado = pd.DataFrame({"nome": ["Alice", "Bob"], "idade": [25, 30]})
    mock_define.return_value = df_esperado

    resultado = ler_arquivo("arquivo_ficticio.csv")

    mock_define.assert_called_once_with(Path("arquivo_ficticio.csv"))
    pd.testing.assert_frame_equal(resultado, df_esperado)


@patch("interface.utils.leitor_entrada.define_data_frame")
def test_ler_arquivo_aceita_caminho_como_pathlib(mock_define):
    """BORDA: Verifica se a função lida bem recebendo um objeto Path ao invés de string."""
    mock_define.return_value = pd.DataFrame({"col": [1]})

    caminho_path = Path("ficticio.json")
    ler_arquivo(caminho_path)

    mock_define.assert_called_once_with(caminho_path)


@patch("pandas.read_json")
@patch("pandas.read_excel")
@patch("pandas.read_csv")
def test_define_data_frame_roteamento_extensoes_simples(mock_csv, mock_excel, mock_json):
    """CAMINHO FELIZ: Garante que cada extensão simples chama a função certa do Pandas."""

    define_data_frame(Path("fake.csv"))
    mock_csv.assert_called_once_with(Path("fake.csv"))

    define_data_frame(Path("fake.xlsx"))
    mock_excel.assert_called_once_with(Path("fake.xlsx"))

    define_data_frame(Path("fake.json"))
    mock_json.assert_called_once_with(Path("fake.json"))


@patch("pandas.read_csv")
def test_define_data_frame_roteamento_lambdas_tsv_txt(mock_csv):
    """CAMINHO FELIZ: Verifica as extensões que exigem parâmetros customizados."""

    define_data_frame(Path("fake.tsv"))
    mock_csv.assert_called_with(Path("fake.tsv"), sep="\t")

    define_data_frame(Path("fake.txt"))
    mock_csv.assert_called_with(Path("fake.txt"), sep=None, engine="python")


@patch("pandas.read_csv")
def test_define_data_frame_extensao_maiuscula(mock_csv):
    """BORDA: O usuário manda .CSV em vez de .csv."""

    caminho_estranho = Path("ARQUIVO.CSV")
    define_data_frame(caminho_estranho)

    mock_csv.assert_called_once_with(caminho_estranho)


def test_define_data_frame_extensao_nao_suportada():
    """CAMINHO INFELIZ: Extensão inválida (ex: .pdf) deve lançar ValueError."""

    with pytest.raises(ValueError, match="extensão não suportada"):
        define_data_frame(Path("documento.pdf"))


def test_define_data_frame_arquivo_sem_extensao():
    """CAMINHO INFELIZ: Arquivo sem nenhuma extensão deve quebrar controladamente."""

    with pytest.raises(ValueError, match="extensão não suportada"):
        define_data_frame(Path("arquivo_secreto"))
