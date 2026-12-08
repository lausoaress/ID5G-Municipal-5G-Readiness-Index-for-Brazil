"""Etapa 3 – análise de robustez dos pesos (Monte Carlo, Dirichlet, kappa = 20, 50 e 100).

Cada kappa leva cerca de 30 s a 1 min (10.000 simulações). A semente é fixa.
"""
import numpy as np

import _bootstrap  # noqa: F401
from id5g import config as cfg
from id5g.io import ler_municipios, salvar_json
from id5g.robustness import simular

df = ler_municipios(cfg.ID5G_MUNICIPAL)
saida = cfg.RESULTS / "robustness"
saida.mkdir(parents=True, exist_ok=True)
resumos = {}
for kappa in cfg.KAPPAS:
    r = simular(df, kappa)
    resumos[f"kappa_{kappa}"] = r["resumo"]
    r["municipal"].to_csv(saida / f"robustez_municipal_kappa{kappa}.csv", index=False)
    np.save(saida / f"spearman_kappa{kappa}.npy", r["spearman"])
    if kappa == cfg.KAPPA_BASE:
        np.save(saida / f"pesos_sorteados_kappa{kappa}.npy", r["pesos"])
    s = r["resumo"]
    print(f"kappa={kappa:>3}: Spearman médio {s['spearman']['media']:.3f} (mín. {s['spearman']['min']:.3f}); "
          f"estáveis em 90% das simulações: {s['estavel_90_pct']:.1f}%")
salvar_json(resumos, saida / "resumo_robustez.json")
