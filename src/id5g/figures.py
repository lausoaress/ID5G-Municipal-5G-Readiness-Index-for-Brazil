"""Figuras do artigo (rótulos em inglês, como na versão submetida)."""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from matplotlib.collections import LineCollection, PolyCollection  # noqa: E402
from matplotlib.patches import Patch  # noqa: E402

from . import config as cfg  # noqa: E402
from .stats import FAIXAS  # noqa: E402

PT = cfg.CLASSES
EN = ["Very Low", "Low", "Medium", "High", "Very High"]
FAIXA_EN = ["≤5k", "5–10k", "10–20k", "20–50k", "50–100k", "100–500k", ">500k"]
INTERVALOS = ["0 to < 30", "30 to < 50", "50 to < 65", "65 to < 80", "80 to 100"]
CORES = ["#fcbba1", "#fc9272", "#ef3b2c", "#a50f15", "#67000d"]
COR = dict(zip(PT, CORES))
NOME_EN = dict(zip(PT, EN))
REGIAO_EN = {"Norte": "North", "Nordeste": "Northeast", "Centro-Oeste": "Center-West",
             "Sudeste": "Southeast", "Sul": "South"}
COMP_EN = {"comp_economico": "Economic", "comp_banda_larga_fixa": "Fixed broadband",
           "comp_movel_4g5g": "Mobile 4G/5G", "comp_densidade": "Density", "comp_populacao": "Population"}

plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10,
                     "axes.spines.top": False, "axes.spines.right": False})


class _Figura:
    """Salva a figura com os rótulos (a)/(b) abaixo de cada painel."""

    def __init__(self, saida: Path):
        self.saida = Path(saida)
        self.saida.mkdir(parents=True, exist_ok=True)
        self.paineis: list = []

    def painel(self, ax, texto):
        self.paineis.append((ax, texto))

    def salvar(self, fig, nome):
        fig.tight_layout(); fig.canvas.draw()
        for ax, texto in self.paineis:
            bb = ax.get_tightbbox(fig.canvas.get_renderer()).transformed(ax.transAxes.inverted())
            ax.text(0.5, bb.y0 - 0.05, texto, transform=ax.transAxes, ha="center", va="top",
                    fontsize=12, fontweight="bold")
        self.paineis.clear()
        fig.savefig(self.saida / f"{nome}.png", dpi=300, bbox_inches="tight", facecolor="white")
        plt.close(fig)


def _lorenz(x, w=None):
    x = np.asarray(x, float)
    w = np.ones_like(x) if w is None else np.asarray(w, float)
    o = np.argsort(x); x, w = x[o], w[o]
    return np.r_[0, np.cumsum(w)] / w.sum() * 100, np.r_[0, np.cumsum(x * w)] / (x * w).sum() * 100


def _gini(cw, cx):
    integrar = getattr(np, "trapezoid", None) or np.trapz
    return 1 - 2 * integrar(cx / 100, cw / 100)


def _cor_do_escore(v):
    return CORES[int(np.searchsorted(cfg.CORTES, v, side="right"))]


def _poligonos(geom):
    if geom["type"] == "Polygon":
        return [np.array(geom["coordinates"][0])]
    return [np.array(p[0]) for p in geom["coordinates"]]


