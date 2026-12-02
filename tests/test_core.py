import pandas as pd
import pytest

from conciliacao import conciliar, para_numero


def tabela(*linhas, **extras):
    df = pd.DataFrame(linhas, columns=["id_venda", "valor"])
    for coluna, valores in extras.items():
        df[coluna] = valores
    return df


def tipos(resultado):
    return sorted(zip(resultado.divergencias["chave"], resultado.divergencias["tipo"]))


def test_tudo_igual_fica_conciliado():
    vendas = tabela(("V1", 100), ("V2", 250.5))
    resultado = conciliar(vendas, vendas.copy())
    assert resultado.conciliado
    assert resultado.resumo["diferenca_total"] == 0


def test_venda_que_nao_chegou_no_sistema():
    resultado = conciliar(tabela(("V1", 100), ("V2", 200)), tabela(("V1", 100)))
    assert tipos(resultado) == [("V2", "FALTA_NO_SISTEMA")]
    assert resultado.divergencias.loc[0, "impacto"] == -200


def test_lancamento_sem_venda():
    resultado = conciliar(tabela(("V1", 100)), tabela(("V1", 100), ("V9", 75)))
    assert tipos(resultado) == [("V9", "FALTA_NAS_VENDAS")]
    assert resultado.divergencias.loc[0, "impacto"] == 75


def test_duplicidade_no_sistema():
    resultado = conciliar(tabela(("V1", 100)), tabela(("V1", 100), ("V1", 100)))
    assert tipos(resultado) == [("V1", "DUPLICADO_NO_SISTEMA")]
    assert resultado.divergencias.loc[0, "impacto"] == 100
    assert resultado.divergencias.loc[0, "qtd_sistema"] == 2


def test_duplicidade_nas_vendas():
    resultado = conciliar(tabela(("V1", 80), ("V1", 80)), tabela(("V1", 80)))
    assert tipos(resultado) == [("V1", "DUPLICADO_NAS_VENDAS")]
    assert resultado.divergencias.loc[0, "impacto"] == -80


def test_valor_diferente_com_pista_de_inversao_de_digitos():
    resultado = conciliar(tabela(("V1", 1254)), tabela(("V1", 1524)))
    linha = resultado.divergencias.loc[0]
    assert linha["tipo"] == "VALOR_DIFERENTE"
    assert linha["diferenca"] == 270
    assert "inversão de dígitos" in linha["pista"]


def test_valor_zerado_no_sistema_sugere_cancelamento():
    resultado = conciliar(tabela(("V1", 980)), tabela(("V1", 0)))
    assert "cancelamento" in resultado.divergencias.loc[0, "pista"]


def test_diferenca_dentro_da_tolerancia_nao_e_divergencia():
    resultado = conciliar(tabela(("V1", 100.00)), tabela(("V1", 100.01)), tolerancia=0.01)
    assert resultado.conciliado
    assert resultado.resumo["residuo_abaixo_da_tolerancia"] == 0.01


def test_mesma_venda_pode_ter_duas_divergencias():
    resultado = conciliar(tabela(("V1", 100)), tabela(("V1", 120), ("V1", 120)))
    assert tipos(resultado) == [("V1", "DUPLICADO_NO_SISTEMA"), ("V1", "VALOR_DIFERENTE")]


def test_soma_das_divergencias_explica_a_diferenca_total():
    vendas = tabela(("V1", 100), ("V2", 200), ("V3", 300), ("V3", 300), ("V4", 50))
    sistema = tabela(("V1", 100), ("V1", 100), ("V3", 330), ("V4", 50), ("V5", 40))
    resumo = conciliar(vendas, sistema).resumo
    assert resumo["diferenca_total"] == resumo["diferenca_explicada"]
    assert resumo["residuo_abaixo_da_tolerancia"] == 0


def test_chave_ignora_espacos_e_maiusculas():
    resultado = conciliar(tabela((" v1 ", 100)), tabela(("V1", 100)))
    assert resultado.conciliado


def test_divergencias_maiores_aparecem_primeiro():
    vendas = tabela(("V1", 100), ("V2", 5000))
    resultado = conciliar(vendas, tabela(("V1", 90)))
    assert list(resultado.divergencias["chave"]) == ["V2", "V1"]


def test_leva_colunas_extras_para_o_relatorio():
    vendas = tabela(("V1", 100), responsavel=["Ana"])
    resultado = conciliar(vendas, tabela(("V1", 90)))
    assert resultado.divergencias.loc[0, "responsavel"] == "Ana"


def test_erro_claro_quando_falta_coluna():
    with pytest.raises(ValueError, match="coluna"):
        conciliar(pd.DataFrame({"pedido": ["V1"], "valor": [1]}), tabela(("V1", 1)))


def test_erro_aponta_a_linha_com_valor_invalido():
    with pytest.raises(ValueError, match="linha 3"):
        conciliar(tabela(("V1", "10"), ("V2", "abc")), tabela(("V1", 10)))


@pytest.mark.parametrize(
    "entrada, esperado",
    [
        (1234.5, 1234.5),
        ("1234.50", 1234.5),
        ("1.234,50", 1234.5),
        ("R$ 1.234,50", 1234.5),
        ("-10,00", -10.0),
        ("0", 0.0),
    ],
)
def test_para_numero(entrada, esperado):
    assert para_numero(entrada) == esperado


@pytest.mark.parametrize("entrada", ["", "abc", None, float("nan"), True])
def test_para_numero_recusa_valores_invalidos(entrada):
    with pytest.raises(ValueError):
        para_numero(entrada)
