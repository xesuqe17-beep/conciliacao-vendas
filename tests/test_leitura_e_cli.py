from pathlib import Path

import pandas as pd
import pytest

from conciliacao import conciliar, ler_planilha
from conciliacao.cli import main
from conciliacao.leitura import normalizar_nome
from conciliacao.relatorio import moeda

EXEMPLO = Path(__file__).resolve().parent.parent / "dados" / "exemplo"


def test_normaliza_nome_das_colunas():
    assert normalizar_nome(" ID Venda ") == "id_venda"
    assert normalizar_nome("Responsável") == "responsavel"


def test_le_csv_com_ponto_e_virgula(tmp_path):
    arquivo = tmp_path / "vendas.csv"
    arquivo.write_text("ID Venda;Valor\nV1;1.234,50\n", encoding="utf-8")
    df = ler_planilha(arquivo)
    assert list(df.columns) == ["id_venda", "valor"]
    assert df.loc[0, "valor"] == "1.234,50"


def test_le_xlsx(tmp_path):
    arquivo = tmp_path / "sistema.xlsx"
    pd.DataFrame({"id_venda": ["V1"], "valor": [10.5]}).to_excel(arquivo, index=False)
    assert ler_planilha(arquivo).loc[0, "id_venda"] == "V1"


def test_recusa_formato_desconhecido(tmp_path):
    with pytest.raises(ValueError, match="Formato"):
        ler_planilha(tmp_path / "dados.pdf")


def test_formata_moeda():
    assert moeda(1234.5) == "R$ 1.234,50"
    assert moeda(-20) == "-R$ 20,00"


def test_dados_de_exemplo_encontram_os_erros_plantados():
    resultado = conciliar(ler_planilha(EXEMPLO / "vendas.csv"), ler_planilha(EXEMPLO / "sistema.csv"))
    contagem = resultado.divergencias["tipo"].value_counts().to_dict()
    assert contagem == {
        "FALTA_NO_SISTEMA": 4,
        "VALOR_DIFERENTE": 4,
        "DUPLICADO_NO_SISTEMA": 3,
        "FALTA_NAS_VENDAS": 2,
        "DUPLICADO_NAS_VENDAS": 1,
    }
    assert resultado.resumo["residuo_abaixo_da_tolerancia"] == 0


def test_linha_de_comando_gera_relatorio(tmp_path, capsys):
    saida = tmp_path / "relatorio.xlsx"
    codigo = main([str(EXEMPLO / "vendas.csv"), str(EXEMPLO / "sistema.csv"), "--saida", str(saida)])
    assert codigo == 0
    assert "Divergências: 14" in capsys.readouterr().out
    abas = pd.read_excel(saida, sheet_name=None)
    assert set(abas) == {"Resumo", "Divergencias"}
    assert len(abas["Divergencias"]) == 14


def test_linha_de_comando_avisa_erro_sem_travar(tmp_path, capsys):
    vazio = tmp_path / "vazio.csv"
    vazio.write_text("pedido;total\nV1;10\n", encoding="utf-8")
    assert main([str(vazio), str(vazio)]) == 2
    assert "Erro" in capsys.readouterr().err
