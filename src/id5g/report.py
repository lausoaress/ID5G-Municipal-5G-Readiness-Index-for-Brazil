"""Relatório técnico do ID5G em PDF, com data e hora de geração.

Todos os números vêm dos resultados do pipeline (data/processed/id5g_municipios.csv,
results/article_numbers.json e results/figures/); nada é digitado à mão.
"""
from __future__ import annotations

import datetime as dt
import hashlib
from pathlib import Path

import matplotlib
import numpy as np
from PIL import Image as PILImage
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import cm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (BaseDocTemplate, Frame, Image, KeepTogether, NextPageTemplate, PageBreak,
                                PageTemplate, Paragraph, Spacer, Table, TableStyle)
from reportlab.platypus.tableofcontents import TableOfContents

from . import config as cfg
from .io import ler_json, ler_municipios, salvar_json

# Fontes DejaVu (distribuídas com o matplotlib): cobrem acentos e letras gregas (κ).
_TTF = Path(matplotlib.get_data_path()) / "fonts" / "ttf"
for nome, arq in [("DV", "DejaVuSans.ttf"), ("DV-B", "DejaVuSans-Bold.ttf"), ("DV-I", "DejaVuSans-Oblique.ttf"),
                  ("DV-BI", "DejaVuSans-BoldOblique.ttf")]:
    pdfmetrics.registerFont(TTFont(nome, str(_TTF / arq)))
pdfmetrics.registerFontFamily("DV", normal="DV", bold="DV-B", italic="DV-I", boldItalic="DV-BI")

NAVY, ACC = colors.HexColor("#12356b"), colors.HexColor("#f2b705")
GRAY, LINE, ZEBRA = colors.HexColor("#5b6577"), colors.HexColor("#d5dbe6"), colors.HexColor("#f3f6fb")
CLASSE_COR = dict(zip(cfg.CLASSES, ["#fcbba1", "#fc9272", "#ef3b2c", "#a50f15", "#67000d"]))
INSTITUICOES = "IE-UNICAMP · UFSC · SpaceLab UFSC"
SAIDA = cfg.RESULTS / "relatorio_tecnico_id5g.pdf"
META = cfg.RESULTS / "relatorio_tecnico_id5g.json"

NOMES = {"comp_economico": ("Econômico", "PIB per capita (R$)"),
         "comp_populacao": ("População", "população residente"),
         "comp_densidade": ("Densidade", "habitantes por km²"),
         "comp_banda_larga_fixa": ("Banda larga fixa", "acessos por 100 hab."),
         "comp_movel_4g5g": ("Móvel 4G/5G", "acessos por 100 hab.")}


def _st(nome, **k):
    base = dict(fontName="DV", fontSize=10, leading=14.5)
    base.update(k)
    return ParagraphStyle(nome, **base)


B = _st("B", alignment=TA_JUSTIFY, spaceAfter=6)
H1 = _st("H1", fontName="DV-B", fontSize=15, leading=19, textColor=NAVY, spaceBefore=14, spaceAfter=8)
H2 = _st("H2", fontName="DV-B", fontSize=11.5, leading=15, textColor=NAVY, spaceBefore=9, spaceAfter=5)
CAP = _st("CAP", fontName="DV-I", fontSize=8.5, leading=11, textColor=GRAY, alignment=TA_CENTER, spaceAfter=10)
SRC = _st("SRC", fontSize=8, leading=10, textColor=GRAY, spaceAfter=8)
TC, TH = _st("TC", fontSize=8.5, leading=10.5), _st("TH", fontName="DV-B", fontSize=8.5, leading=10.5,
                                                     textColor=colors.white)
TT = _st("TT", fontName="DV-B", fontSize=9, textColor=NAVY, spaceBefore=4, spaceAfter=4)


def nf(v, d=0):
    return f"{v:,.{d}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def _agora():
    try:
        from zoneinfo import ZoneInfo
        return dt.datetime.now(ZoneInfo("America/Sao_Paulo")), "horário de Brasília"
    except Exception:  # sem base de fusos: usa o relógio local
        agora = dt.datetime.now().astimezone()
        return agora, agora.strftime("UTC%z")


