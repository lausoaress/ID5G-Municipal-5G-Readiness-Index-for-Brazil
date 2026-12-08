"""Cálculo do ID5G: normalização dos componentes, agregação ponderada e classes."""
from __future__ import annotations

import numpy as np
import pandas as pd

from . import config as cfg


def winsor_minmax(serie: pd.Series, inf: float = cfg.WINSOR_INFERIOR, sup: float = cfg.WINSOR_SUPERIOR) -> pd.Series:
    """Winsoriza nos percentis ``inf`` e ``sup`` e reescala para 0–100 (min–max nos limites)."""
    lo, hi = serie.quantile([inf, sup])
    if hi == lo:
        return pd.Series(0.0, index=serie.index)
    return (serie.clip(lo, hi) - lo) / (hi - lo) * 100


def classificar(escore) -> np.ndarray:
    """Índice da classe (0 = Muito Baixa ... 4 = Muito Alta), com intervalos [a, b)."""
    return np.searchsorted(cfg.CORTES, np.asarray(escore), side="right")


def pesos_base() -> np.ndarray:
    w = np.array([cfg.PESOS[c] for c in cfg.COMPONENTES])
    assert abs(w.sum() - 1) < 1e-12, "os pesos devem somar 1"
    return w


def calcular_id5g(base: pd.DataFrame) -> pd.DataFrame:
    """Acrescenta à base os cinco componentes (0–100), o ID5G e a classe."""
    df = base.copy()
    for comp, variavel in cfg.COMPONENTES.items():
        df[comp] = winsor_minmax(df[variavel]).round(cfg.CASAS_DECIMAIS)
    X = df[list(cfg.COMPONENTES)].to_numpy()
    df["id5g"] = np.round(X @ pesos_base(), cfg.CASAS_DECIMAIS)
    df["classe"] = pd.Categorical(np.array(cfg.CLASSES)[classificar(df["id5g"])],
                                  categories=cfg.CLASSES, ordered=True)
    return df
