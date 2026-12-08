"""Montagem da base municipal (IBGE + Anatel).

Por padrão, a base é montada a partir dos arquivos em ``data/raw``, que guardam as
consultas ao SIDRA feitas em 20/11/2026 e os acessos da Anatel agregados por município.
Com ``baixar_ibge=True``, população, área e PIB são consultados de novo na API do SIDRA.
"""
from __future__ import annotations

import pandas as pd

from . import config as cfg

MIN_MUNICIPIOS = 5500


def _codigo(serie: pd.Series) -> pd.Series:
    return serie.astype(str).str.zfill(7)


def _sidra(caminho: str, timeout: int = 240) -> pd.DataFrame:
    """Consulta a API do SIDRA e devolve as linhas de dados (sem a linha de cabeçalho)."""
    import requests

    resp = requests.get(f"{cfg.SIDRA_URL}/{caminho}", timeout=timeout)
    resp.raise_for_status()
    dados = resp.json()
    if len(dados) < 2:
        raise RuntimeError(f"SIDRA sem dados para: {caminho}")
    df = pd.DataFrame(dados[1:])
    df["cod_municipio"] = _codigo(df["D1C"])
    df["V"] = pd.to_numeric(df["V"], errors="coerce")  # '...', '-' e 'X' viram NaN
    return df


def baixar_censo() -> pd.DataFrame:
    """Censo 2022 (SIDRA 4714): população residente, área territorial e densidade."""
    raw = _sidra(cfg.SIDRA_CENSO)
    larg = raw.pivot_table(index="cod_municipio", columns="D2C", values="V", aggfunc="first")
    larg = larg.rename(columns={"93": "populacao", "6318": "area_km2", "614": "densidade_populacional"})
    nomes = raw.drop_duplicates("cod_municipio").set_index("cod_municipio")["D1N"].rename("municipio")
    df = larg.join(nomes).reset_index()
    df["uf"] = df["cod_municipio"].str[:2].map(cfg.UF_POR_CODIGO)
    df["municipio"] = df["municipio"].str.replace(r" - [A-Z]{2}$", "", regex=True)
    return df[["cod_municipio", "municipio", "uf", "populacao", "area_km2", "densidade_populacional"]]


def baixar_pib() -> pd.DataFrame:
    """PIB dos Municípios 2022 (SIDRA 5938, variável 37), em mil reais correntes."""
    raw = _sidra(cfg.SIDRA_PIB)
    df = raw.rename(columns={"V": "pib_total"})[["cod_municipio", "pib_total"]]
    return df.dropna().drop_duplicates("cod_municipio")


def ler_ibge() -> tuple[pd.DataFrame, pd.DataFrame]:
    censo = pd.read_csv(cfg.IBGE_CENSO, dtype={"cod_municipio": str})
    pib = pd.read_csv(cfg.IBGE_PIB, dtype={"cod_municipio": str})
    return censo, pib


def ler_anatel() -> tuple[pd.DataFrame, pd.DataFrame]:
    fixa = pd.read_csv(cfg.ANATEL_FIXA, dtype={"cod_municipio": str})
    movel = pd.read_csv(cfg.ANATEL_MOVEL, dtype={"cod_municipio": str})
    for df in (fixa, movel):
        df["cod_municipio"] = _codigo(df["cod_municipio"])
    return fixa, movel


def montar_base(baixar_ibge: bool = False) -> pd.DataFrame:
    """Junta Censo, PIB e acessos da Anatel em uma linha por município."""
    if baixar_ibge:
        censo, pib = baixar_censo(), baixar_pib()
    else:
        censo, pib = ler_ibge()
    censo = censo[(censo.populacao > 0) & (censo.area_km2 > 0)]
    fixa, movel = ler_anatel()

    df = censo.merge(pib, on="cod_municipio", how="inner")
    df = df.merge(fixa, on="cod_municipio", how="left").merge(movel, on="cod_municipio", how="left")
    if len(df) < MIN_MUNICIPIOS:
        raise RuntimeError(f"Base com apenas {len(df)} municípios; verifique as entradas.")

    # Município sem registro na Anatel = zero acessos.
    df["acessos_bl_fixa"] = df["acessos_bl_fixa"].fillna(0)
    df["acessos_4g5g"] = df["acessos_4g5g"].fillna(0)

    # PIB em mil reais -> per capita em reais.
    df["pib_per_capita"] = df["pib_total"] * 1000 / df["populacao"]
    df["bl_fixa_por_100hab"] = df["acessos_bl_fixa"] / df["populacao"] * 100
    df["movel_4g5g_por_100hab"] = df["acessos_4g5g"] / df["populacao"] * 100
    df["regiao"] = df["uf"].map(cfg.REGIOES)
    df["capital"] = df["cod_municipio"].isin(cfg.CAPITAIS)
    return df.sort_values("cod_municipio").reset_index(drop=True)
