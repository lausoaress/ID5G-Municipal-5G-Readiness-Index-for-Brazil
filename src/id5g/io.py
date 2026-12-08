"""Leitura e gravação de resultados."""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd


def _limpar(obj):
    if isinstance(obj, dict):
        return {str(k): _limpar(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [_limpar(v) for v in obj]
    if isinstance(obj, (np.integer,)):
        return int(obj)
    if isinstance(obj, (np.floating, float)):
        return None if np.isnan(obj) else round(float(obj), 6)
    if isinstance(obj, (np.bool_,)):
        return bool(obj)
    return obj


def salvar_json(obj, caminho: Path) -> None:
    Path(caminho).parent.mkdir(parents=True, exist_ok=True)
    with open(caminho, "w", encoding="utf-8") as f:
        json.dump(_limpar(obj), f, ensure_ascii=False, indent=2)


def ler_json(caminho: Path):
    with open(caminho, encoding="utf-8") as f:
        return json.load(f)


def ler_municipios(caminho: Path) -> pd.DataFrame:
    from . import config as cfg

    df = pd.read_csv(caminho, dtype={"cod_municipio": str})
    if "classe" in df:
        df["classe"] = pd.Categorical(df["classe"], categories=cfg.CLASSES, ordered=True)
    return df
