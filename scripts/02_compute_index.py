"""Etapa 2 – calcula os componentes, o ID5G e as classes de cada município."""
import _bootstrap  # noqa: F401
from id5g import config as cfg
from id5g.index import calcular_id5g
from id5g.io import ler_municipios

base = ler_municipios(cfg.BASE_MUNICIPAL)
df = calcular_id5g(base)
df.to_csv(cfg.ID5G_MUNICIPAL, index=False)
print(f"ID5G médio: {df.id5g.mean():.2f} -> {cfg.ID5G_MUNICIPAL.relative_to(cfg.ROOT)}")
print(df["classe"].value_counts().reindex(cfg.CLASSES).to_string())
