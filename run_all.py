"""Reproduz o projeto inteiro: base -> índice -> robustez -> números do artigo -> figuras -> relatório -> painel."""
import subprocess
import sys
from pathlib import Path

ETAPAS = ["01_build_dataset.py", "02_compute_index.py", "03_robustness.py",
          "04_article_numbers.py", "05_figures.py",
          "06_technical_report.py", "07_dashboard_data.py"]
scripts = Path(__file__).resolve().parent / "scripts"
for etapa in ETAPAS:
    print(f"\n=== {etapa} ===", flush=True)
    subprocess.run([sys.executable, str(scripts / etapa), *(sys.argv[1:] if etapa.startswith("01") else [])], check=True)
print("\nConcluído. Resultados em results/.")
