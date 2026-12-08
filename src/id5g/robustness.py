"""Análise de robustez dos pesos por simulação de Monte Carlo.

Os vetores de pesos são sorteados de uma distribuição de Dirichlet com parâmetros
alpha = kappa * w0, centrada nos pesos-base w0. Em cada sorteio, o ID5G é recalculado
para todos os municípios e comparado com a especificação-base.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from . import config as cfg
from .index import classificar, pesos_base


def _ranking(escore: np.ndarray, populacao: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Ordem decrescente de escore; empates desfeitos pela maior população."""
    ordem = np.lexsort((-populacao, -np.round(escore, 6)))
    posto = np.empty(len(escore))
    posto[ordem] = np.arange(1, len(escore) + 1)
    return ordem, posto


def simular(df: pd.DataFrame, kappa: float, n: int = cfg.N_SIMULACOES, semente: int = cfg.SEMENTE) -> dict:
    """Roda a simulação para um valor de kappa e devolve as séries e os resumos."""
    rng = np.random.default_rng(semente)
    w0 = pesos_base()
    W = rng.dirichlet(kappa * w0, size=n)
    X = df[list(cfg.COMPONENTES)].to_numpy()
    pop = df["populacao"].to_numpy()
    classe0 = classificar(df["id5g"].to_numpy())

    ordem0, posto0 = _ranking(X @ w0, pop)
    top10, top50 = set(ordem0[:10]), set(ordem0[:50])
    uf_idx, _ = pd.factorize(df["uf"].to_numpy())
    n_uf = np.bincount(uf_idx)
    uf_media0 = np.bincount(uf_idx, weights=np.round(X @ w0, 6)) / n_uf
    uf_posto0 = pd.Series(uf_media0).rank().to_numpy()
    uf_top5_0 = set(np.argsort(-uf_media0)[:5])

    fica = np.zeros(len(df)); soma = np.zeros(len(df)); soma2 = np.zeros(len(df))
    spearman = np.zeros(n); estab10 = np.zeros(n); estab50 = np.zeros(n)
    uf_sp = np.zeros(n); uf_desloc = np.zeros(n); uf_identico = np.zeros(n); uf_top5 = np.zeros(n)
    guardar = set(rng.choice(n, cfg.N_AMOSTRA_INTERVALOS, replace=False).tolist())
    amostra = []

    for i in range(n):
        s = X @ W[i]
        fica += classificar(np.round(s, cfg.CASAS_DECIMAIS)) == classe0
        soma += s; soma2 += s * s
        ordem, posto = _ranking(s, pop)
        spearman[i] = np.corrcoef(posto0, posto)[0, 1]   # Pearson entre postos = Spearman
        estab10[i] = len(top10 & set(ordem[:10])) / 10
        estab50[i] = len(top50 & set(ordem[:50])) / 50
        uf_media = np.bincount(uf_idx, weights=np.round(s, 6)) / n_uf
        uf_posto = pd.Series(uf_media).rank().to_numpy()
        uf_sp[i] = np.corrcoef(uf_posto0, uf_posto)[0, 1]
        uf_desloc[i] = np.abs(uf_posto0 - uf_posto).max()
        uf_identico[i] = np.array_equal(uf_posto0, uf_posto)
        uf_top5[i] = set(np.argsort(-uf_media)[:5]) == uf_top5_0
        if i in guardar:
            amostra.append(s.astype(np.float32))

    media = soma / n
    dp = np.sqrt(np.maximum(soma2 / n - media ** 2, 0))
    p5, p95 = np.percentile(np.array(amostra), [5, 95], axis=0)

    municipal = df[["cod_municipio", "municipio", "uf", "populacao", "id5g", "classe"]].copy()
    municipal["permanencia_classe"] = fica / n
    municipal["estavel_90"] = municipal["permanencia_classe"] >= 0.9
    municipal["media_simulada"] = media
    municipal["dp_simulado"] = dp
    municipal["cv"] = dp / np.where(media == 0, np.nan, media)
    municipal["ic90_inferior"] = p5
    municipal["ic90_superior"] = p95
    municipal["ic90_largura"] = p95 - p5
    distancia = np.min(np.abs(df["id5g"].to_numpy()[:, None] - np.array(cfg.CORTES)[None, :]), axis=1)
    municipal["distancia_corte"] = distancia

    # Decomposição analítica da variância sob a Dirichlet:
    # Var(s_i) = 1/(kappa+1) * sum_k w0_k (c_ik - s_i)^2
    s_base = X @ w0
    contrib = (w0[None, :] * (X - s_base[:, None]) ** 2).mean(axis=0)

    por_classe = municipal.groupby("classe", observed=False).agg(
        municipios=("id5g", "size"), cv_medio=("cv", "mean"), permanencia=("permanencia_classe", "mean"),
        estavel_90=("estavel_90", "mean"), largura_ic90=("ic90_largura", "mean"))
    resumo = {
        "kappa": kappa, "n_simulacoes": n, "semente": semente,
        "spearman": {"media": spearman.mean(), "min": spearman.min(), "max": spearman.max()},
        "permanencia_media_pct": municipal["permanencia_classe"].mean() * 100,
        "estavel_90_pct": municipal["estavel_90"].mean() * 100,
        "cv_medio": municipal["cv"].mean(),
        "largura_ic90_media": municipal["ic90_largura"].mean(),
        "estabilidade_top10_pct": estab10.mean() * 100,
        "estabilidade_top50_pct": estab50.mean() * 100,
        "uf_spearman": {"media": uf_sp.mean(), "min": uf_sp.min()},
        "uf_ordenacao_identica_pct": uf_identico.mean() * 100,
        "uf_deslocamento_max": {"media": uf_desloc.mean(), "max": uf_desloc.max()},
        "uf_mesmas_top5_pct": uf_top5.mean() * 100,
        "por_classe": por_classe.assign(permanencia=por_classe.permanencia * 100,
                                         estavel_90=por_classe.estavel_90 * 100).round(4).to_dict("index"),
        "variancia_por_componente_pct": dict(zip(cfg.COMPONENTES, (contrib / contrib.sum() * 100).tolist())),
        "variancia_media": {"analitica": contrib.sum() / (kappa + 1), "simulada": float(np.mean(dp ** 2))},
        "peso_economico_p5_p95": np.percentile(W[:, 0], [5, 95]).tolist(),
        "permanencia_por_distancia_pct": {
            "ate_0,5": float(municipal.loc[distancia <= 0.5, "permanencia_classe"].mean() * 100),
            "acima_de_5": float(municipal.loc[distancia > 5, "permanencia_classe"].mean() * 100),
        },
    }
    return {"resumo": resumo, "municipal": municipal, "spearman": spearman, "pesos": W}
