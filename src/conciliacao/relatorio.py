"""Saída da conciliação: resumo em texto, Excel e CSV."""

from __future__ import annotations

from io import BytesIO
from pathlib import Path

import pandas as pd

from .core import Resultado

ROTULOS_RESUMO = {
    "linhas_vendas": "Linhas no relatório de vendas",
    "linhas_sistema": "Linhas no sistema",
    "total_vendas": "Total do relatório de vendas",
    "total_sistema": "Total do sistema",
    "diferenca_total": "Diferença total (sistema - vendas)",
    "diferenca_explicada": "Diferença explicada pelas divergências",
    "residuo_abaixo_da_tolerancia": "Resíduo abaixo da tolerância",
    "quantidade_divergencias": "Quantidade de divergências",
}


def moeda(valor: float) -> str:
    """1234.5 -> 'R$ 1.234,50'."""
    texto = f"{abs(valor):,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return f"-R$ {texto}" if valor < 0 else f"R$ {texto}"


def resumo_em_texto(resultado: Resultado) -> str:
    r = resultado.resumo
    linhas = [
        "Conciliação: relatório de vendas x sistema",
        f"  Linhas:     {r['linhas_vendas']} nas vendas, {r['linhas_sistema']} no sistema",
        f"  Totais:     vendas {moeda(r['total_vendas'])} | sistema {moeda(r['total_sistema'])}",
        f"  Diferença:  {moeda(r['diferenca_total'])}",
    ]
    if resultado.conciliado:
        linhas.append("  Tudo conciliado: nenhuma divergência encontrada.")
        return "\n".join(linhas)

    linhas.append(f"  Divergências: {r['quantidade_divergencias']}")
    for tipo, dados in sorted(r["por_tipo"].items()):
        linhas.append(f"    {tipo:<22} {dados['quantidade']:>3}  impacto {moeda(dados['impacto'])}")
    linhas.append(
        f"  Explicado:  {moeda(r['diferenca_explicada'])} "
        f"(resíduo {moeda(r['residuo_abaixo_da_tolerancia'])})"
    )
    return "\n".join(linhas)


def tabela_resumo(resultado: Resultado) -> pd.DataFrame:
    r = resultado.resumo
    linhas = [(rotulo, r[chave]) for chave, rotulo in ROTULOS_RESUMO.items()]
    for tipo, dados in sorted(r["por_tipo"].items()):
        linhas.append((f"{tipo} (quantidade)", dados["quantidade"]))
        linhas.append((f"{tipo} (impacto)", dados["impacto"]))
    return pd.DataFrame(linhas, columns=["indicador", "valor"])


def gerar_excel(resultado: Resultado) -> bytes:
    """Monta o relatório em Excel, com uma aba de resumo e outra de divergências."""
    buffer = BytesIO()
    with pd.ExcelWriter(buffer, engine="openpyxl") as planilha:
        tabela_resumo(resultado).to_excel(planilha, sheet_name="Resumo", index=False)
        resultado.divergencias.to_excel(planilha, sheet_name="Divergencias", index=False)
        for aba in planilha.sheets.values():
            for coluna in aba.columns:
                largura = max(len(str(c.value or "")) for c in coluna)
                aba.column_dimensions[coluna[0].column_letter].width = min(largura + 2, 60)
    return buffer.getvalue()


def salvar(resultado: Resultado, caminho: str | Path) -> Path:
    caminho = Path(caminho)
    caminho.parent.mkdir(parents=True, exist_ok=True)
    if caminho.suffix.lower() == ".xlsx":
        caminho.write_bytes(gerar_excel(resultado))
    elif caminho.suffix.lower() == ".csv":
        # Ponto e vírgula e vírgula decimal abrem direto no Excel em português.
        resultado.divergencias.to_csv(
            caminho, index=False, sep=";", decimal=",", encoding="utf-8-sig"
        )
    else:
        raise ValueError("Salve o relatório como .xlsx ou .csv.")
    return caminho
