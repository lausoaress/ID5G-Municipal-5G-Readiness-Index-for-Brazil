"""Etapa 7 (opcional) – gera dashboard/data.json para o painel interativo.

Depois, para abrir o painel:
    python -m http.server 8000
e acesse http://localhost:8000/dashboard/
"""
import json

import numpy as np

import _bootstrap  # noqa: F401
from id5g import config as cfg
from id5g.io import ler_json, ler_municipios

UF_NOME = {
    "AC": "Acre", "AL": "Alagoas", "AP": "Amapá", "AM": "Amazonas", "BA": "Bahia", "CE": "Ceará",
    "DF": "Distrito Federal", "ES": "Espírito Santo", "GO": "Goiás", "MA": "Maranhão", "MT": "Mato Grosso",
    "MS": "Mato Grosso do Sul", "MG": "Minas Gerais", "PA": "Pará", "PB": "Paraíba", "PR": "Paraná",
    "PE": "Pernambuco", "PI": "Piauí", "RJ": "Rio de Janeiro", "RN": "Rio Grande do Norte",
    "RS": "Rio Grande do Sul", "RO": "Rondônia", "RR": "Roraima", "SC": "Santa Catarina", "SP": "São Paulo",
    "SE": "Sergipe", "TO": "Tocantins",
}
REGIOES = ["Norte", "Nordeste", "Centro-Oeste", "Sudeste", "Sul"]
A_MA, MB_B = ["Alta", "Muito Alta"], ["Muito Baixa", "Baixa"]

df = ler_municipios(cfg.ID5G_MUNICIPAL)
R = ler_json(cfg.RESULTS / "article_numbers.json")
rob = R["robustez"][f"kappa_{cfg.KAPPA_BASE}"]
pop_total = df["populacao"].sum()

cl = df.groupby("classe", observed=False).agg(n=("id5g", "size"), pop=("populacao", "sum"),
                                              pibpc=("pib_per_capita", "median")).loc[cfg.CLASSES]
overview = {
    "total_municipios": len(df), "populacao_total": int(pop_total),
    "media": R["media"], "mediana": R["mediana"],
    "media_pond": float(np.average(df["id5g"], weights=df["populacao"])),
    "pct_mb_b": R["pct_muito_baixa_ou_baixa"], "pct_a_ma": R["pct_alta_ou_muito_alta"],
    "pop_a_ma": R["populacao_alta_ou_muito_alta_pct"], "n_teto": R["n_todos_componentes_100"],
    "classes": [{"classe": c, "n": int(r.n), "pct": r.n / len(df) * 100, "pop": int(r["pop"]),
                 "pop_pct": r["pop"] / pop_total * 100, "pibpc": float(r.pibpc)} for c, r in cl.iterrows()],
    "regioes": [{"regiao": g, "media": float(df.loc[df.regiao == g, "id5g"].mean()),
                 "municipios": int((df.regiao == g).sum()),
                 "pct_alta": float(df.loc[df.regiao == g, "classe"].isin(A_MA).mean() * 100)} for g in REGIOES],
    "top": df.sort_values(["id5g", "populacao"], ascending=False).head(10)[["municipio", "uf", "id5g", "populacao"]]
             .to_dict("records"),
}

ufs = []
for uf, s in df.groupby("uf"):
    p = s["populacao"].sum()
    ufs.append({"uf": uf, "nome": UF_NOME[uf], "regiao": s["regiao"].iloc[0], "municipios": len(s), "populacao": int(p),
                "id5g_medio": float(s["id5g"].mean()), "id5g_pond": float(np.average(s["id5g"], weights=s["populacao"])),
                "pct_alta": float(s["classe"].isin(A_MA).mean() * 100), "pct_baixa": float(s["classe"].isin(MB_B).mean() * 100),
                "pib_pc": float(s["pib_total"].sum() * 1000 / p), "bl_fixa_100": float(s["acessos_bl_fixa"].sum() / p * 100),
                "movel_100": float(s["acessos_4g5g"].sum() / p * 100)})

colunas = ["cod_municipio", "municipio", "uf", "populacao", "pib_per_capita", "densidade_populacional",
           "bl_fixa_por_100hab", "movel_4g5g_por_100hab", *cfg.COMPONENTES, "id5g"]
municipios = [[*row, cfg.CLASSES.index(c)] for row, c in
              zip(df[colunas].round(2).itertuples(index=False, name=None), df["classe"].astype(str))]

robustez = {
    "kappa": cfg.KAPPA_BASE, "n": rob["n_simulacoes"], "spearman_media": rob["spearman"]["media"],
    "spearman_min": rob["spearman"]["min"], "permanencia": rob["permanencia_media_pct"],
    "estavel_90": rob["estavel_90_pct"], "top50": rob["estabilidade_top50_pct"],
    "por_classe": [{"classe": c, **rob["por_classe"][c]} for c in cfg.CLASSES],
    "perto_corte": rob["permanencia_por_distancia_pct"],
}

rel = cfg.RESULTS / "relatorio_tecnico_id5g.json"
relatorio = ler_json(rel) if rel.exists() else None

dados = {"relatorio": relatorio, "overview": overview, "ufs": ufs, "colunas": colunas + ["classe"], "municipios": municipios,
         "robustez": robustez, "pesos": cfg.PESOS, "cortes": cfg.CORTES, "classes": cfg.CLASSES}
saida = cfg.ROOT / "dashboard" / "data.json"
saida.write_text(json.dumps(dados, ensure_ascii=False, separators=(",", ":"), default=float), encoding="utf-8")
print(f"{saida.relative_to(cfg.ROOT)} ({saida.stat().st_size / 1e6:.1f} MB)")
