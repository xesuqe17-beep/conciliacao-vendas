"""Gera os dados fictícios de exemplo em dados/exemplo/.

Os erros são colocados de propósito, em vendas conhecidas, para que dê para
conferir se o programa encontra exatamente o que deveria:

- 4 vendas que não chegaram ao sistema
- 2 lançamentos no sistema sem venda correspondente
- 3 vendas lançadas em duplicidade no sistema
- 1 venda repetida no relatório de vendas
- 4 diferenças de valor (inversão de dígitos, desconto, centavos e cancelamento)

Rodar: python scripts/gerar_dados_exemplo.py
"""

from __future__ import annotations

import csv
import random
from datetime import date, timedelta
from pathlib import Path

PASTA = Path(__file__).resolve().parent.parent / "dados" / "exemplo"

CLIENTES = [
    "Alfa Engenharia", "Brisa Alimentos", "Cobalto Logística", "Delta Saúde",
    "Estrela Varejo", "Faro Consultoria", "Granito Construções", "Horizonte Educação",
]
PRODUTOS = ["Consultoria", "Treinamento", "Licença de software", "Suporte técnico"]
RESPONSAVEIS = ["Ana Souza", "Bruno Lima", "Carla Mendes", "Diego Rocha"]


def valor_br(valor: float) -> str:
    return f"{valor:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def gerar() -> None:
    aleatorio = random.Random(42)
    inicio = date(2026, 11, 3)

    vendas = []
    for numero in range(1, 121):
        vendas.append({
            "id_venda": f"V{numero:04d}",
            "data": (inicio + timedelta(days=aleatorio.randint(0, 24))).isoformat(),
            "cliente": aleatorio.choice(CLIENTES),
            "produto": aleatorio.choice(PRODUTOS),
            "valor": round(aleatorio.uniform(150, 5000), 2),
            "responsavel": aleatorio.choice(RESPONSAVEIS),
            "comentario": "",
        })
    por_id = {v["id_venda"]: v for v in vendas}

    # Valores fixos nas vendas que vão ter diferença, para o exemplo ficar legível.
    por_id["V0012"]["valor"] = 1254.00
    por_id["V0049"].update(valor=2000.00, comentario="Cliente negociou 10% de desconto na reunião")
    por_id["V0066"]["valor"] = 350.00
    por_id["V0100"].update(valor=980.00, comentario="Cliente pediu o cancelamento do pedido")
    por_id["V0007"]["comentario"] = "Pagamento confirmado pelo cliente"

    sistema = []
    for venda in vendas:
        if venda["id_venda"] in {"V0007", "V0023", "V0058", "V0091"}:
            continue  # não integrou com o sistema
        lancamento = {
            "id_venda": venda["id_venda"],
            "data_lancamento": venda["data"],
            "cliente": venda["cliente"],
            "valor": venda["valor"],
        }
        sistema.append(lancamento)
        if venda["id_venda"] in {"V0015", "V0040", "V0077"}:
            sistema.append(dict(lancamento))  # lançado duas vezes

    ajustes = {"V0012": 1524.00, "V0049": 1800.00, "V0066": 349.90, "V0100": 0.00}
    for lancamento in sistema:
        if lancamento["id_venda"] in ajustes:
            lancamento["valor"] = ajustes[lancamento["id_venda"]]

    for numero, cliente in ((121, "Brisa Alimentos"), (122, "Delta Saúde")):
        sistema.append({
            "id_venda": f"V{numero:04d}",
            "data_lancamento": "2026-11-28",
            "cliente": cliente,
            "valor": round(aleatorio.uniform(150, 5000), 2),
        })

    vendas.append(dict(por_id["V0033"]))  # linha repetida no relatório
    aleatorio.shuffle(sistema)

    PASTA.mkdir(parents=True, exist_ok=True)

    # Relatório de vendas no formato do Excel em português (; e vírgula decimal).
    with open(PASTA / "vendas.csv", "w", newline="", encoding="utf-8-sig") as arquivo:
        escritor = csv.DictWriter(arquivo, fieldnames=list(vendas[0]), delimiter=";")
        escritor.writeheader()
        for venda in vendas:
            escritor.writerow({**venda, "valor": valor_br(venda["valor"])})

    # Exportação do sistema no formato padrão (, e ponto decimal).
    with open(PASTA / "sistema.csv", "w", newline="", encoding="utf-8") as arquivo:
        escritor = csv.DictWriter(arquivo, fieldnames=list(sistema[0]))
        escritor.writeheader()
        for lancamento in sistema:
            escritor.writerow({**lancamento, "valor": f"{lancamento['valor']:.2f}"})

    print(f"Dados gerados em {PASTA}")


if __name__ == "__main__":
    gerar()
