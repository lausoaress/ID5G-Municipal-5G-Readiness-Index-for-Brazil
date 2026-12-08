"""Estatísticas descritivas citadas no artigo (Seções 4.1 a 4.3 e tabelas)."""
from __future__ import annotations

import numpy as np
import pandas as pd

from . import config as cfg

MB_B = ["Muito Baixa", "Baixa"]
A_MA = ["Alta", "Muito Alta"]
FAIXAS = [0, 5e3, 1e4, 2e4, 5e4, 1e5, 5e5, 1e9]
FAIXAS_ROTULOS = ["<=5 mil", "5-10 mil", "10-20 mil", "20-50 mil", "50-100 mil", "100-500 mil", ">500 mil"]


def spearman(a: pd.Series, b: pd.Series) -> float:
    return float(np.corrcoef(a.rank(), b.rank())[0, 1])


def gini(x, pesos=None) -> float:
    """Coeficiente de Gini pela área sob a curva de Lorenz (opcionalmente ponderado)."""
    x = np.asarray(x, float)
    w = np.ones_like(x) if pesos is None else np.asarray(pesos, float)
    o = np.argsort(x); x, w = x[o], w[o]
    cw = np.r_[0, np.cumsum(w) / w.sum()]
    cx = np.r_[0, np.cumsum(x * w) / (x * w).sum()]
    integrar = getattr(np, "trapezoid", None) or np.trapz
    return float(1 - 2 * integrar(cx, cw))


def tabela_classes(df: pd.DataFrame) -> pd.DataFrame:
    """Tabela de distribuição por classe (municípios, população e PIB per capita médio)."""
    g = df.groupby("classe", observed=False)
    t = pd.DataFrame({
        "municipios": g.size(),
        "participacao_pct": g.size() / len(df) * 100,
        "populacao_pct": g["populacao"].sum() / df["populacao"].sum() * 100,
        "pib_total_pct": g["pib_total"].sum() / df["pib_total"].sum() * 100,
        "pib_per_capita_medio": g["pib_per_capita"].mean(),
    })
    t.index.name = "classe"
    return t


def estatisticas(df: pd.DataFrame) -> dict:
    s = df["id5g"]
    comps = list(cfg.COMPONENTES)
    classes = tabela_classes(df)
    R: dict = {
        "n_municipios": int(len(df)),
        "media": s.mean(), "desvio_padrao": s.std(), "mediana": s.median(),
        "classes": classes.round(4).to_dict("index"),
        "pct_muito_baixa_ou_baixa": df["classe"].isin(MB_B).mean() * 100,
        "n_alta_ou_muito_alta": int(df["classe"].isin(A_MA).sum()),
        "pct_alta_ou_muito_alta": df["classe"].isin(A_MA).mean() * 100,
        "populacao_alta_ou_muito_alta_pct": df.loc[df["classe"].isin(A_MA), "populacao"].sum() / df["populacao"].sum() * 100,
        "populacao_muito_alta_milhoes": df.loc[df["classe"] == "Muito Alta", "populacao"].sum() / 1e6,
        "populacao_total": float(df["populacao"].sum()),
        "n_todos_componentes_100": int((df[comps].min(axis=1) >= 100).sum()),
        "acessos_bl_fixa_milhoes": df["acessos_bl_fixa"].sum() / 1e6,
        "acessos_4g5g_milhoes": df["acessos_4g5g"].sum() / 1e6,
        "componentes": {
            "media": df[comps].mean().to_dict(),
            "correlacao_com_id5g": {c: df[c].corr(s) for c in comps},
            "pct_no_teto": {c: (df[c] >= 100).mean() * 100 for c in comps},
            "pct_no_piso": {c: (df[c] <= 0).mean() * 100 for c in comps},
            "media_por_classe": df.groupby("classe", observed=False)[comps].mean().round(2).to_dict("index"),
        },
        "gini": {"id5g_ponderado_pop": gini(s, df["populacao"]), "populacao": gini(df["populacao"]),
                 "pib_total": gini(df["pib_total"])},
        "quinze_mais_populosos": df.nlargest(15, "populacao")["classe"].value_counts().loc[lambda v: v > 0].to_dict(),
        "spearman_pib_per_capita": spearman(s, df["pib_per_capita"]),
        "spearman_densidade": spearman(s, df["densidade_populacional"]),
    }

    # Regiões
    reg = pd.crosstab(df["regiao"], df["classe"])
    R["regioes"] = {
        "pct_alta_ou_muito_alta": (reg[A_MA].sum(axis=1) / reg.sum(axis=1) * 100).to_dict(),
        "pct_muito_baixa_ou_baixa": (reg[MB_B].sum(axis=1) / reg.sum(axis=1) * 100).to_dict(),
        "sul_sudeste_parcela_das_alta_ou_muito_alta_pct":
            reg.loc[["Sul", "Sudeste"], A_MA].to_numpy().sum() / reg[A_MA].to_numpy().sum() * 100,
    }

    # Capitais
    cap = df[df["capital"]].set_index("cod_municipio")
    media_resto_uf = df[~df["capital"]].groupby("uf")["id5g"].mean()
    acima = cap["id5g"] > cap["uf"].map(media_resto_uf)
    nne = cap["regiao"].isin(["Norte", "Nordeste"])
    R["capitais"] = {
        "n": int(len(cap)),
        "alta_ou_muito_alta": int(cap["classe"].isin(A_MA).sum()),
        "muito_baixa_ou_baixa": int(cap["classe"].isin(MB_B).sum()),
        "norte_nordeste": int(nne.sum()),
        "norte_nordeste_acima_da_media_do_estado": int(acima[nne].sum()),
    }

    # Densidade no Sul, Sudeste e Centro-Oeste
    med_dens = df["densidade_populacional"].median()
    cs = df[df["regiao"].isin(["Sul", "Sudeste", "Centro-Oeste"])]
    R["densidade"] = {
        "mediana_nacional": med_dens,
        "centro_sul_abaixo_da_mediana_pct_mb_b": cs.loc[cs["densidade_populacional"] < med_dens, "classe"].isin(MB_B).mean() * 100,
        "centro_sul_total_pct_mb_b": cs["classe"].isin(MB_B).mean() * 100,
    }

    # Porte populacional
    faixa = pd.cut(df["populacao"], FAIXAS, labels=FAIXAS_ROTULOS)
    ate20 = df["populacao"] <= 2e4
    acima500 = df["populacao"] > 5e5
    R["porte"] = {
        "ate_20_mil": {"n": int(ate20.sum()), "pct_mb_b": df.loc[ate20, "classe"].isin(MB_B).mean() * 100},
        "acima_500_mil": {"n": int(acima500.sum()), "pct_a_ma": df.loc[acima500, "classe"].isin(A_MA).mean() * 100,
                          "muito_alta": int((df.loc[acima500, "classe"] == "Muito Alta").sum())},
        "mediana_por_faixa": df.groupby(faixa, observed=False)["id5g"].median().to_dict(),
    }
    return R