def mapa(df, F, malha_dir=cfg.MALHA_DIR):
    mun = json.load(open(Path(malha_dir) / "mun.json"))
    uf = json.load(open(Path(malha_dir) / "uf.json"))
    classe = df.set_index("cod_municipio")["classe"]
    verts, cores = [], []
    for f in mun["features"]:
        cod = str(f["properties"]["codarea"]).zfill(7)
        for p in _poligonos(f["geometry"]):
            verts.append(p); cores.append(COR[classe[cod]])
    fig, ax = plt.subplots(figsize=(9, 9.2))
    ax.add_collection(PolyCollection(verts, facecolors=cores, edgecolors="white", linewidths=0.08))
    linhas = [p for f in uf["features"] for p in _poligonos(f["geometry"])]
    ax.add_collection(LineCollection(linhas, colors="#666666", linewidths=0.5))
    ax.set_xlim(-74.2, -34.4); ax.set_ylim(-34.2, 5.8)
    ax.set_aspect(1.0 / np.cos(np.radians(15))); ax.axis("off")
    n = df["classe"].value_counts()
    alca = [Patch(fc=COR[p], label=f"{NOME_EN[p]} ({r}) — {n[p]:,}") for p, r in zip(PT, INTERVALOS)]
    leg = ax.legend(handles=alca, title="5G readiness (ID5G)\nclass, range and municipality count",
                    loc="lower left", frameon=False, fontsize=10, title_fontsize=11)
    leg._legend_box.align = "left"
    ax.annotate("N", xy=(-36.5, 4.8), xytext=(-36.5, 0.8), ha="center", fontsize=13, fontweight="bold",
                color="#444", arrowprops=dict(arrowstyle="-|>", color="#444", lw=2))
    km = 500 / 111.32 / np.cos(np.radians(25))
    ax.plot([-44.6, -44.6 + km], [-31.6, -31.6], color="#444", lw=4, solid_capstyle="butt")
    ax.text(-44.6 + km / 2, -33.0, "500 km", ha="center", color="#444")
    F.salvar(fig, "fig1_map_id5g")
    from PIL import Image
    Image.open(F.saida / "fig1_map_id5g.png").convert("RGB").save(F.saida / "fig1_map_id5g.jpg", quality=90)


def distribuicao(df, R, F):
    fig, axs = plt.subplots(1, 2, figsize=(13, 5), gridspec_kw={"width_ratios": [1.25, 1]})
    ax = axs[0]; bins = np.linspace(0, 100, 41)
    for p in PT:
        ax.hist(df.loc[df["classe"] == p, "id5g"], bins=bins, color=COR[p], edgecolor="white", lw=.3)
    for t in cfg.CORTES:
        ax.axvline(t, ls="--", c="k", lw=1)
    ym = ax.get_ylim()[1]
    for x, p in zip((15, 40, 57.5, 72.5, 90), PT):
        ax.text(x, ym * 1.01, f"{NOME_EN[p]}\n({(df['classe'] == p).sum():,})", ha="center", va="bottom", fontsize=9)
    ax.text(.98, .72, f"Mean: {R['media']:.2f}\nStandard deviation: {R['desvio_padrao']:.2f}\nMedian: {R['mediana']:.2f}",
            transform=ax.transAxes, ha="right")
    ax.set_xlabel("ID5G score"); ax.set_ylabel("Number of municipalities"); F.painel(ax, "(a)")
    ax = axs[1]; x = np.arange(5); w = .38
    mp = [R["classes"][p]["participacao_pct"] for p in PT]
    pp = [R["classes"][p]["populacao_pct"] for p in PT]
    ax.bar(x - w / 2, mp, w, color=CORES, edgecolor="white")
    ax.bar(x + w / 2, pp, w, color=CORES, edgecolor="white", hatch="///")
    for xi, v in list(zip(x - w / 2, mp)) + list(zip(x + w / 2, pp)):
        ax.text(xi, v + .6, f"{v:.1f}", ha="center", fontsize=8)
    ax.set_xticks(x, EN); ax.set_ylabel("Share of national total (%)")
    ax.legend(handles=[Patch(fc="#bbb", ec="white", label="Municipalities"),
                       Patch(fc="#bbb", ec="white", hatch="///", label="Population")], frameon=False, loc="upper right")
    F.painel(ax, "(b)"); F.salvar(fig, "fig2_distribution")


