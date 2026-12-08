"""Etapa 4 – gera todos os números citados no artigo e as tabelas.

Saídas: results/article_numbers.json e results/tables/*.csv
"""
import pandas as pd

import _bootstrap  # noqa: F401
from id5g import config as cfg
from id5g.io import ler_json, ler_municipios, salvar_json
from id5g.stats import estatisticas, tabela_classes

df = ler_municipios(cfg.ID5G_MUNICIPAL)
R = estatisticas(df)
R["robustez"] = ler_json(cfg.RESULTS / "robustness" / "resumo_robustez.json")
salvar_json(R, cfg.RESULTS / "article_numbers.json")

cfg.TABLES.mkdir(parents=True, exist_ok=True)
# Tabela 1 (pesos e componentes) e Tabela S1
pd.DataFrame({
    "componente": list(cfg.COMPONENTES), "variavel": list(cfg.COMPONENTES.values()),
    "peso": [cfg.PESOS[c] for c in cfg.COMPONENTES],
    "correlacao_com_id5g": [R["componentes"]["correlacao_com_id5g"][c] for c in cfg.COMPONENTES],
}).round(3).to_csv(cfg.TABLES / "tabela_S1_pesos_componentes.csv", index=False)
# Tabela S2 (distribuição por classe)
tabela_classes(df).round(2).to_csv(cfg.TABLES / "tabela_S2_classes.csv")
# Tabela S3 (robustez por classe, kappa base) e Tabela S4 (sensibilidade a kappa)
rob = R["robustez"]
pd.DataFrame(rob[f"kappa_{cfg.KAPPA_BASE}"]["por_classe"]).T.round(2).to_csv(cfg.TABLES / "tabela_S3_robustez_por_classe.csv")
linhas = {}
for k in cfg.KAPPAS:
    s = rob[f"kappa_{k}"]
    linhas[f"kappa={k}"] = {
        "spearman_medio": s["spearman"]["media"], "spearman_minimo": s["spearman"]["min"],
        "permanencia_media_pct": s["permanencia_media_pct"], "estavel_90_pct": s["estavel_90_pct"],
        "estabilidade_top50_pct": s["estabilidade_top50_pct"], "uf_spearman_medio": s["uf_spearman"]["media"],
        "uf_mesmas_top5_pct": s["uf_mesmas_top5_pct"],
    }
pd.DataFrame(linhas).round(3).to_csv(cfg.TABLES / "tabela_S4_sensibilidade_kappa.csv")
print(f"média {R['media']:.2f}; Muito Baixa ou Baixa {R['pct_muito_baixa_ou_baixa']:.1f}% -> results/article_numbers.json")
