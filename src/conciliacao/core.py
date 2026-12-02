"""Regras da conciliação entre o relatório de vendas e o sistema financeiro.

A ideia é a mesma de uma conciliação feita no Excel com PROCV/PROCX:
1. confere os totais dos dois lados;
2. cruza as linhas pela chave (o número da venda);
3. classifica cada diferença: falta, duplicidade ou valor diferente;
4. prova que a soma das divergências explica a diferença total.
"""

from __future__ import annotations

from dataclasses import dataclass

import pandas as pd

DESCRICOES = {
    "FALTA_NO_SISTEMA": "Venda do relatório que não aparece no sistema",
    "FALTA_NAS_VENDAS": "Lançamento do sistema que não aparece no relatório de vendas",
    "DUPLICADO_NO_SISTEMA": "Venda lançada mais de uma vez no sistema",
    "DUPLICADO_NAS_VENDAS": "Venda repetida no relatório de vendas",
    "VALOR_DIFERENTE": "Venda presente nos dois lados com valores diferentes",
}

COLUNAS_SAIDA = [
    "chave",
    "tipo",
    "descricao",
    "valor_vendas",
    "valor_sistema",
    "diferenca",
    "impacto",
    "qtd_vendas",
    "qtd_sistema",
    "pista",
]


@dataclass
class Resultado:
    """O que a conciliação devolve: a lista de divergências e um resumo com os totais."""

    divergencias: pd.DataFrame
    resumo: dict

    @property
    def conciliado(self) -> bool:
        return self.divergencias.empty


def para_numero(valor) -> float:
    """Converte um valor monetário em número.

    Aceita os formatos que aparecem em exportações reais:
    1234.5, "1234.50", "1.234,50" e "R$ 1.234,50".
    """
    if isinstance(valor, bool):
        raise ValueError(f"valor inválido: {valor!r}")
    if isinstance(valor, (int, float)):
        if pd.isna(valor):
            raise ValueError("valor vazio")
        return float(valor)

    texto = str(valor).strip().replace("R$", "").replace(" ", "").replace(" ", "")
    if not texto or texto.lower() == "nan":
        raise ValueError("valor vazio")
    if "," in texto:
        # Formato brasileiro: ponto separa milhar e vírgula separa centavos.
        texto = texto.replace(".", "").replace(",", ".")
    try:
        return float(texto)
    except ValueError:
        raise ValueError(f"valor inválido: {valor!r}") from None


def conciliar(
    vendas: pd.DataFrame,
    sistema: pd.DataFrame,
    chave: str = "id_venda",
    valor: str = "valor",
    tolerancia: float = 0.01,
) -> Resultado:
    """Compara o relatório de vendas com o sistema e devolve as divergências.

    `impacto` mostra quanto cada divergência pesa na diferença total
    (sistema menos vendas). Somando os impactos, a diferença total fecha.
    """
    _validar_colunas(vendas, [chave, valor], "relatório de vendas")
    _validar_colunas(sistema, [chave, valor], "sistema")

    v = _preparar(vendas, chave, valor, "relatório de vendas")
    s = _preparar(sistema, chave, valor, "sistema")

    cruzado = _agrupar(v).add_suffix("_v").join(_agrupar(s).add_suffix("_s"), how="outer")
    info = _informacoes_extras(v, s, chave, valor)

    linhas = []
    for chave_venda, linha in cruzado.iterrows():
        linhas.extend(_classificar(chave_venda, linha, tolerancia))

    divergencias = pd.DataFrame(linhas, columns=COLUNAS_SAIDA)
    if not divergencias.empty:
        divergencias = divergencias.join(info, on="chave")
        divergencias = (
            divergencias.assign(_ordem=divergencias["impacto"].abs())
            .sort_values(["_ordem", "chave"], ascending=[False, True])
            .drop(columns="_ordem")
            .reset_index(drop=True)
        )

    return Resultado(divergencias=divergencias, resumo=_resumir(v, s, divergencias))


def _validar_colunas(df: pd.DataFrame, colunas: list[str], nome: str) -> None:
    faltando = [c for c in colunas if c not in df.columns]
    if faltando:
        disponiveis = ", ".join(map(str, df.columns)) or "nenhuma"
        raise ValueError(
            f"O {nome} não tem a(s) coluna(s) {', '.join(faltando)}. "
            f"Colunas encontradas: {disponiveis}."
        )


def _preparar(df: pd.DataFrame, chave: str, valor: str, nome: str) -> pd.DataFrame:
    """Padroniza a chave e converte o valor; aponta as linhas que não dá para ler."""
    df = df.copy()
    df["_chave"] = df[chave].fillna("").astype(str).str.strip().str.upper()
    df = df[df["_chave"].ne("")]  # linhas em branco no fim da planilha

    numeros, invalidas = [], []
    for indice, bruto in df[valor].items():
        try:
            numeros.append(para_numero(bruto))
        except ValueError:
            numeros.append(None)
            invalidas.append(f"linha {indice + 2} ({bruto!r})")
    if invalidas:
        raise ValueError(f"Valores que não consegui ler no {nome}: {'; '.join(invalidas[:10])}.")

    df["_valor"] = [round(n, 2) for n in numeros]
    return df


