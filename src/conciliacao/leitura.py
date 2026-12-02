"""Leitura das planilhas de entrada (CSV ou Excel)."""

from __future__ import annotations

import unicodedata
from pathlib import Path
from typing import BinaryIO

import pandas as pd

EXTENSOES = {".csv", ".xlsx"}


def normalizar_nome(coluna: str) -> str:
    """'ID Venda' -> 'id_venda', 'Responsável' -> 'responsavel'."""
    sem_acento = unicodedata.normalize("NFKD", str(coluna)).encode("ascii", "ignore").decode()
    return "_".join(sem_acento.strip().lower().split())


def ler_planilha(fonte: str | Path | BinaryIO, nome_arquivo: str | None = None) -> pd.DataFrame:
    """Lê um CSV (separado por vírgula ou ponto e vírgula) ou um .xlsx.

    Tudo é lido como texto para não perder zeros à esquerda nas chaves;
    a conversão dos valores fica a cargo da conciliação.
    """
    nome = nome_arquivo or str(fonte)
    extensao = Path(nome).suffix.lower()

    if extensao == ".csv":
        df = pd.read_csv(fonte, sep=None, engine="python", dtype=str, encoding="utf-8-sig")
    elif extensao == ".xlsx":
        df = pd.read_excel(fonte, dtype=str)
    else:
        aceitas = ", ".join(sorted(EXTENSOES))
        raise ValueError(f"Formato não suportado: '{extensao or nome}'. Use {aceitas}.")

    df.columns = [normalizar_nome(c) for c in df.columns]
    return df.dropna(how="all").reset_index(drop=True)
