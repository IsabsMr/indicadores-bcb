"""
Coleta séries do Banco Central (SGS), calcula indicadores e gera um resumo.

Uso:
    pip install -r requirements.txt
    python indicadores.py                 # gera gráfico e relatório em ./saida
    ANTHROPIC_API_KEY=... python indicadores.py   # inclui resumo escrito por IA
"""

import os
from datetime import date, timedelta
from pathlib import Path

import pandas as pd
import requests
import matplotlib.pyplot as plt

# Códigos das séries no SGS do Banco Central
SERIES = {
    "selic_meta": 432,   # Meta Selic (% a.a.)
    "ipca_mensal": 433,  # IPCA variação mensal (%)
    "dolar_venda": 1,    # Dólar americano, venda (R$)
}

BASE_URL = "https://api.bcb.gov.br/dados/serie/bcdata.sgs.{codigo}/dados"
SAIDA = Path("saida")


def baixar_serie(nome: str, codigo: int, inicio: date, fim: date) -> pd.Series:
    params = {
        "formato": "json",
        "dataInicial": inicio.strftime("%d/%m/%Y"),
        "dataFinal": fim.strftime("%d/%m/%Y"),
    }
    resp = requests.get(BASE_URL.format(codigo=codigo), params=params, timeout=30)
    resp.raise_for_status()
    dados = resp.json()
    df = pd.DataFrame(dados)
    df["data"] = pd.to_datetime(df["data"], format="%d/%m/%Y")
    df["valor"] = pd.to_numeric(df["valor"], errors="coerce")
    return df.set_index("data")["valor"].rename(nome)


def calcular_indicadores(tabela: pd.DataFrame) -> dict:
    """Retorna os principais números usados no relatório."""
    ultimo = tabela.dropna(how="all").iloc[-1]
    ipca_12m = (1 + tabela["ipca_mensal"].dropna() / 100).tail(12).prod() - 1
    return {
        "selic_atual": ultimo["selic_meta"],
        "dolar_atual": ultimo["dolar_venda"],
        "ipca_mes_ultimo": tabela["ipca_mensal"].dropna().iloc[-1],
        "ipca_acumulado_12m": ipca_12m * 100,
        "dolar_var_90d": (
            tabela["dolar_venda"].dropna().iloc[-1]
            / tabela["dolar_venda"].dropna().iloc[-90]
            - 1
        ) * 100,
    }


def gerar_grafico(tabela: pd.DataFrame, caminho: Path) -> None:
    fig, eixos = plt.subplots(3, 1, figsize=(9, 9), sharex=True)
    tabela["selic_meta"].plot(ax=eixos[0], title="Meta Selic (% a.a.)")
    tabela["ipca_mensal"].plot(ax=eixos[1], kind="bar", title="IPCA mensal (%)")
    tabela["dolar_venda"].plot(ax=eixos[2], title="Dólar venda (R$)")
    for eixo in eixos:
        eixo.grid(alpha=0.3)
    plt.tight_layout()
    fig.savefig(caminho, dpi=120)
    plt.close(fig)


def resumo_com_ia(indicadores: dict) -> str | None:
    """Pede a um modelo um parágrafo de leitura executiva. Opcional."""
    chave = os.getenv("ANTHROPIC_API_KEY")
    if not chave:
        return None
    from anthropic import Anthropic

    cliente = Anthropic(api_key=chave)
    prompt = (
        "Você é analista de market intelligence. Escreva um parágrafo curto, "
        "em português, interpretando estes indicadores macroeconômicos "
        "brasileiros. Não invente dados além dos fornecidos.\n\n"
        + "\n".join(f"- {k}: {v:.2f}" for k, v in indicadores.items())
    )
    resposta = cliente.messages.create(
        model="claude-haiku-5-5",
        max_tokens=400,
        messages=[{"role": "user", "content": prompt}],
    )
    return resposta.content[0].text


def main() -> None:
    SAIDA.mkdir(exist_ok=True)
    fim = date.today()
    inicio = fim - timedelta(days=365 * 2)

    series = [baixar_serie(n, c, inicio, fim) for n, c in SERIES.items()]
    tabela = pd.concat(series, axis=1).sort_index()
    tabela.to_csv(SAIDA / "series.csv")

    indicadores = calcular_indicadores(tabela)
    gerar_grafico(tabela.ffill(), SAIDA / "graficos.png")

    linhas = ["# Relatório de indicadores", f"Gerado em {fim:%d/%m/%Y}", ""]
    linhas += [f"- **{k}**: {v:.2f}" for k, v in indicadores.items()]
    texto_ia = resumo_com_ia(indicadores)
    if texto_ia:
        linhas += ["", "## Leitura", texto_ia]
    (SAIDA / "relatorio.md").write_text("\n".join(linhas), encoding="utf-8")
    print("Relatório gerado em", SAIDA.resolve())


if __name__ == "__main__":
    main()
