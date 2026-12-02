# Conciliação de vendas

Programa em Python que compara o **relatório de vendas** com o **sistema financeiro** e aponta, venda por venda:

- o que **falta** (venda que não chegou ao sistema, ou lançamento no sistema sem venda);
- o que está **duplicado** (em qualquer um dos dois lados);
- o que tem **valor diferente**, com uma pista da causa provável.

No fim, ele prova que a soma das divergências explica a diferença entre os totais. Se sobrar alguma diferença sem explicação, ela aparece no resumo.

## Por que fiz

Conferir vendas contra o sistema é uma rotina comum em áreas financeiras e de controles. No Excel ela é feita com PROCV/PROCX, CONT.SE e SOMASE. Quis transformar esse passo a passo em código: assim o resultado sai igual toda vez, pode ser testado e roda em segundos, mesmo com milhares de linhas.

## Como funciona

1. **Lê as duas planilhas** (.csv ou .xlsx). Aceita valores como `1.234,50`, `R$ 1.234,50` ou `1234.50`. Também padroniza o nome das colunas: `ID Venda` vira `id_venda`.
2. **Padroniza a chave** (o número da venda): tira espaços e coloca em maiúsculas, para que `v0001 ` e `V0001` sejam a mesma venda.
3. **Cruza os dois lados pela chave** e classifica cada caso:

| Tipo | O que significa | Impacto na diferença (sistema - vendas) |
|---|---|---|
| `FALTA_NO_SISTEMA` | Venda no relatório que não aparece no sistema | - valor da venda |
| `FALTA_NAS_VENDAS` | Lançamento no sistema sem venda no relatório | + valor lançado |
| `DUPLICADO_NO_SISTEMA` | Mesma venda lançada mais de uma vez | + valor das cópias |
| `DUPLICADO_NAS_VENDAS` | Mesma venda repetida no relatório | - valor das cópias |
| `VALOR_DIFERENTE` | Está nos dois lados com valores diferentes | + diferença |

4. **Dá uma pista** para as diferenças de valor:
   - diferença múltipla de 9: possível inversão de dígitos (1.254 digitado como 1.524);
   - diferença de centavos: possível arredondamento ou taxa;
   - valor zerado no sistema: possível cancelamento ou estorno.
5. **Fecha a conta.** A soma da coluna `impacto` tem que ser igual à diferença total. Diferenças menores que a tolerância (padrão R$ 0,01) aparecem separadas como resíduo.

O relatório traz as maiores divergências primeiro e leva junto as outras colunas da venda (cliente, responsável, comentário). Assim fica claro quem precisa ser cobrado.

## Como usar

Precisa de Python 3.10 ou mais novo.

```bash
pip install -e .
conciliar dados/exemplo/vendas.csv dados/exemplo/sistema.csv --saida relatorio.xlsx
```

Saída com os dados de exemplo:

```
Conciliação: relatório de vendas x sistema
  Linhas:     121 nas vendas, 121 no sistema
  Totais:     vendas R$ 264.537,27 | sistema R$ 256.273,90
  Diferença:  -R$ 8.263,37
  Divergências: 14
    DUPLICADO_NAS_VENDAS     1  impacto -R$ 1.352,34
    DUPLICADO_NO_SISTEMA     3  impacto R$ 3.927,23
    FALTA_NAS_VENDAS         2  impacto R$ 3.053,83
    FALTA_NO_SISTEMA         4  impacto -R$ 12.981,99
    VALOR_DIFERENTE          4  impacto -R$ 910,10
  Explicado:  -R$ 8.263,37 (resíduo R$ 0,00)
```

O arquivo `relatorio.xlsx` tem duas abas: **Resumo** e **Divergencias**. Se a planilha usar outros nomes de coluna, informe-os: `--chave pedido --valor total`.

Também dá para usar direto no Python:

```python
from conciliacao import conciliar, ler_planilha

resultado = conciliar(ler_planilha("vendas.xlsx"), ler_planilha("sistema.xlsx"))
print(resultado.resumo)
resultado.divergencias.head()
```

## Dados de exemplo

Os dados em `dados/exemplo/` são **fictícios** e foram gerados por `scripts/gerar_dados_exemplo.py`. O script coloca de propósito 14 erros conhecidos. O teste `test_dados_de_exemplo_encontram_os_erros_plantados` confere que o programa encontra todos.

## Testes

```bash
pip install -e ".[dev]"
pytest
```

Os testes rodam automaticamente no GitHub Actions a cada envio de código. Eles cobrem cada tipo de divergência, a tolerância de centavos, a prova de que a diferença fecha, a leitura de formatos brasileiros e as mensagens de erro (coluna faltando, valor ilegível com o número da linha).

## Estrutura

```
src/conciliacao/
  core.py        regras da conciliação
  leitura.py     leitura de CSV/Excel e padronização das colunas
  relatorio.py   resumo em texto e relatório em Excel/CSV
  cli.py         comando "conciliar"
tests/           testes automatizados (pytest)
scripts/         gerador dos dados de exemplo
```

## Próximos passos

- [API para enviar as planilhas e receber o resultado](https://github.com/xesuqe17-beep/api-conciliacao)
- [Agente com LLM que classifica a causa de cada divergência e redige a cobrança](https://github.com/xesuqe17-beep/agente-cobranca-divergencias)

---

Projeto de estudo. Usei um assistente de IA (Claude) como apoio na escrita do código e da documentação.
