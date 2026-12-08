"""Etapa 5 – gera as figuras do artigo em results/figures (PNG, 300 dpi)."""
import numpy as np
import pandas as pd

import _bootstrap  # noqa: F401
from id5g import config as cfg
from id5g.figures import gerar_todas
from id5g.io import ler_json, ler_municipios

df = ler_municipios(cfg.ID5G_MUNICIPAL)
R = ler_json(cfg.RESULTS / "article_numbers.json")
k = cfg.KAPPA_BASE
rob = R["robustez"][f"kappa_{k}"]
sp = np.load(cfg.RESULTS / "robustness" / f"spearman_kappa{k}.npy")
mun = pd.read_csv(cfg.RESULTS / "robustness" / f"robustez_municipal_kappa{k}.csv")
for nome in gerar_todas(df, R, rob, sp, mun):
    print(nome)