def estados_regioes(df, R, F):
    fig, axs = plt.subplots(1, 2, figsize=(14, 5.2), gridspec_kw={"width_ratios": [2.2, 1]})
    ax = axs[0]
    med = df.groupby("uf")["id5g"].median().sort_values()
    bp = ax.boxplot([df.loc[df["uf"] == u, "id5g"] for u in med.index], patch_artist=True, showfliers=False,
                    medianprops=dict(color="black"))
    for b, m in zip(bp["boxes"], med):
        b.set_facecolor(_cor_do_escore(m)); b.set_edgecolor("#444")
    ax.set_xticks(range(1, len(med) + 1), med.index, rotation=90)
    ax.axhline(R["media"], ls="--", c="k", lw=1); ax.text(1, R["media"] + 1.5, "national mean (municipal)", fontsize=8)
    ax.set_ylabel("ID5G score"); ax.set_xlabel("State (ordered by median)"); F.painel(ax, "(a)")
    ax = axs[1]; reg = list(REGIAO_EN)
    prop = pd.crosstab(df["regiao"], df["classe"], normalize="index").loc[reg, PT] * 100
    esq = np.zeros(5)
    for p in PT:
        ax.barh([REGIAO_EN[r] for r in reg], prop[p], left=esq, color=COR[p], edgecolor="white", label=NOME_EN[p])
        esq += prop[p].to_numpy()
    ax.invert_yaxis(); ax.set_xlabel("Share of municipalities (%)"); ax.set_xlim(0, 100)
    ax.legend(frameon=False, fontsize=8, ncol=3, loc="upper center", bbox_to_anchor=(.5, 1.17)); F.painel(ax, "(b)")
    F.salvar(fig, "fig3_states_regions")


def porte(df, F):
    faixa = pd.cut(df["populacao"], FAIXAS, labels=FAIXA_EN)
    fig, axs = plt.subplots(1, 2, figsize=(13, 5))
    ax = axs[0]
    bp = ax.boxplot([df.loc[faixa == f, "id5g"] for f in FAIXA_EN], patch_artist=True, showfliers=False,
                    medianprops=dict(color="black"))
    for f, b in zip(FAIXA_EN, bp["boxes"]):
        b.set_facecolor(_cor_do_escore(df.loc[faixa == f, "id5g"].median())); b.set_edgecolor("#444")
    ax.set_xticks(range(1, 8), FAIXA_EN, rotation=30)
    ax.set_xlabel("Municipal population (inhabitants)"); ax.set_ylabel("ID5G score"); F.painel(ax, "(a)")
    ax = axs[1]
    ct = pd.crosstab(faixa, df["classe"], normalize="index").loc[FAIXA_EN, PT] * 100
    base = np.zeros(7)
    for p in PT:
        ax.bar(FAIXA_EN, ct[p], bottom=base, color=COR[p], edgecolor="white", label=NOME_EN[p]); base += ct[p].to_numpy()
    ax.set_ylabel("Share of municipalities (%)"); ax.set_xlabel("Municipal population (inhabitants)")
    plt.setp(ax.get_xticklabels(), rotation=30)
    ax.legend(frameon=False, fontsize=8, ncol=5, loc="upper center", bbox_to_anchor=(.5, 1.12)); F.painel(ax, "(b)")
    F.salvar(fig, "fig4_population_size")


def _heatmap(ax, df, cols, nomes):
    cm = df[cols].corr()
    im = ax.imshow(cm, cmap="Reds", vmin=0, vmax=1)
    k = len(cols)
    ax.set_xticks(range(k), nomes, rotation=40, ha="right"); ax.set_yticks(range(k), nomes)
    for i in range(k):
        for j in range(k):
            ax.text(j, i, f"{cm.iloc[i, j]:.2f}", ha="center", va="center",
                    color="white" if cm.iloc[i, j] > .6 else "black", fontsize=9)
    ax.spines[:].set_visible(False)
    return im


