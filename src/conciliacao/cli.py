"""Uso pela linha de comando:

    conciliar dados/exemplo/vendas.csv dados/exemplo/sistema.csv --saida relatorio.xlsx
"""

from __future__ import annotations

import argparse
import sys

from .core import conciliar
from .leitura import ler_planilha
from .relatorio import resumo_em_texto, salvar


def criar_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="conciliar",
        description="Compara o relatório de vendas com o sistema e aponta as divergências.",
    )
    parser.add_argument("vendas", help="planilha do relatório de vendas (.csv ou .xlsx)")
    parser.add_argument("sistema", help="planilha exportada do sistema (.csv ou .xlsx)")
    parser.add_argument("--chave", default="id_venda", help="coluna que identifica a venda")
    parser.add_argument("--valor", default="valor", help="coluna com o valor da venda")
    parser.add_argument(
        "--tolerancia", type=float, default=0.01, help="diferença ignorada, em reais (padrão 0,01)"
    )
    parser.add_argument("--saida", help="onde salvar o relatório (.xlsx ou .csv)")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = criar_parser().parse_args(argv)
    try:
        vendas = ler_planilha(args.vendas)
        sistema = ler_planilha(args.sistema)
        resultado = conciliar(
            vendas, sistema, chave=args.chave, valor=args.valor, tolerancia=args.tolerancia
        )
    except (OSError, ValueError) as erro:
        print(f"Erro: {erro}", file=sys.stderr)
        return 2

    print(resumo_em_texto(resultado))
    if args.saida:
        caminho = salvar(resultado, args.saida)
        print(f"\nRelatório salvo em {caminho}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