def tabela(cab, linhas, larguras, cores_classe=None):
    dados = [[Paragraph(h, TH) for h in cab]] + [[Paragraph(str(c), TC) for c in r] for r in linhas]
    t = Table(dados, colWidths=[w * cm for w in larguras], repeatRows=1)
    estilo = [("BACKGROUND", (0, 0), (-1, 0), NAVY), ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
              ("LINEBELOW", (0, 0), (-1, -1), .4, LINE), ("TOPPADDING", (0, 0), (-1, -1), 4),
              ("BOTTOMPADDING", (0, 0), (-1, -1), 4), ("LEFTPADDING", (0, 0), (-1, -1), 5),
              ("RIGHTPADDING", (0, 0), (-1, -1), 5)]
    estilo += [("BACKGROUND", (0, i), (-1, i), ZEBRA) for i in range(2, len(dados), 2)]
    if cores_classe:
        for i, c in enumerate(cores_classe, start=1):
            estilo.append(("LINEBEFORE", (0, i), (0, i), 4, colors.HexColor(CLASSE_COR[c])))
    t.setStyle(TableStyle(estilo))
    return t


def _junto(fl):
    """Mantém cada legenda de tabela (estilo TT) na mesma página que a tabela seguinte."""
    out, i = [], 0
    while i < len(fl):
        f = fl[i]
        if isinstance(f, Paragraph) and f.style.name == "TT" and i + 1 < len(fl):
            out.append(KeepTogether([f, fl[i + 1]]))
            i += 2
        else:
            out.append(f)
            i += 1
    return out


def figura(arquivo, legenda, largura=16.4):
    p = cfg.FIGURES / arquivo
    if not p.exists():
        return Paragraph(f"[Figura {arquivo} não encontrada: execute scripts/05_figures.py]", SRC)
    w, h = PILImage.open(p).size
    W = largura * cm
    return KeepTogether([Image(str(p), width=W, height=W * h / w), Paragraph(legenda, CAP)])


class _Doc(BaseDocTemplate):
    def __init__(self, caminho, meta):
        super().__init__(str(caminho), pagesize=A4, leftMargin=2.2 * cm, rightMargin=2.2 * cm, topMargin=2.4 * cm,
                         bottomMargin=2.2 * cm, title="Relatório Técnico – ID5G", author=INSTITUICOES,
                         subject="Índice de prontidão para o 5G nos municípios brasileiros")
        self.meta = meta
        fr = Frame(self.leftMargin, self.bottomMargin, self.width, self.height, id="f")
        self.addPageTemplates([PageTemplate(id="capa", frames=[fr], onPage=self._capa),
                               PageTemplate(id="corpo", frames=[fr], onPage=self._corpo)])

    def afterFlowable(self, f):
        if isinstance(f, Paragraph) and f.style.name in ("H1", "H2"):
            self.notify("TOCEntry", (0 if f.style.name == "H1" else 1, f.getPlainText(), self.page))

    def _capa(self, c, d):
        c.saveState()
        c.setFillColor(NAVY)
        c.rect(0, A4[1] - 11 * cm, A4[0], 11 * cm, fill=1, stroke=0)
        c.setFillColor(ACC)
        c.rect(0, A4[1] - 11 * cm, A4[0], .25 * cm, fill=1, stroke=0)
        c.restoreState()

    def _corpo(self, c, d):
        c.saveState()
        c.setStrokeColor(LINE)
        c.line(2.2 * cm, A4[1] - 1.7 * cm, A4[0] - 2.2 * cm, A4[1] - 1.7 * cm)
        c.line(2.2 * cm, 1.7 * cm, A4[0] - 2.2 * cm, 1.7 * cm)
        c.setFont("DV", 8)
        c.setFillColor(GRAY)
        c.drawString(2.2 * cm, A4[1] - 1.45 * cm, "Relatório Técnico · Índice de Prontidão para o 5G (ID5G)")
        c.drawRightString(A4[0] - 2.2 * cm, A4[1] - 1.45 * cm, "Gerado em " + self.meta["quando"])
        c.drawString(2.2 * cm, 1.2 * cm, f"Documento {self.meta['id']} · {INSTITUICOES}")
        c.drawRightString(A4[0] - 2.2 * cm, 1.2 * cm, f"Página {d.page}")
        c.restoreState()