def componentes(df, rob50, F):
    ordem = ["comp_economico", "comp_banda_larga_fixa", "comp_movel_4g5g", "comp_densidade", "comp_populacao"]
    nomes = [COMP_EN[c] for c in ordem]
    fig, axs = plt.subplots(1, 2, figsize=(13, 5.2), gridspec_kw={"width_ratios": [1.1, 1]})
    im = _heatmap(axs[0], df, ordem + ["id5g"], nomes + ["ID5G"])
    plt.colorbar(im, ax=axs[0], fraction=.046); F.painel(axs[0], "(a)")
    ax = axs[1]
    vs = rob50["variancia_por_componente_pct"]; vals = [vs[c] for c in ordem]
    ax.barh(nomes, vals, color="#a50f15"); ax.invert_yaxis()
    for i, v in enumerate(vals):
        ax.text(v + .5, i, f"{v:.1f}%", va="center", fontsize=9)
    ax.set_xlabel("Share of weight-induced variance of municipal scores (%)"); ax.set_xlim(0, max(vals) * 1.4)
    F.painel(ax, "(b)"); F.salvar(fig, "fig5_components")


def robustez(spearman50, municipal50, F):
    fig, axs = plt.subplots(1, 2, figsize=(13, 5))
    ax = axs[0]; sp = spearman50
    ax.hist(sp, bins=50, color="#a50f15", edgecolor="white", lw=.3)
    ax.axvline(sp.mean(), ls="--", c="k")
    ax.text(sp.mean(), ax.get_ylim()[1] * .92, f" mean = {sp.mean():.3f}\n min = {sp.min():.3f}", fontsize=9, va="top", ha="right")
    ax.set_xlabel("Spearman correlation between baseline and simulated rankings"); ax.set_ylabel("Number of simulations")
    F.painel(ax, "(a)")
    ax = axs[1]
    faixas = pd.cut(municipal50["distancia_corte"], [0, .5, 1, 2, 3, 5, 10, 100], include_lowest=True)
    g = municipal50.groupby(faixas, observed=True)["permanencia_classe"].agg(["mean", "size"])
    rot = ["≤0.5", "0.5–1", "1–2", "2–3", "3–5", "5–10", ">10"]
    ax.bar(range(len(g)), g["mean"] * 100, color="#ef3b2c", edgecolor="white")
    for i, (p, n) in enumerate(zip(g["mean"], g["size"])):
        ax.text(i, p * 100 + 1, f"{p * 100:.0f}%\n(n={n:,})", ha="center", fontsize=8)
    ax.set_xticks(range(len(g)), rot); ax.set_ylim(0, 118)
    ax.set_xlabel("Distance of baseline score to nearest class cutoff (index points)")
    ax.set_ylabel("Mean share of simulations keeping the original class (%)"); F.painel(ax, "(b)")
    F.salvar(fig, "fig6_robustness")


def hist_lorenz(df, F):
    fig, axs = plt.subplots(1, 2, figsize=(14, 5.5))
    ax = axs[0]; bins = np.linspace(0, 100, 41)
    for p in PT:
        ax.hist(df.loc[df["classe"] == p, "id5g"], bins=bins, color=COR[p], edgecolor="white", lw=.3)
    for t in cfg.CORTES:
        ax.axvline(t, ls="--", c="k", lw=1)
    ym = ax.get_ylim()[1]
    for x, p in zip((15, 40, 57.5, 72.5, 90), PT):
        ax.text(x, ym * 1.02, f"{NOME_EN[p]}\n({(df['classe'] == p).sum():,})", ha="center", va="bottom", fontsize=10)
    ax.text(.98, .78, f"Mean: {df['id5g'].mean():.2f}\nStd. dev.: {df['id5g'].std():.2f}", transform=ax.transAxes, ha="right")
    ax.set_xlabel("ID5G score"); ax.set_ylabel("Number of municipalities"); F.painel(ax, "(a)")
    ax = axs[1]
    cw, cx = _lorenz(df["id5g"], df["populacao"])
    ax.plot([0, 100], [0, 100], "k", lw=1.2, label="Perfect equality")
    ax.plot(cw, cx, "k", lw=1.3, label=f"Population-weighted ID5G (Gini = {_gini(cw, cx):.2f})")
    ax.fill_between(cw, cx, cw, color="#e6e6e6")
    ax.set_xlabel("Cumulative share of municipal population (%)"); ax.set_ylabel("Cumulative ID5G (%)")
    ax.legend(frameon=False, loc="upper left"); ax.set_xlim(0, 100); ax.set_ylim(0, 100); F.painel(ax, "(b)")
    F.salvar(fig, "figA1_hist_lorenz")


