"""Conciliação entre o relatório de vendas e o sistema financeiro."""

from .core import DESCRICOES, Resultado, conciliar, para_numero
from .leitura import ler_planilha
from .relatorio import gerar_excel, resumo_em_texto, salvar

__all__ = [
    "DESCRICOES",
    "Resultado",
    "conciliar",
    "gerar_excel",
    "ler_planilha",
    "para_numero",
    "resumo_em_texto",
    "salvar",
]

__version__ = "0.1.0"