def _agrupar(df: pd.DataFrame) -> pd.DataFrame:
    """Uma linha por chave: quantas vezes aparece, o primeiro valor e o excesso repetido."""
    grupos = df.groupby("_chave", sort=False)["_valor"]
    primeiro = grupos.first()
    return pd.DataFrame(
        {"qtd": grupos.size(), "primeiro": primeiro, "excesso": grupos.sum() - primeiro}
    )


def _classificar(chave_venda: str, linha: pd.Series, tolerancia: float) -> list[dict]:
    qtd_v = 0 if pd.isna(linha["qtd_v"]) else int(linha["qtd_v"])
    qtd_s = 0 if pd.isna(linha["qtd_s"]) else int(linha["qtd_s"])
    valor_v = None if qtd_v == 0 else round(float(linha["primeiro_v"]), 2)
    valor_s = None if qtd_s == 0 else round(float(linha["primeiro_s"]), 2)

    def divergencia(tipo: str, impacto: float, pista: str = "") -> dict:
        diferenca = None
        if valor_v is not None and valor_s is not None:
            diferenca = round(valor_s - valor_v, 2)
        return {
            "chave": chave_venda,
            "tipo": tipo,
            "descricao": DESCRICOES[tipo],
            "valor_vendas": valor_v,
            "valor_sistema": valor_s,
            "diferenca": diferenca,
            "impacto": round(impacto, 2),
            "qtd_vendas": qtd_v,
            "qtd_sistema": qtd_s,
            "pista": pista,
        }

    achados = []
    if qtd_s == 0:
        achados.append(divergencia("FALTA_NO_SISTEMA", -valor_v))
    elif qtd_v == 0:
        achados.append(divergencia("FALTA_NAS_VENDAS", valor_s))
    else:
        # Arredonda antes de comparar: 100,01 - 100,00 dá 0,0100000001 em ponto flutuante.
        diferenca = round(valor_s - valor_v, 2)
        if abs(diferenca) > tolerancia:
            achados.append(divergencia("VALOR_DIFERENTE", diferenca, _pista_valor(diferenca, valor_s)))

    if qtd_v > 1:
        achados.append(
            divergencia("DUPLICADO_NAS_VENDAS", -float(linha["excesso_v"]), _pista_duplicado(qtd_v))
        )
    if qtd_s > 1:
        achados.append(
            divergencia("DUPLICADO_NO_SISTEMA", float(linha["excesso_s"]), _pista_duplicado(qtd_s))
        )
    return achados


def _pista_valor(diferenca: float, valor_sistema: float) -> str:
    """Sugere a causa mais comum de cada tipo de diferença de valor."""
    centavos = round(abs(diferenca) * 100)
    if valor_sistema == 0:
        return "Valor zerado no sistema: pode ser cancelamento ou estorno."
    if centavos < 100:
        return "Diferença de centavos: possível arredondamento ou taxa."
    if centavos % 9 == 0:
        return "Diferença múltipla de 9: possível inversão de dígitos na digitação."
    return ""


def _pista_duplicado(quantidade: int) -> str:
    return f"Aparece {quantidade} vezes."


def _informacoes_extras(
    v: pd.DataFrame, s: pd.DataFrame, chave: str, valor: str
) -> pd.DataFrame:
    """Leva para o relatório as outras colunas (cliente, responsável...) de cada venda."""
    internas = {chave, valor, "_chave", "_valor"}

    def primeira_ocorrencia(df: pd.DataFrame) -> pd.DataFrame:
        colunas = [c for c in df.columns if c not in internas]
        return df.drop_duplicates("_chave").set_index("_chave")[colunas]

    info = primeira_ocorrencia(v).combine_first(primeira_ocorrencia(s))
    return info.drop(columns=[c for c in COLUNAS_SAIDA if c in info.columns])


def _resumir(v: pd.DataFrame, s: pd.DataFrame, divergencias: pd.DataFrame) -> dict:
    total_vendas = round(float(v["_valor"].sum()), 2)
    total_sistema = round(float(s["_valor"].sum()), 2)
    diferenca_total = round(total_sistema - total_vendas, 2)
    explicada = round(float(divergencias["impacto"].sum()), 2) if not divergencias.empty else 0.0

    por_tipo = {}
    if not divergencias.empty:
        agrupado = divergencias.groupby("tipo")["impacto"].agg(["count", "sum"])
        por_tipo = {
            tipo: {"quantidade": int(l["count"]), "impacto": round(float(l["sum"]), 2)}
            for tipo, l in agrupado.iterrows()
        }

    return {
        "linhas_vendas": int(len(v)),
        "linhas_sistema": int(len(s)),
        "total_vendas": total_vendas,
        "total_sistema": total_sistema,
        "diferenca_total": diferenca_total,
        "diferenca_explicada": explicada,
        # O que sobra são diferenças menores que a tolerância (centavos).
        "residuo_abaixo_da_tolerancia": round(diferenca_total - explicada, 2),
        "quantidade_divergencias": int(len(divergencias)),
        "por_tipo": por_tipo,
    }
