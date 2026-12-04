# Monitor de Indicadores Macro (BCB + IA)

Pipeline que coleta séries oficiais do Banco Central do Brasil (SGS), calcula indicadores de inflação, juros e câmbio, gera gráficos e um relatório em Markdown. Opcionalmente, um modelo de linguagem escreve a leitura executiva do período.

## Por que este projeto

Decisões de pricing, planejamento financeiro e análise de mercado dependem desses números. O objetivo foi transformar dados brutos de uma API pública em um relatório que alguém sem tempo para planilhas consegue ler em um minuto.

## Como funciona

1. **Coleta:** consulta a API pública do SGS para Selic meta, IPCA mensal e dólar venda, nos últimos dois anos.
2. **Tratamento:** normaliza datas e valores com pandas, trata lacunas de séries com frequências diferentes.
3. **Indicadores:** IPCA acumulado em 12 meses, variação do dólar em 90 dias, valores mais recentes.
4. **Saída:** `series.csv`, `graficos.png` e `relatorio.md`.
5. **IA (opcional):** envia apenas os indicadores calculados ao modelo e pede uma interpretação. O prompt proíbe inventar dados além dos fornecidos.

## Como rodar

```bash
pip install -r requirements.txt
python indicadores.py
```

Para incluir a leitura gerada por IA:

```bash
export ANTHROPIC_API_KEY=sua_chave
python indicadores.py
```

## Decisões técnicas

- **Cálculo fora do modelo.** Números são calculados em Python. O modelo só redige a interpretação. Isso evita que ele faça aritmética errada sobre dados financeiros.
- **Dependência opcional.** Sem chave de API, o relatório sai do mesmo jeito, só sem o parágrafo de leitura.
- **Timeout e erros HTTP explícitos** na coleta, para falhas da API não passarem silenciosamente.

## Limitações

- A API do BCB pode ficar indisponível ou mudar códigos de série. Os códigos estão centralizados no dicionário `SERIES`.
- O IPCA acumulado usa os últimos 12 meses disponíveis. Não é um índice oficial e serve como acompanhamento.

## Como a IA foi usada no desenvolvimento

Pedi a um modelo a primeira versão do coletor de séries. Ao revisar, percebi [problema real, por exemplo: o acumulado estava sendo calculado sem converter de percentual]. Corrigi e testei o resultado contra [fonte que você usou para conferir]. O prompt do resumo foi escrito para usar só os indicadores calculados, sem dados externos.

## Stack

Python, pandas, requests, matplotlib, SDK da Anthropic.
