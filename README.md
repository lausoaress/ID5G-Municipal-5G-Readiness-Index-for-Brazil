# ID5G – Índice Territorial de Prontidão para o 5G

Código e dados para reproduzir o artigo **"Desigualdade territorial e prontidão para o 5G nos municípios brasileiros: um indicador composto em escala municipal com análise de sensibilidade dos pesos"**, submetido à *Telecommunications Policy*.

O ID5G resume, em uma escala de 0 a 100, as condições econômicas, demográficas, geográficas e de infraestrutura digital associadas à expansão do 5G nos 5.570 municípios brasileiros. O repositório reproduz o índice, a análise de robustez dos pesos, todos os números citados no texto, as tabelas do material suplementar e as figuras.

## Início rápido

Requer Python 3.9 ou superior.

```bash
git clone <URL-DO-REPOSITORIO>
cd <pasta-do-repositorio>
python -m venv .venv
source .venv/bin/activate        # no Windows: .venv\Scripts\activate
pip install -r requirements.txt
python run_all.py
```

A execução completa leva cerca de 1 minuto. Os resultados são gravados em `data/processed/` e `results/`.

## Estrutura

```
.
├── data/
│   ├── raw/
│   │   ├── ibge/        Censo 2022 (SIDRA 4714) e PIB dos Municípios 2022 (SIDRA 5938)
│   │   └── anatel/      acessos de banda larga fixa e de telefonia móvel 4G/5G por município, dez./2022
│   ├── external/
│   │   └── malha_ibge/  malhas municipal e estadual do IBGE (GeoJSON), usadas só no mapa
│   └── processed/       gerado: base municipal e ID5G por município
├── results/             gerado: números do artigo, tabelas, robustez e figuras
├── dashboard/           painel web estático para explorar os resultados (opcional)
├── scripts/             etapas do pipeline, numeradas na ordem de execução
├── src/id5g/            código do índice (parâmetros, dados, índice, robustez, estatísticas, figuras)
├── run_all.py           executa todas as etapas
├── requirements.txt
└── CITATION.cff
```

## Pipeline

| Etapa | Script | Entrada | Saída |
|---|---|---|---|
| 1. Base municipal | `scripts/01_build_dataset.py` | `data/raw/` | `data/processed/base_municipal_2022.csv` |
| 2. Índice | `scripts/02_compute_index.py` | base municipal | `data/processed/id5g_municipios.csv` |
| 3. Robustez | `scripts/03_robustness.py` | ID5G por município | `results/robustness/` |
| 4. Números e tabelas | `scripts/04_article_numbers.py` | ID5G e robustez | `results/article_numbers.json`, `results/tables/` |
| 5. Figuras | `scripts/05_figures.py` | resultados anteriores | `results/figures/` |
| 6. Relatório técnico | `scripts/06_technical_report.py` | resultados anteriores | `results/relatorio_tecnico_id5g.pdf` |
| 7. Painel (opcional) | `scripts/07_dashboard_data.py` | ID5G, números do artigo e relatório | `dashboard/data.json` |

Cada etapa pode ser executada separadamente, por exemplo `python scripts/03_robustness.py`.

### Painel interativo

O diretório `dashboard/` contém um painel web estático (HTML, CSS e JavaScript, sem dependências) para consultar o índice por município, comparar estados, ver as figuras e a metodologia. Depois de executar o pipeline, sirva a raiz do repositório e abra o painel no navegador:

```bash
python -m http.server 8000
# acesse http://localhost:8000/dashboard/
```

O painel lê `dashboard/data.json`, gerado pela etapa 7, e as figuras de `results/figures/`. Na aba Dados, ele oferece o CSV por município e o relatório técnico em PDF gerado pela etapa 6, com a data e a hora de geração. Para emitir uma nova versão do relatório, execute `python scripts/06_technical_report.py` e recarregue o painel. O painel não altera nenhum resultado.

## Metodologia

Os parâmetros ficam todos em `src/id5g/config.py`.

**Componentes.** Cada componente usa uma única variável, sem dupla contagem:

| Componente | Variável | Fonte | Peso |
|---|---|---|---|
| Econômico | PIB per capita | IBGE, PIB dos Municípios 2022 e Censo 2022 | 0,45 |
| População | população residente | IBGE, Censo 2022 | 0,15 |
| Densidade | habitantes por km² | IBGE, Censo 2022 | 0,15 |
| Banda larga fixa | acessos por 100 habitantes | Anatel, dez./2022 | 0,125 |
| Móvel 4G/5G | acessos por 100 habitantes | Anatel, dez./2022 | 0,125 |

**Normalização.** Cada variável é winsorizada nos percentis 10 e 90 e reescalada para 0 a 100 (min–max nos limites winsorizados). Os componentes e o índice são arredondados a duas casas decimais.

**Classes.** Intervalos fechados à esquerda, [a, b): Muito Baixa (0 a < 30), Baixa (30 a < 50), Média (50 a < 65), Alta (65 a < 80) e Muito Alta (80 a 100).

