"""Etapa 1 – monta a base municipal (IBGE + Anatel).

Uso:
    python scripts/01_build_dataset.py              # usa os dados de data/raw (padrão)
    python scripts/01_build_dataset.py --baixar-ibge  # consulta o SIDRA de novo
"""
import argparse

import _bootstrap  # noqa: F401
from id5g import config as cfg
from id5g.data import montar_base

parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
parser.add_argument("--baixar-ibge", action="store_true", help="consulta população, área e PIB na API do SIDRA")
args = parser.parse_args()

base = montar_base(baixar_ibge=args.baixar_ibge)
cfg.DATA_PROCESSED.mkdir(parents=True, exist_ok=True)
base.to_csv(cfg.BASE_MUNICIPAL, index=False)
print(f"{len(base)} municípios -> {cfg.BASE_MUNICIPAL.relative_to(cfg.ROOT)}")
print(f"acessos de banda larga fixa: {base.acessos_bl_fixa.sum() / 1e6:.2f} mi; móveis 4G/5G: {base.acessos_4g5g.sum() / 1e6:.1f} mi")