def componentes_dist(df, F):
    ordem = list(cfg.COMPONENTES)
    nomes = [COMP_EN[c] for c in ordem]
    fig, axs = plt.subplots(1, 2, figsize=(14, 5.5), gridspec_kw={"width_ratios": [1.25, 1]})
    ax = axs[0]
    for i, (c, n) in enumerate(zip(ordem, nomes)):
        ax.hist(df[c], bins=30, histtype="step", lw=2, color=CORES[i], label=f"{n} (mean {df[c].mean():.1f})")
    ax.set_xlabel("Component value (0–100)"); ax.set_ylabel("Number of municipalities"); ax.legend(frameon=False)
    F.painel(ax, "(a)")
    im = _heatmap(axs[1], df, ordem + ["id5g"], nomes + ["ID5G"])
    plt.colorbar(im, ax=axs[1], fraction=.046); F.painel(axs[1], "(b)")
    F.salvar(fig, "figA2_components")


def dispersao(df, F):
    fig, axs = plt.subplots(1, 2, figsize=(14, 5.5))
    for ax, x, rot in [(axs[0], "pib_per_capita", "GDP per capita (R$, log scale)"),
                       (axs[1], "densidade_populacional", "Population density (inhab/km², log scale)")]:
        for p in PT:
            s = df[df["classe"] == p]
            ax.scatter(s[x], s["id5g"], s=7, alpha=.45, color=COR[p], label=NOME_EN[p], lw=0)
        ax.set_xscale("log")
        r = df[[x, "id5g"]].corr(method="spearman").iloc[0, 1]
        ax.text(.03, .94, f"Spearman ρ = {r:.2f}", transform=ax.transAxes)
        ax.set_xlabel(rot); ax.set_ylabel("ID5G score")
    axs[0].legend(frameon=False, markerscale=3, loc="lower right")
    F.painel(axs[0], "(a)"); F.painel(axs[1], "(b)"); F.salvar(fig, "figA4_scatter")


def lorenz_pop_pib(df, F):
    fig, axs = plt.subplots(1, 2, figsize=(14, 5.5))
    ax = axs[0]
    ax.plot([0, 100], [0, 100], "k", lw=1.2, label="Perfect equality")
    for var, nome, ls in [("populacao", "Population", "-"), ("pib_total", "Total GDP", "--")]:
        cw, cx = _lorenz(df[var])
        ax.plot(cw, cx, "k", ls=ls, lw=1.3, label=f"{nome} (Gini = {_gini(cw, cx):.2f})")
    ax.fill_between(cw, cx, cw, color="#e6e6e6", alpha=.8)
    ax.set_xlabel("Cumulative share of municipalities (%)"); ax.set_ylabel("Cumulative share (%)")
    ax.legend(frameon=False, loc="upper left"); ax.set_xlim(0, 100); ax.set_ylim(0, 100); F.painel(ax, "(a)")
    ax = axs[1]
    cw, cx = _lorenz(df["id5g"], df["populacao"])
    ax.plot([0, 100], [0, 100], "k", lw=1.2, label="Perfect equality")
    ax.plot(cw, cx, "k", lw=1.3, label=f"Population-weighted ID5G (Gini = {_gini(cw, cx):.2f})")
    ax.fill_between(cw, cx, cw, color="#e6e6e6", alpha=.8)
    ax.set_xlabel("Cumulative share of municipal population (%)"); ax.set_ylabel("Cumulative ID5G (%)")
    ax.legend(frameon=False, loc="upper left"); ax.set_xlim(0, 100); ax.set_ylim(0, 100); F.painel(ax, "(b)")
    F.salvar(fig, "figA5_lorenz_pop_gdp")