**Robustez.** 10.000 vetores de pesos são sorteados de uma distribuição de Dirichlet com parâmetros α = κ·w₀, centrada nos pesos-base w₀, com κ = 50 na especificação principal e κ = 20 e 100 na análise de sensibilidade. Em cada sorteio, o índice é recalculado para todos os municípios. A semente é fixa (`SEMENTE = 2024`). Nos rankings, empates são desfeitos pela população. A contribuição de cada peso para a variância do escore é obtida pela decomposição analítica Var(sᵢ) = 1/(κ+1) · Σₖ w₀ₖ (cᵢₖ − sᵢ)².

## Dados

**IBGE.** População, área territorial e densidade do Censo 2022 (SIDRA, tabela 4714, variáveis 93, 6318 e 614) e PIB a preços correntes dos Municípios 2022 (SIDRA, tabela 5938, variável 37, em mil reais). Os arquivos em `data/raw/ibge/` guardam a extração feita em 20/11/2026. Para consultar o SIDRA de novo:

```bash
python scripts/01_build_dataset.py --baixar-ibge
```

**Anatel.** Acessos por município em dezembro de 2022, do portal de Dados Abertos da Anatel:

- `acessos_banda_larga_fixa_dez2022.csv`: banda larga fixa, produto Internet (arquivo de origem `Acessos_Banda_Larga_Fixa_2022.csv`), 44,08 milhões de acessos;
- `acessos_movel_4g5g_dez2022.csv`: telefonia móvel nas tecnologias 4G e 5G, modalidades voz e dados e somente dados, excluídos os acessos máquina a máquina (M2M) e os pontos de serviço (arquivo de origem `Acessos_Telefonia_Movel_2022_2S_Colunas.csv`), 188,9 milhões de acessos.

Os acessos medem linhas em uso, e não a área geográfica coberta pelo sinal. Municípios sem registro na Anatel recebem zero acessos.

**Malhas.** `data/external/malha_ibge/` contém as malhas municipal e estadual da API de malhas do IBGE, usadas apenas para desenhar o mapa.

### Dicionário do arquivo `data/processed/id5g_municipios.csv`

| Coluna | Descrição |
|---|---|
| `cod_municipio`, `municipio`, `uf`, `regiao` | código IBGE (7 dígitos), nome, UF e macrorregião |
| `capital` | `True` para as 27 capitais |
| `populacao`, `area_km2`, `densidade_populacional` | Censo 2022 |
| `pib_total`, `pib_per_capita` | PIB 2022 (mil R$) e PIB per capita (R$) |
| `acessos_bl_fixa`, `acessos_4g5g` | acessos da Anatel, dez./2022 |
| `bl_fixa_por_100hab`, `movel_4g5g_por_100hab` | acessos por 100 habitantes |
| `comp_economico`, `comp_populacao`, `comp_densidade`, `comp_banda_larga_fixa`, `comp_movel_4g5g` | componentes (0–100) |
| `id5g` | índice (0–100) |
| `classe` | Muito Baixa, Baixa, Média, Alta ou Muito Alta |

## Resultados e correspondência com o artigo

| Arquivo | Conteúdo no artigo |
|---|---|
| `results/article_numbers.json` | números citados nas Seções 4.1 a 4.4 e no resumo |
| `results/tables/tabela_S1_pesos_componentes.csv` | Tabela S1 |
| `results/tables/tabela_S2_classes.csv` | Tabela S2 |
| `results/tables/tabela_S3_robustez_por_classe.csv` | Tabela S3 |
| `results/tables/tabela_S4_sensibilidade_kappa.csv` | Tabela S4 |
| `results/robustness/robustez_municipal_kappa*.csv` | permanência na classe, intervalos de 90% e coeficiente de variação por município |
| `results/figures/fig1_map_id5g.png` | mapa das classes |
| `results/figures/fig2_distribution.png` … `figA7_bracket_profile.png` | demais figuras do artigo e do material suplementar |

Os resultados descritivos (distribuição, classes, regiões, capitais, porte populacional, Gini e correlações) e a decomposição da variância são determinísticos e reproduzem os valores do artigo; a única diferença é de arredondamento na mediana (31,72 aqui; 31,73 no artigo). Os resultados da simulação de Monte Carlo são idênticos entre execuções deste repositório, graças à semente fixa, e coincidem com os do artigo dentro da variação entre sorteios (por exemplo, Spearman médio de 0,991 nos dois casos; mínimo de 0,908 aqui e 0,917 no artigo).

## Como citar

Até a publicação, cite o artigo como manuscrito submetido e este repositório pelo DOI do Zenodo:

> de Oliveira Silva, J., de Santana Vasconcelos, D., Soares da Silva, L., & Travassos, X. L. (2026). *ID5G – Índice Territorial de Prontidão para o 5G nos municípios brasileiros (código e dados)* (Versão 1.0.0) [Software]. Zenodo. https://doi.org/[DOI]

Os metadados de citação estão em `CITATION.cff`.

## Licença

[A definir pelos autores.]

## Contato

Julia de Oliveira Silva (autora correspondente) – [e-mail]
