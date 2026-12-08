"""Etapa 6 – gera o relatório técnico em PDF (results/relatorio_tecnico_id5g.pdf), com data e hora de geração."""
import _bootstrap  # noqa: F401
from id5g import config as cfg
from id5g.report import SAIDA, gerar

meta = gerar()
print(f"{SAIDA.relative_to(cfg.ROOT)} gerado em {meta['quando']} ({meta['id']})")
