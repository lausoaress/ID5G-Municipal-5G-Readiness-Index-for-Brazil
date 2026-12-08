"""Parâmetros do ID5G, exatamente como descritos no artigo.

Todas as escolhas metodológicas ficam centralizadas aqui: componentes, pesos,
normalização, pontos de corte das classes e parâmetros da simulação de Monte Carlo.
"""
from pathlib import Path

# ---------------------------------------------------------------------------
# Caminhos
# ---------------------------------------------------------------------------
ROOT = Path(__file__).resolve().parents[2]
DATA_RAW = ROOT / "data" / "raw"
DATA_EXTERNAL = ROOT / "data" / "external"
DATA_PROCESSED = ROOT / "data" / "processed"
RESULTS = ROOT / "results"
FIGURES = RESULTS / "figures"
TABLES = RESULTS / "tables"

IBGE_CENSO = DATA_RAW / "ibge" / "censo2022_sidra4714.csv"
IBGE_PIB = DATA_RAW / "ibge" / "pib_municipios2022_sidra5938.csv"
ANATEL_FIXA = DATA_RAW / "anatel" / "acessos_banda_larga_fixa_dez2022.csv"
ANATEL_MOVEL = DATA_RAW / "anatel" / "acessos_movel_4g5g_dez2022.csv"
MALHA_DIR = DATA_EXTERNAL / "malha_ibge"

BASE_MUNICIPAL = DATA_PROCESSED / "base_municipal_2022.csv"
ID5G_MUNICIPAL = DATA_PROCESSED / "id5g_municipios.csv"

# ---------------------------------------------------------------------------
# Coleta
# ---------------------------------------------------------------------------
ANO_REFERENCIA = 2022
SIDRA_URL = "https://apisidra.ibge.gov.br/values"
SIDRA_CENSO = "t/4714/n6/all/v/93,6318,614/p/2022"   # população, área (km²), densidade
SIDRA_PIB = "t/5938/n6/all/v/37/p/2022"              # PIB a preços correntes (mil R$)

# ---------------------------------------------------------------------------
# Índice
# ---------------------------------------------------------------------------
# Cada componente usa uma única variável (sem dupla contagem).
# Ordem fixa: é a ordem dos pesos e das colunas da simulação.
COMPONENTES = {
    "comp_economico": "pib_per_capita",
    "comp_populacao": "populacao",
    "comp_densidade": "densidade_populacional",
    "comp_banda_larga_fixa": "bl_fixa_por_100hab",
    "comp_movel_4g5g": "movel_4g5g_por_100hab",
}
PESOS = {
    "comp_economico": 0.45,
    "comp_populacao": 0.15,
    "comp_densidade": 0.15,
    "comp_banda_larga_fixa": 0.125,
    "comp_movel_4g5g": 0.125,
}
WINSOR_INFERIOR = 0.10   # percentil 10
WINSOR_SUPERIOR = 0.90   # percentil 90
CASAS_DECIMAIS = 2       # componentes e índice são arredondados a 2 casas

# Classes em intervalos [a, b): o limite inferior pertence à classe.
CORTES = [30, 50, 65, 80]
CLASSES = ["Muito Baixa", "Baixa", "Média", "Alta", "Muito Alta"]

# ---------------------------------------------------------------------------
# Robustez (Monte Carlo com pesos de Dirichlet centrados nos pesos-base)
# ---------------------------------------------------------------------------
KAPPA_BASE = 50
KAPPAS = (20, 50, 100)
N_SIMULACOES = 10_000
N_AMOSTRA_INTERVALOS = 2_000   # simulações sorteadas para os intervalos empíricos de 90%
SEMENTE = 2024

# ---------------------------------------------------------------------------
# Auxiliares territoriais
# ---------------------------------------------------------------------------
REGIOES = {
    **{u: "Norte" for u in "AC AM AP PA RO RR TO".split()},
    **{u: "Nordeste" for u in "AL BA CE MA PB PE PI RN SE".split()},
    **{u: "Centro-Oeste" for u in "DF GO MS MT".split()},
    **{u: "Sudeste" for u in "ES MG RJ SP".split()},
    **{u: "Sul" for u in "PR RS SC".split()},
}
UF_POR_CODIGO = {
    "11": "RO", "12": "AC", "13": "AM", "14": "RR", "15": "PA", "16": "AP", "17": "TO",
    "21": "MA", "22": "PI", "23": "CE", "24": "RN", "25": "PB", "26": "PE", "27": "AL",
    "28": "SE", "29": "BA", "31": "MG", "32": "ES", "33": "RJ", "35": "SP", "41": "PR",
    "42": "SC", "43": "RS", "50": "MS", "51": "MT", "52": "GO", "53": "DF",
}
CAPITAIS = [
    "1100205", "1200401", "1302603", "1400100", "1501402", "1600303", "1721000", "2111300",
    "2211001", "2304400", "2408102", "2507507", "2611606", "2704302", "2800308", "2927408",
    "3106200", "3205309", "3304557", "3550308", "4106902", "4205407", "4314902", "5002704",
    "5103403", "5208707", "5300108",
]