def classes_cidades(df, F):
    fig, axs = plt.subplots(1, 2, figsize=(14, 5.5))
    g = df.groupby("classe", observed=False).agg(n=("cod_municipio", "size"), pop=("populacao", "sum"),
                                                 pib=("pib_total", "sum")).loc[PT]
    ax = axs[0]; x = np.arange(5); w = .27
    for k, (col, hatch) in enumerate([("n", ""), ("pop", "//"), ("pib", "xx")]):
        v = g[col] / g[col].sum() * 100
        ax.bar(x + (k - 1) * w, v, w, color=CORES, hatch=hatch, edgecolor="white")
        for xi, vi in zip(x + (k - 1) * w, v):
            ax.text(xi, vi + .8, f"{vi:.0f}", ha="center", fontsize=8)
    ax.set_xticks(x, EN); ax.set_ylabel("% of national total")
    ax.legend(handles=[Patch(fc="#ccc", hatch=h, ec="white", label=l) for h, l in
                       [("", "Municipalities"), ("//", "Population"), ("xx", "Total GDP")]], frameon=False)
    F.painel(ax, "(a)")
    ax = axs[1]
    top = df.nlargest(15, "populacao").iloc[::-1]
    ax.barh(top["municipio"] + " - " + top["uf"], top["populacao"] / 1e6, color=[COR[c] for c in top["classe"]])
    ax.set_xlabel("Population (millions) — color = readiness class"); F.painel(ax, "(b)")
    F.salvar(fig, "figA6_class_shares_cities")


def perfil_porte_classe(df, F):
    faixa = pd.cut(df["populacao"], FAIXAS, labels=FAIXA_EN)
    fig, axs = plt.subplots(1, 2, figsize=(14, 5.5))
    ax = axs[0]
    bp = ax.boxplot([df.loc[faixa == f, "id5g"] for f in FAIXA_EN], patch_artist=True, showfliers=False,
                    medianprops=dict(color="black"))
    for f, b in zip(FAIXA_EN, bp["boxes"]):
        b.set_facecolor(_cor_do_escore(df.loc[faixa == f, "id5g"].median())); b.set_edgecolor("#444")
    ax.set_xticks(range(1, 8), FAIXA_EN, rotation=30)
    ax.set_xlabel("Municipal population bracket (thousand inhabitants)"); ax.set_ylabel("ID5G score"); F.painel(ax, "(a)")
    ax = axs[1]
    ordem = list(cfg.COMPONENTES)
    perfil = df.groupby("classe", observed=False)[ordem].mean().loc[PT]
    for p in PT:
        ax.plot([COMP_EN[c] for c in ordem], perfil.loc[p], marker="o", color=COR[p], lw=2, label=NOME_EN[p])
    ax.set_ylabel("Component mean"); ax.legend(frameon=False, loc="center left", bbox_to_anchor=(1.0, 0.5))
    plt.setp(ax.get_xticklabels(), rotation=25)
    F.painel(ax, "(b)"); F.salvar(fig, "figA7_bracket_profile")


def gerar_todas(df, R, rob50, spearman50, municipal50, saida=cfg.FIGURES):
    F = _Figura(saida)
    mapa(df, F); distribuicao(df, R, F); estados_regioes(df, R, F); porte(df, F)
    componentes(df, rob50, F); robustez(spearman50, municipal50, F)
    hist_lorenz(df, F); componentes_dist(df, F); dispersao(df, F); lorenz_pop_pib(df, F)
    classes_cidades(df, F); perfil_porte_classe(df, F)
    return sorted(p.name for p in Path(saida).iterdir())