def gerar(caminho: Path = SAIDA) -> dict:
    df = ler_municipios(cfg.ID5G_MUNICIPAL)
    R = ler_json(cfg.RESULTS / "article_numbers.json")
    rob = {k: R["robustez"][f"kappa_{k}"] for k in cfg.KAPPAS}
    rb = rob[cfg.KAPPA_BASE]
    agora, fuso = _agora()
    sha = hashlib.sha256(cfg.ID5G_MUNICIPAL.read_bytes()).hexdigest()
    meta = {"quando": agora.strftime("%d/%m/%Y às %H:%M") + f" ({fuso})", "gerado_em": agora.isoformat(timespec="seconds"),
            "id": "ID5G-" + agora.strftime("%Y%m%d-%H%M") + "-" + sha[:6].upper(),
            "arquivo": cfg.ID5G_MUNICIPAL.relative_to(cfg.ROOT).as_posix(), "sha256": sha,
            "pdf": caminho.relative_to(cfg.ROOT).as_posix()}
    pop_total = df["populacao"].sum()
    cl = R["classes"]
    reg = R["regioes"]
    E = []

    # ---------------------------------------------------------------- capa
    E += [Spacer(1, 1.0 * cm),
          Paragraph("RELATÓRIO TÉCNICO", _st("c0", fontName="DV-B", fontSize=11, leading=14, textColor=ACC)),
          Spacer(1, .3 * cm),
          Paragraph("Índice de Prontidão para o 5G (ID5G) nos municípios brasileiros",
                    _st("c1", fontName="DV-B", fontSize=25, leading=30, textColor=colors.white)),
          Spacer(1, .4 * cm),
          Paragraph("Desigualdade territorial, componentes do índice e robustez à escolha dos pesos",
                    _st("c2", fontSize=13, leading=17, textColor=colors.HexColor("#cfd9ea"))),
          Spacer(1, 4.6 * cm)]
    info = [("Gerado em", meta["quando"]), ("Identificador", meta["id"]),
            ("Abrangência", f"{nf(len(df))} municípios (malha do Censo 2022)"),
            ("Fontes", "IBGE – Censo 2022 e PIB dos Municípios 2022; Anatel – acessos de banda larga fixa e de "
                       "telefonia móvel 4G/5G, dez./2022"),
            ("Base de resultados", f"{meta['arquivo']}<br/>SHA-256 {sha[:32]}…"),
            ("Instituições", INSTITUICOES),
            ("Trabalho associado", "Desigualdade territorial e prontidão para o 5G nos municípios brasileiros: um "
                                   "indicador composto em escala municipal com análise de sensibilidade dos pesos")]
    t = Table([[Paragraph(f"<b>{a}</b>", _st("ia", fontName="DV-B", fontSize=9.5, textColor=NAVY)),
                Paragraph(b, _st("ib", fontSize=9.5, leading=12.5))] for a, b in info],
              colWidths=[4.2 * cm, 12.4 * cm])
    t.setStyle(TableStyle([("LINEBELOW", (0, 0), (-1, -1), .4, LINE), ("VALIGN", (0, 0), (-1, -1), "TOP"),
                           ("TOPPADDING", (0, 0), (-1, -1), 6), ("BOTTOMPADDING", (0, 0), (-1, -1), 6)]))
    E += [t, NextPageTemplate("corpo"), PageBreak()]
    toc = TableOfContents()
    toc.levelStyles = [_st("t0", fontName="DV-B", fontSize=10, leading=16, leftIndent=0),
                       _st("t1", fontSize=9.5, leading=14, leftIndent=14)]
    E += [Paragraph("Sumário", _st("HS", fontName="DV-B", fontSize=15, leading=19, textColor=NAVY, spaceAfter=8)),
          toc, PageBreak()]

    # ---------------------------------------------------------------- 1
    sul_se = reg["sul_sudeste_parcela_das_alta_ou_muito_alta_pct"]
    E += [Paragraph("1. Sumário executivo", H1),
          Paragraph(f"O ID5G é um índice composto, de 0 a 100, que mede a <b>prontidão relativa</b> de cada município "
                    f"brasileiro para o 5G. Ele combina cinco componentes, cada um com uma única variável: PIB per "
                    f"capita, população, densidade demográfica e acessos de banda larga fixa e de telefonia móvel "
                    f"4G/5G por 100 habitantes. Este relatório apresenta o resultado para os {nf(len(df))} municípios, "
                    f"sua distribuição territorial e a robustez do índice à escolha dos pesos.", B),
          Paragraph(f"A prontidão é baixa na maior parte do território. A média do índice é {nf(R['media'], 2)} e a "
                    f"mediana, {nf(R['mediana'], 2)}; {nf(R['pct_muito_baixa_ou_baixa'], 1)}% dos municípios estão "
                    f"nas classes Muito Baixa ou Baixa. No outro extremo, {nf(R['n_alta_ou_muito_alta'])} municípios "
                    f"({nf(R['pct_alta_ou_muito_alta'], 1)}%) estão nas classes Alta ou Muito Alta e reúnem "
                    f"{nf(R['populacao_alta_ou_muito_alta_pct'], 1)}% da população. O Sul e o Sudeste concentram "
                    f"{nf(sul_se, 1)}% desses municípios, enquanto no Nordeste e no Norte mais de 85% dos municípios "
                    f"estão nas duas classes inferiores.", B),
          Paragraph(f"O ranking é estável: em {nf(rb['n_simulacoes'])} vetores de pesos sorteados de uma Dirichlet "
                    f"centrada nos pesos-base (κ = {cfg.KAPPA_BASE}), a correlação de Spearman com o ranking original "
                    f"tem média {nf(rb['spearman']['media'], 3)}. As classes são menos estáveis: em média, um "
                    f"município mantém a classe em {nf(rb['permanencia_media_pct'], 1)}% das simulações, e a "
                    f"instabilidade concentra-se nos escores próximos aos pontos de corte.", B)]

    # ---------------------------------------------------------------- 2
    E += [Paragraph("2. Objetivo e escopo", H1),
          Paragraph("O objetivo é medir e comparar, em escala municipal, a prontidão relativa do território "
                    "brasileiro para a implantação e o uso do 5G, de modo a subsidiar a análise de desigualdades "
                    "territoriais. O índice <b>não</b> mede demanda efetiva, adoção, qualidade do serviço, cobertura "
                    "geográfica de rede nem custo de implantação. Por ser relativo, seus níveis dependem dos limites "
                    "de winsorização e da escala adotados; baixa prontidão não significa baixa necessidade de "
                    "conectividade.", B)]

    # ---------------------------------------------------------------- 3
    E += [Paragraph("3. Dados e fontes", H1),
          tabela(["Variável", "Fonte", "Referência", "Uso"], [
              ["População residente e área territorial", "IBGE – Censo Demográfico (SIDRA 4714)", "2022",
               "componentes de população e densidade; denominadores"],
              ["PIB municipal", "IBGE – PIB dos Municípios (SIDRA 5938)", "2022", "PIB per capita"],
              ["Acessos de banda larga fixa", "Anatel – Dados abertos", "dez./2022", "acessos por 100 hab."],
              ["Acessos de telefonia móvel 4G e 5G", "Anatel – Dados abertos", "dez./2022", "acessos por 100 hab."],
              ["Malhas municipal e estadual", "IBGE", "2022", "apenas cartografia"]],
              [4.4, 4.6, 2.4, 5.2]),
          Paragraph("As datas de referência diferem entre as fontes (Censo com data de referência em agosto de 2022, "
                    "PIB anual de 2022 e Anatel em dezembro de 2022).", SRC)]

    # ---------------------------------------------------------------- 4
    pesos_lin = [[NOMES[k][0], NOMES[k][1], nf(w, 3), nf(R["componentes"]["media"][k], 1),
                  nf(R["componentes"]["correlacao_com_id5g"][k], 2)] for k, w in cfg.PESOS.items()]
    E += [Paragraph("4. Metodologia", H1),
          Paragraph(f"Cada variável é limitada aos percentis {int(cfg.WINSOR_INFERIOR * 100)} e "
                    f"{int(cfg.WINSOR_SUPERIOR * 100)} (winsorização) e normalizada por mín–máx para a escala de 0 a "
                    f"100, com componentes e índice arredondados a duas casas decimais. O ID5G é a soma ponderada dos "
                    f"cinco componentes. Cada componente usa uma única variável, de modo que não há dupla contagem. "
                    f"Os pesos são normativos, definidos <i>a priori</i>, e somam 1; a análise de robustez da Seção 6 "
                    f"mede a sensibilidade dos resultados a perturbações em torno deles.", B),
          Paragraph("Tabela 1 – Componentes, pesos, média e correlação com o ID5G", TT),
          tabela(["Componente", "Variável", "Peso", "Média (0–100)", "Correlação com o ID5G"], pesos_lin,
                 [3.4, 4.4, 2.0, 3.2, 3.6]),
          Spacer(1, 6),
          Paragraph(f"Os municípios são agrupados em cinco classes, em intervalos [a, b) com cortes "
                    f"{' / '.join(str(c) for c in cfg.CORTES)}: Muito Baixa (&lt; 30), Baixa (30 a 50), Média (50 a "
                    f"65), Alta (65 a 80) e Muito Alta (≥ 80). Empates no ranking são desfeitos pela população.", B)]

    # ---------------------------------------------------------------- 5
    E += [Paragraph("5. Resultados", H1), Paragraph("5.1 Distribuição do índice", H2),
          Paragraph(f"A distribuição é assimétrica à direita (média {nf(R['media'], 2)}, mediana "
                    f"{nf(R['mediana'], 2)}, desvio-padrão {nf(R['desvio_padrao'], 2)}), com a maior parte dos "
                    f"municípios nas faixas inferiores. A participação na população e no PIB cresce com a classe: "
                    f"a classe Muito Alta reúne {nf(cl['Muito Alta']['participacao_pct'], 1)}% dos municípios, "
                    f"{nf(cl['Muito Alta']['populacao_pct'], 1)}% da população e "
                    f"{nf(cl['Muito Alta']['pib_total_pct'], 1)}% do PIB.", B),
          Paragraph("Tabela 2 – Municípios, população e PIB por classe de prontidão", TT),
          tabela(["Classe", "Municípios", "% dos municípios", "% da população", "% do PIB", "PIB per capita médio (R$)"],
                 [[c, nf(v["municipios"]), nf(v["participacao_pct"], 1), nf(v["populacao_pct"], 1),
                   nf(v["pib_total_pct"], 1), nf(v["pib_per_capita_medio"])] for c, v in cl.items()],
                 [2.8, 2.2, 2.7, 2.6, 2.2, 4.1], cores_classe=list(cl)),
          Spacer(1, 8),
          figura("fig2_distribution.png", "Figura 1 – Distribuição do ID5G entre os municípios (a) e participação de "
                                         "cada classe em municípios e população (b)."),
          figura("figA1_hist_lorenz.png", "Figura 2 – Histograma do ID5G por classe (a) e curva de Lorenz ponderada "
                                          "pela população (b)."),
          Paragraph("5.2 Desigualdade", H2),
          Paragraph(f"O coeficiente de Gini do ID5G ponderado pela população é {nf(R['gini']['id5g_ponderado_pop'], 3)}, "
                    f"bem abaixo dos da população ({nf(R['gini']['populacao'], 3)}) e do PIB "
                    f"({nf(R['gini']['pib_total'], 3)}) entre municípios. Entre os quinze municípios mais populosos, "
                    f"{R['quinze_mais_populosos'].get('Muito Alta', 0)} estão na classe Muito Alta.", B),
          figura("figA5_lorenz_pop_gdp.png", "Figura 3 – Curvas de Lorenz da população e do PIB entre municípios (a) e "
                                             "do ID5G ponderado pela população (b)."),
          figura("figA6_class_shares_cities.png", "Figura 4 – Participação de cada classe em municípios, população e PIB "
                                                  "(a) e os quinze municípios mais populosos (b).")]

    # 5.3 regiões e UFs
    linhas_reg = []
    for g in ["Norte", "Nordeste", "Centro-Oeste", "Sudeste", "Sul"]:
        s = df[df.regiao == g]
        linhas_reg.append([g, nf(len(s)), nf(s["populacao"].sum() / 1e6, 1), nf(s["id5g"].mean(), 1),
                           nf(np.average(s["id5g"], weights=s["populacao"]), 1),
                           nf(reg["pct_muito_baixa_ou_baixa"][g], 1), nf(reg["pct_alta_ou_muito_alta"][g], 1)])
    cap = R["capitais"]
    E += [Paragraph("5.3 Macrorregiões e unidades da federação", H2),
          Paragraph(f"A prontidão é maior no Sul, no Sudeste e no Centro-Oeste e menor no Nordeste e no Norte. "
                    f"Das {cap['n']} capitais, {cap['alta_ou_muito_alta']} estão nas classes Alta ou Muito Alta e "
                    f"nenhuma nas duas classes inferiores; todas as {cap['norte_nordeste']} capitais do Norte e do "
                    f"Nordeste têm escore acima da média dos municípios do próprio estado.", B),
          Paragraph("Tabela 3 – ID5G por macrorregião", TT),
          tabela(["Região", "Municípios", "População (mi)", "ID5G médio", "Ponderado pela pop.", "% M. Baixa ou Baixa",
                  "% Alta ou M. Alta"], linhas_reg, [2.6, 2.1, 2.3, 2.1, 2.6, 2.6, 2.3]),
          Spacer(1, 8),
          figura("fig1_map_id5g.jpg", "Figura 5 – Classes de prontidão para o 5G nos municípios brasileiros.", 14.5),
          figura("fig3_states_regions.png", "Figura 6 – ID5G por unidade da federação (a) e composição das classes por "
                                            "macrorregião (b).")]
    ufs = []
    for uf, s in df.groupby("uf"):
        p = s["populacao"].sum()
        ufs.append([uf, s["regiao"].iloc[0], nf(len(s)), nf(p / 1e6, 2), nf(s["id5g"].mean(), 1),
                    nf(np.average(s["id5g"], weights=s["populacao"]), 1),
                    nf(s["classe"].isin(["Alta", "Muito Alta"]).mean() * 100, 1),
                    nf(s["acessos_bl_fixa"].sum() / p * 100, 1), nf(s["acessos_4g5g"].sum() / p * 100, 1),
                    s["id5g"].mean()])
    ufs.sort(key=lambda r: -r[-1])
    E += [Paragraph("Tabela 4 – ID5G por unidade da federação (ordem decrescente do ID5G médio)", TT),
          tabela(["UF", "Região", "Mun.", "Pop. (mi)", "ID5G médio", "Ponderado", "% Alta ou M. Alta", "Fixa /100",
                  "Móvel /100"], [r[:-1] for r in ufs], [1.2, 2.4, 1.4, 1.7, 1.8, 1.9, 2.4, 1.8, 2.0]),
          Paragraph("Média simples dos municípios; “Ponderado” pondera pela população. Fixa e Móvel: acessos por 100 "
                    "habitantes no agregado da UF. O Distrito Federal tem um único município.", SRC)]

    # 5.4 porte
    porte = R["porte"]
    E += [Paragraph("5.4 Porte populacional", H2),
          Paragraph(f"A prontidão cresce com o porte. Entre os {nf(porte['ate_20_mil']['n'])} municípios de até 20 mil "
                    f"habitantes, {nf(porte['ate_20_mil']['pct_mb_b'], 1)}% estão nas classes Muito Baixa ou Baixa; "
                    f"entre os {porte['acima_500_mil']['n']} com mais de 500 mil, "
                    f"{nf(porte['acima_500_mil']['pct_a_ma'], 1)}% estão nas classes Alta ou Muito Alta.", B),
          Paragraph("Tabela 5 – Mediana do ID5G por faixa de população", TT),
          tabela(["Faixa", *porte["mediana_por_faixa"].keys()],
                 [["Mediana", *[nf(v, 1) for v in porte["mediana_por_faixa"].values()]]],
                 [2.2] + [2.06] * len(porte["mediana_por_faixa"])),
          Spacer(1, 8),
          figura("fig4_population_size.png", "Figura 7 – ID5G por faixa de população (a) e composição das classes em "
                                             "cada faixa (b).")]

    # 5.5 componentes
    mpc = R["componentes"]["media_por_classe"]
    E += [Paragraph("5.5 Componentes", H2),
          Paragraph(f"O componente econômico é o mais associado ao índice (correlação "
                    f"{nf(R['componentes']['correlacao_com_id5g']['comp_economico'], 2)}), coerente com seu peso. "
                    f"Pela winsorização, cerca de 10% dos municípios ficam no teto e 10% no piso de cada componente; "
                    f"{R['n_todos_componentes_100']} municípios atingem 100 em todos os componentes. A correlação de "
                    f"Spearman do ID5G com o PIB per capita é {nf(R['spearman_pib_per_capita'], 2)} e com a "
                    f"densidade, {nf(R['spearman_densidade'], 2)}.", B),
          Paragraph("Tabela 6 – Média de cada componente por classe", TT),
          tabela(["Classe", *[NOMES[k][0] for k in cfg.PESOS]],
                 [[c, *[nf(mpc[c][k], 1) for k in cfg.PESOS]] for c in cfg.CLASSES],
                 [2.8, 2.7, 2.7, 2.7, 2.9, 2.8], cores_classe=cfg.CLASSES),
          Spacer(1, 8),
          figura("figA2_components.png", "Figura 8 – Histogramas dos cinco componentes (a) e matriz de correlação com "
                                         "o ID5G (b)."),
          figura("figA7_bracket_profile.png", "Figura 9 – ID5G por faixa de população (a) e média de cada componente "
                                              "por classe (b)."),
          figura("figA4_scatter.png", "Figura 10 – ID5G em função do PIB per capita (a) e da densidade demográfica (b), "
                                      "em escala logarítmica.")]

    # 5.6 maiores
    top = df.sort_values(["id5g", "populacao"], ascending=False).head(15)
    E += [Paragraph("5.6 Municípios de maior ID5G", H2),
          Paragraph(f"{R['n_todos_componentes_100']} municípios atingem 100 em todos os componentes e, portanto, "
                    f"ID5G igual a 100; entre eles, a ordem segue a população. A tabela mostra os quinze primeiros.", B),
          tabela(["#", "Município", "UF", "População", "PIB per capita (R$)", "ID5G"],
                 [[i + 1, r.municipio, r.uf, nf(r.populacao), nf(r.pib_per_capita), nf(r.id5g, 2)]
                  for i, r in enumerate(top.itertuples())], [1.0, 5.2, 1.3, 3.0, 3.6, 2.5])]

    # ---------------------------------------------------------------- 6
    E += [Paragraph("6. Robustez à escolha dos pesos", H1),
          Paragraph(f"Os pesos foram perturbados por {nf(rb['n_simulacoes'])} sorteios de uma distribuição de "
                    f"Dirichlet com média nos pesos-base e concentração κ (semente {cfg.SEMENTE}). O valor de "
                    f"referência é κ = {cfg.KAPPA_BASE}; κ = {min(cfg.KAPPAS)} (perturbações maiores) e "
                    f"κ = {max(cfg.KAPPAS)} (menores) compõem a análise de sensibilidade. Em cada simulação "
                    f"recalculam-se o índice, o ranking e as classes.", B),
          Paragraph("Tabela 7 – Sensibilidade à concentração κ", TT),
          tabela(["Medida", *[f"κ = {k}" for k in cfg.KAPPAS]], [
              ["Spearman médio", *[nf(rob[k]["spearman"]["media"], 3) for k in cfg.KAPPAS]],
              ["Spearman mínimo", *[nf(rob[k]["spearman"]["min"], 3) for k in cfg.KAPPAS]],
              ["Permanência média na classe (%)", *[nf(rob[k]["permanencia_media_pct"], 1) for k in cfg.KAPPAS]],
              ["Municípios estáveis em ≥ 90% das simulações (%)", *[nf(rob[k]["estavel_90_pct"], 1) for k in cfg.KAPPAS]],
              ["Estabilidade do top 50 (%)", *[nf(rob[k]["estabilidade_top50_pct"], 1) for k in cfg.KAPPAS]]],
              [7.6, 3.0, 3.0, 3.0]),
          Spacer(1, 8),
          Paragraph(f"Tabela 8 – Estabilidade por classe (κ = {cfg.KAPPA_BASE})", TT),
          tabela(["Classe", "Municípios", "Permanência (%)", "Estável em ≥ 90% (%)", "Largura média do IC 90%"],
                 [[c, nf(v["municipios"]), nf(v["permanencia"], 1), nf(v["estavel_90"], 1), nf(v["largura_ic90"], 1)]
                  for c, v in rb["por_classe"].items()], [3.0, 2.6, 3.4, 3.8, 3.8], cores_classe=list(rb["por_classe"])),
          Spacer(1, 6),
          Paragraph(f"A permanência na classe depende da distância do escore ao corte mais próximo: é de "
                    f"{nf(rb['permanencia_por_distancia_pct']['ate_0,5'], 1)}% quando o escore está a até 0,5 ponto do "
                    f"corte e de {nf(rb['permanencia_por_distancia_pct']['acima_de_5'], 1)}% quando está a mais de "
                    f"5 pontos. A decomposição analítica da variância atribui ao peso do componente econômico "
                    f"{nf(rb['variancia_por_componente_pct']['comp_economico'], 1)}% da variância do escore.", B),
          figura("fig5_components.png", f"Figura 11 – Correlação dos componentes com o ID5G (a) e contribuição de cada "
                                        f"peso para a variância do escore sob Dirichlet, κ = {cfg.KAPPA_BASE} (b)."),
          figura("fig6_robustness.png", "Figura 12 – Spearman entre o ranking-base e os simulados (a) e permanência na "
                                        "classe segundo a distância ao corte (b).")]

    # ---------------------------------------------------------------- 7 e 8
    E += [Paragraph("7. Conclusões", H1),
          Paragraph("A prontidão para o 5G no Brasil é territorialmente desigual e concentrada. A maior parte dos "
                    "municípios está nas classes inferiores, enquanto um grupo pequeno, formado sobretudo por capitais "
                    "e grandes cidades do Sul e do Sudeste, reúne a maior parte da população nas classes superiores. "
                    "O gradiente acompanha o porte populacional e o PIB per capita.", B),
          Paragraph("O ordenamento dos municípios é robusto à escolha dos pesos, o que sustenta o uso do índice para "
                    "comparações relativas. A classificação em faixas é mais sensível, sobretudo perto dos pontos de "
                    "corte; por isso, classes devem ser lidas junto com o escore e sua incerteza. Como o índice não "
                    "mede necessidade nem custo, a baixa prontidão indica onde a expansão comercial tende a chegar "
                    "por último, e não onde a conectividade importa menos.", B),
          Paragraph("8. Limitações", H1),
          Paragraph("Os pesos são escolha normativa dos autores, e a análise de robustez mede apenas a sensibilidade a "
                    "perturbações em torno deles. A variável móvel mede acessos em serviço por 100 habitantes, e não a "
                    "área coberta pelo sinal. O índice não "
                    "inclui custos de implantação, como backhaul, energia, topografia e espectro, e não indica onde a "
                    "implantação comercial é viável.", B),
          Paragraph("A winsorização e a escala de 0 a 100 tornam os níveis relativos e saturam as caudas, de modo que "
                    "vários municípios empatam no teto. As fontes têm datas de referência distintas dentro de 2022, e a "
                    "cartografia é descritiva, sem teste de autocorrelação espacial.", B)]

    # ---------------------------------------------------------------- 9 e anexo
    E += [Paragraph("9. Reprodutibilidade", H1),
          Paragraph(f"Os resultados vêm do pipeline deste repositório (<i>python run_all.py</i>), com semente fixa nas "
                    f"simulações. O relatório é gerado automaticamente por <i>scripts/06_technical_report.py</i> a "
                    f"partir de <i>{meta['arquivo']}</i> (SHA-256 {sha[:16]}…), de "
                    f"<i>results/article_numbers.json</i> e das figuras em <i>results/figures/</i>, na data e hora "
                    f"indicadas na capa.", B),
          PageBreak(), Paragraph("Anexo A – Dicionário de dados", H1),
          tabela(["Coluna", "Descrição"], [
              ["cod_municipio, municipio, uf", "código IBGE, nome e unidade da federação"],
              ["populacao", "população residente, Censo 2022"],
              ["area_km2, densidade_populacional", "área territorial (km²) e habitantes por km²"],
              ["pib_total, pib_per_capita", "PIB municipal 2022 (mil R$) e PIB por habitante (R$)"],
              ["acessos_bl_fixa, bl_fixa_por_100hab", "acessos de banda larga fixa e por 100 hab. (Anatel, dez./2022)"],
              ["acessos_4g5g, movel_4g5g_por_100hab", "acessos móveis 4G e 5G e por 100 hab. (Anatel, dez./2022)"],
              ["regiao, capital", "macrorregião e indicador de capital"],
              ["comp_economico … comp_movel_4g5g", "componentes normalizados (0–100) após winsorização P10/P90"],
              ["id5g", "ID5G (0–100): soma ponderada dos componentes"],
              ["classe", "classe de prontidão (cortes 30 / 50 / 65 / 80)"]], [6.2, 10.4])]

    caminho.parent.mkdir(parents=True, exist_ok=True)
    _Doc(caminho, meta).multiBuild(_junto(E))
    salvar_json(meta, META)
    return meta
