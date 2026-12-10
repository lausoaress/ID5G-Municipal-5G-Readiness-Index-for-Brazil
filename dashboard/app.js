// Painel do ID5G (português/inglês): lê dashboard/data.json (gerado por scripts/07_dashboard_data.py)
// e as figuras de results/figures. O idioma escolhido fica salvo no navegador.
const FIG = document.body.dataset.figuras, CSV = document.body.dataset.csv, PDF = document.body.dataset.pdf;
const $ = s => document.querySelector(s), esc = s => String(s).replace(/[&<>"]/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));

let LANG = 'pt';
try { const s = localStorage.getItem('id5g-lang'); if (s == 'pt' || s == 'en') LANG = s; } catch (e) {}
let TEMA = 'claro';
try { if (localStorage.getItem('id5g-tema') == 'escuro') TEMA = 'escuro'; } catch (e) {}
function aplicaTema() {
  if (TEMA == 'escuro') document.documentElement.setAttribute('data-theme', 'dark'); else document.documentElement.removeAttribute('data-theme');
  const b = document.getElementById('tema'); if (!b) return;
  b.textContent = TEMA == 'escuro' ? '☀' : '☾';
  b.setAttribute('aria-label', TEMA == 'escuro' ? t('Usar tema claro', 'Use light theme') : t('Usar tema escuro', 'Use dark theme'));
  b.title = b.getAttribute('aria-label');
}
const t = (pt, en) => LANG == 'en' ? en : pt;
const nf = (v, d = 0) => new Intl.NumberFormat(LANG == 'en' ? 'en-US' : 'pt-BR', {maximumFractionDigits: d, minimumFractionDigits: d}).format(v ?? 0);
const mi = v => nf(v / 1e6, 1) + t(' mi', ' M');

const CL = ['Muito Baixa', 'Baixa', 'Média', 'Alta', 'Muito Alta'], CL_EN = ['Very Low', 'Low', 'Medium', 'High', 'Very High'];
const COL = ['#fcbba1', '#fc9272', '#ef3b2c', '#a50f15', '#67000d'];
const clNome = i => (LANG == 'en' ? CL_EN : CL)[i];
const REG_EN = {Norte: 'North', Nordeste: 'Northeast', 'Centro-Oeste': 'Center-West', Sudeste: 'Southeast', Sul: 'South'};
const regNome = r => LANG == 'en' ? REG_EN[r] : r;
const REGCOR = {Sudeste: '#12356b', Sul: '#277da1', 'Centro-Oeste': '#2a9d8f', Nordeste: '#e07b39', Norte: '#c9972b'};

const pill = c => { const i = CL.indexOf(c); return `<span class="pill k${i + 1}">${esc(clNome(i))}</span>`; };
const bars = (rows, max, fmt = v => nf(v, 1)) => `<div class="bars">${rows.map(r => `<div class="r"><span>${esc(r.l)}</span><div class="t"><div class="f" style="width:${Math.max(0, r.v) / max * 100}%;${r.c ? 'background:' + r.c : ''}"></div></div><span class="v">${fmt(r.v)}</span></div>`).join('')}</div>`;
const stack = vals => `<div class="stack">${vals.map((v, i) => `<div style="width:${v}%;background:${COL[i]};${i < 2 ? 'color:#67000d' : ''}" title="${clNome(i)}: ${nf(v, 1)}%">${v >= 6 ? nf(v, 0) + '%' : ''}</div>`).join('')}</div>`;
const legend = () => `<div class="legend">${CL.map((c, i) => `<span><i style="background:${COL[i]}"></i>${clNome(i)}</span>`).join('')}</div>`;
const kpi = (ti, v, s) => `<div class="kpi"><small>${ti}</small><b>${v}</b><em>${s || ''}</em></div>`;

let D = null, DL = null;
// Na página publicada no claude.ai, downloads passam pela capacidade "downloads"; localmente, o link baixa direto.
try { if (window.claude && window.claude.use) window.claude.use('downloads').then(x => { DL = x; }).catch(() => {}); } catch (e) {}
const toCSV = d => [d.colunas.join(','), ...d.municipios.map(m => m.map((v, i) => d.colunas[i] == 'classe' ? CL[v] : v).map(v => typeof v == 'string' && /[",]/.test(v) ? '"' + v.replace(/"/g, '""') + '"' : v).join(','))].join('\n');
async function baixar(e, nome, obter) {
  if (!DL && e.currentTarget.getAttribute('href')) return; // comportamento normal do navegador
  e.preventDefault();
  const msg = $('#dlmsg'); msg.textContent = t('Preparando o arquivo…', 'Preparing the file…');
  try {
    const data = await obter();
    if (!DL) { const a = document.createElement('a'); a.href = URL.createObjectURL(new Blob([data])); a.download = nome; a.click(); msg.textContent = ''; return; }
    await DL.save({filename: nome, data}); msg.textContent = t('Arquivo salvo.', 'File saved.');
  } catch (err) { msg.textContent = err && err.code == 'declined' ? t('Download cancelado.', 'Download cancelled.') : t('Não foi possível baixar o arquivo aqui.', 'The file could not be downloaded here.'); }
}
const dados = async () => D || (D = await (await fetch('data.json')).json());

const PAGES = [['visao', 'Visão geral', 'Overview', '◧'], ['municipios', 'Municípios', 'Municipalities', '▤'], ['estados', 'Estados e regiões', 'States and regions', '◩'], ['figuras', 'Figuras', 'Figures', '▣'], ['metodo', 'Metodologia', 'Methodology', '≡'], ['dados', 'Dados', 'Data', '⇩']];
function moldura() {
  document.documentElement.lang = LANG == 'en' ? 'en' : 'pt-BR';
  $('#nav').innerHTML = PAGES.map(p => `<a href="#/${p[0]}" data-p="${p[0]}" title="${t(p[1], p[2])}"><i>${p[3]}</i>${t(p[1], p[2])}</a>`).join('');
  $('#brandsub').textContent = t('Prontidão municipal', 'Municipal readiness');
  $('#foot1').textContent = t('5.570 municípios · Censo 2022 · Anatel dez./2022', '5,570 municipalities · 2022 Census · Anatel Dec./2022');
  $('#btdados').textContent = t('Dados', 'Data');
  $('#lang').querySelectorAll('button').forEach(b => { b.classList.toggle('on', b.dataset.l == LANG); b.setAttribute('aria-pressed', b.dataset.l == LANG); });
  $('#lbx').setAttribute('aria-label', t('Fechar', 'Close'));
  aplicaTema();
  $('#burger').setAttribute('aria-label', 'Menu');
}
$('#tema').onclick = () => { TEMA = TEMA == 'escuro' ? 'claro' : 'escuro'; try { localStorage.setItem('id5g-tema', TEMA); } catch (e) {} aplicaTema(); };
$('#burger').onclick = () => $('#side').classList.toggle(matchMedia('(max-width:860px)').matches ? 'open' : 'fechado');
$('#lang').onclick = e => {
  const l = e.target.dataset && e.target.dataset.l; if (!l || l == LANG) return;
  LANG = l; try { localStorage.setItem('id5g-lang', l); } catch (err) {}
  moldura(); route(false);
};
const R = {};

R.visao = async v => {
  const o = (await dados()).overview;
  v.innerHTML = `<p class="lead">${t('O ID5G (0–100) mede a prontidão relativa de cada município brasileiro para o 5G a partir de cinco componentes: PIB per capita, população, densidade demográfica e acessos de banda larga fixa e de telefonia móvel 4G/5G por 100 habitantes.', 'The ID5G (0–100) measures the relative 5G readiness of each Brazilian municipality from five components: GDP per capita, population, population density, and fixed broadband and 4G/5G mobile accesses per 100 inhabitants.')}</p>
  <div class="kpis">${kpi(t('Municípios', 'Municipalities'), nf(o.total_municipios), t('Censo 2022', '2022 Census'))}${kpi(t('População', 'Population'), mi(o.populacao_total), '')}${kpi(t('ID5G médio', 'Mean ID5G'), nf(o.media, 2), t('mediana ', 'median ') + nf(o.mediana, 2) + t(' · ponderado pela população ', ' · population-weighted ') + nf(o.media_pond, 1))}${kpi(t('Prontidão baixa', 'Low readiness'), nf(o.pct_mb_b, 1) + '%', t('dos municípios (Muito Baixa + Baixa)', 'of municipalities (Very Low + Low)'))}${kpi(t('Prontidão alta', 'High readiness'), nf(o.pct_a_ma, 1) + '%', t('dos municípios, com ', 'of municipalities, with ') + nf(o.pop_a_ma, 1) + t('% da população', '% of the population'))}</div>
  <div class="grid"><div class="card"><h3>${t('Municípios e população por classe', 'Municipalities and population by class')}</h3><p class="sub">${t('Poucos municípios concentram grande parte da população.', 'A few municipalities hold a large share of the population.')}</p><b style="font-size:13px">${t('Municípios', 'Municipalities')}</b>${stack(o.classes.map(c => c.pct))}<b style="font-size:13px">${t('População', 'Population')}</b>${stack(o.classes.map(c => c.pop_pct))}${legend()}</div>
  <div class="card"><h3>${t('Classes de prontidão', 'Readiness classes')}</h3><p class="sub">${t('Cortes 30 / 50 / 65 / 80, intervalos [a, b).', 'Cut-offs 30 / 50 / 65 / 80, intervals [a, b).')}</p><table><thead><tr><th>${t('Classe', 'Class')}</th><th class="num">${t('Municípios', 'Municipalities')}</th><th class="num">%</th><th class="num">${t('População', 'Population')}</th><th class="num">${t('PIB pc mediano', 'Median GDP pc')}</th></tr></thead><tbody>${o.classes.map(c => `<tr><td>${pill(c.classe)}</td><td class="num">${nf(c.n)}</td><td class="num">${nf(c.pct, 1)}</td><td class="num">${mi(c.pop)}</td><td class="num">R$ ${nf(c.pibpc)}</td></tr>`).join('')}</tbody></table></div></div>
  <div class="grid"><div class="card"><h3>${t('ID5G médio por região', 'Mean ID5G by region')}</h3><p class="sub">${t('Média simples dos municípios.', 'Simple mean across municipalities.')}</p>${bars(o.regioes.map(r => ({l: regNome(r.regiao), v: r.media, c: REGCOR[r.regiao]})), 100)}</div>
  <div class="card"><h3>${t('Dez municípios de maior ID5G', 'Ten municipalities with the highest ID5G')}</h3><p class="sub">${t(`${o.n_teto} municípios atingem 100 em todos os componentes; entre eles, a ordem segue a população.`, `${o.n_teto} municipalities score 100 on every component; among them, the order follows population.`)}</p><table><tbody>${o.top.map(m => `<tr><td>${esc(m.municipio)} <small style="color:var(--mute)">${m.uf}</small></td><td class="num">${nf(m.id5g, 1)}</td><td class="num">${nf(m.populacao)}</td></tr>`).join('')}</tbody></table></div></div>
  <div class="note">${t('O índice é relativo: a winsorização nos percentis 10 e 90 e a escala de 0 a 100 definem os níveis. Ele não mede demanda efetiva, cobertura geográfica nem custo de implantação. Detalhes em <a href="#/metodo">Metodologia</a>.', 'The index is relative: winsorization at the 10th and 90th percentiles and the 0–100 scale define its levels. It does not measure actual demand, geographic coverage or deployment cost. Details in <a href="#/metodo">Methodology</a>.')}</div>`;
};

let M = {q: '', uf: '', classe: '', sort: 'id5g', dir: 'desc', page: 1};
R.municipios = async v => {
  const d = await dados(), C = Object.fromEntries(d.colunas.map((c, i) => [c, i]));
  v.innerHTML = `<p class="lead">${t('Consulte qualquer um dos 5.570 municípios, filtre por estado e classe e ordene pelas colunas.', 'Look up any of the 5,570 municipalities, filter by state and class, and sort by column.')}</p><div class="filters"><input id="q" placeholder="${t('Buscar município…', 'Search municipality…')}" value="${esc(M.q)}"><select id="uf"><option value="">${t('Todos os estados', 'All states')}</option>${d.ufs.map(u => `<option value="${u.uf}" ${M.uf == u.uf ? 'selected' : ''}>${u.nome}</option>`).join('')}</select><select id="cl"><option value="">${t('Todas as classes', 'All classes')}</option>${CL.map((c, i) => `<option value="${c}" ${M.classe == c ? 'selected' : ''}>${clNome(i)}</option>`).join('')}</select></div><div class="card"><div class="scroll" id="tb"></div><div class="pager" id="pg"></div></div>`;
  const H = [['municipio', t('Município', 'Municipality')], ['uf', t('UF', 'State')], ['populacao', t('População', 'Population')], ['pib_per_capita', t('PIB pc (R$)', 'GDP pc (R$)')], ['densidade_populacional', t('Hab/km²', 'Inh./km²')], ['bl_fixa_por_100hab', t('Fixa /100', 'Fixed /100')], ['movel_4g5g_por_100hab', t('Móvel /100', 'Mobile /100')], ['id5g', 'ID5G']];
  const norm = s => s.normalize('NFD').replace(/[̀-ͯ]/g, '').toLowerCase();
  function load() {
    const q = norm(M.q), ci = CL.indexOf(M.classe);
    let f = d.municipios.filter(m => (!q || norm(m[C.municipio]).includes(q)) && (!M.uf || m[C.uf] == M.uf) && (ci < 0 || m[C.classe] == ci));
    const k = C[M.sort], s = M.dir == 'asc' ? 1 : -1;
    f = [...f].sort((a, b) => (typeof a[k] == 'string' ? a[k].localeCompare(b[k], 'pt-BR') : a[k] - b[k]) * s || b[C.populacao] - a[C.populacao]);
    const size = 25, np = Math.max(1, Math.ceil(f.length / size)); M.page = Math.min(M.page, np);
    const rows = f.slice((M.page - 1) * size, M.page * size);
    $('#tb').innerHTML = `<table><thead><tr>${H.map(h => `<th class="s ${h[0] == 'municipio' || h[0] == 'uf' ? '' : 'num'}" data-c="${h[0]}">${h[1]}${M.sort == h[0] ? (M.dir == 'asc' ? ' ▲' : ' ▼') : ''}</th>`).join('')}<th>${t('Classe', 'Class')}</th></tr></thead><tbody>${rows.map(m => `<tr><td>${esc(m[C.municipio])}</td><td>${m[C.uf]}</td><td class="num">${nf(m[C.populacao])}</td><td class="num">${nf(m[C.pib_per_capita])}</td><td class="num">${nf(m[C.densidade_populacional], 1)}</td><td class="num">${nf(m[C.bl_fixa_por_100hab], 1)}</td><td class="num">${nf(m[C.movel_4g5g_por_100hab], 1)}</td><td class="num"><b>${nf(m[C.id5g], 1)}</b></td><td>${pill(CL[m[C.classe]])}</td></tr>`).join('') || `<tr><td colspan=9>${t('Nenhum município encontrado.', 'No municipality found.')}</td></tr>`}</tbody></table>`;
    $('#pg').innerHTML = `${nf(f.length)} ${t('municípios', 'municipalities')} · ${t('página', 'page')} ${M.page} ${t('de', 'of')} ${np} <button class="btn ghost" id="pv" ${M.page <= 1 ? 'disabled' : ''}>←</button><button class="btn ghost" id="nx" ${M.page >= np ? 'disabled' : ''}>→</button>`;
    $('#pv').onclick = () => { M.page--; load(); }; $('#nx').onclick = () => { M.page++; load(); };
    document.querySelectorAll('th.s').forEach(th => th.onclick = () => { const c = th.dataset.c; M.dir = M.sort == c && M.dir == 'desc' ? 'asc' : 'desc'; M.sort = c; M.page = 1; load(); });
  }
  let tm; $('#q').oninput = e => { clearTimeout(tm); tm = setTimeout(() => { M.q = e.target.value; M.page = 1; load(); }, 200); };
  $('#uf').onchange = e => { M.uf = e.target.value; M.page = 1; load(); };
  $('#cl').onchange = e => { M.classe = e.target.value; M.page = 1; load(); };
  load();
};

let ESTKEY = 'id5g_medio';
R.estados = async v => {
  const u = (await dados()).ufs;
  const NAMES = {id5g_medio: [t('ID5G médio', 'Mean ID5G'), 100, 1], id5g_pond: [t('ID5G ponderado pela população', 'Population-weighted ID5G'), 100, 1], pct_alta: [t('% de municípios Alta ou Muito Alta', '% of municipalities High or Very High'), 100, 1], pib_pc: [t('PIB per capita (R$)', 'GDP per capita (R$)'), null, 0], bl_fixa_100: [t('Banda larga fixa por 100 hab.', 'Fixed broadband per 100 inh.'), null, 1], movel_100: [t('Móvel 4G/5G por 100 hab.', '4G/5G mobile per 100 inh.'), null, 1]};
  const draw = () => { const [ti, mx, dc] = NAMES[ESTKEY]; const s = [...u].sort((a, b) => b[ESTKEY] - a[ESTKEY]); const m = mx || Math.max(...s.map(x => x[ESTKEY]));
    $('#chart').innerHTML = `<h3>${ti}</h3><p class="sub">${t('27 unidades da federação.', '27 federative units.')}</p>` + bars(s.map(x => ({l: x.uf + ' · ' + regNome(x.regiao).slice(0, 3), v: x[ESTKEY], c: REGCOR[x.regiao]})), m, x => nf(x, dc)); };
  v.innerHTML = `<p class="lead">${t('Compare as unidades da federação pelo índice e por suas variáveis. O Distrito Federal tem um único município, então seu valor não é comparável a uma distribuição estadual.', 'Compare the federative units by the index and its variables. The Federal District has a single municipality, so its value is not comparable to a state-level distribution.')}</p><div class="tabs" id="tabs">${Object.entries(NAMES).map(([k, n]) => `<button data-k="${k}" class="${k == ESTKEY ? 'on' : ''}">${n[0]}</button>`).join('')}</div><div class="card" id="chart"></div><div class="legend" style="margin:10px 0 18px">${Object.entries(REGCOR).map(([r, c]) => `<span><i style="background:${c}"></i>${regNome(r)}</span>`).join('')}</div>
  <div class="card"><h3>${t('Tabela completa', 'Full table')}</h3><div class="scroll"><table><thead><tr><th>${t('UF', 'State')}</th><th>${t('Região', 'Region')}</th><th class="num">${t('Municípios', 'Municipalities')}</th><th class="num">${t('População', 'Population')}</th><th class="num">${t('ID5G médio', 'Mean ID5G')}</th><th class="num">${t('Ponderado', 'Weighted')}</th><th class="num">${t('% Alta/M. Alta', '% High/V. High')}</th><th class="num">${t('% Baixa/M. Baixa', '% Low/V. Low')}</th><th class="num">${t('PIB pc', 'GDP pc')}</th></tr></thead><tbody>${[...u].sort((a, b) => b.id5g_medio - a.id5g_medio).map(x => `<tr><td><b>${x.uf}</b> ${esc(x.nome)}</td><td>${regNome(x.regiao)}</td><td class="num">${nf(x.municipios)}</td><td class="num">${nf(x.populacao)}</td><td class="num">${nf(x.id5g_medio, 1)}</td><td class="num">${nf(x.id5g_pond, 1)}</td><td class="num">${nf(x.pct_alta, 1)}</td><td class="num">${nf(x.pct_baixa, 1)}</td><td class="num">${nf(x.pib_pc)}</td></tr>`).join('')}</tbody></table></div></div>`;
  draw();
  $('#tabs').onclick = e => { if (e.target.dataset.k) { ESTKEY = e.target.dataset.k; document.querySelectorAll('#tabs button').forEach(b => b.classList.toggle('on', b.dataset.k == ESTKEY)); draw(); } };
};

// [grupo PT, grupo EN, arquivo, título PT, título EN, legenda PT, legenda EN]
const FIGS = [
  ['Panorama', 'Overview', 'fig1_map_id5g.jpg', 'Mapa municipal do ID5G', 'Municipal ID5G map', 'Classes de prontidão para o 5G nos municípios brasileiros (malha IBGE).', '5G readiness classes across Brazilian municipalities (IBGE boundaries).'],
  ['Panorama', 'Overview', 'fig2_distribution.png', 'Distribuição do ID5G por classe', 'ID5G distribution by class', 'Distribuição do índice entre os 5.570 municípios (a) e participação de cada classe em municípios e população (b).', 'Distribution of the index across the 5,570 municipalities (a) and each class’s share of municipalities and population (b).'],
  ['Panorama', 'Overview', 'figA1_hist_lorenz.png', 'Histograma e curva de Lorenz', 'Histogram and Lorenz curve', 'Histograma por classe, com média e desvio-padrão (a), e Lorenz do ID5G ponderada pela população (b).', 'Histogram by class, with mean and standard deviation (a), and population-weighted Lorenz curve of the ID5G (b).'],
  ['Desigualdade', 'Inequality', 'figA5_lorenz_pop_gdp.png', 'Lorenz: população, PIB e ID5G', 'Lorenz: population, GDP and ID5G', 'Curvas de Lorenz da população e do PIB entre municípios (a) e do ID5G ponderado pela população (b).', 'Lorenz curves of population and GDP across municipalities (a) and of the population-weighted ID5G (b).'],
  ['Desigualdade', 'Inequality', 'figA6_class_shares_cities.png', 'Participação por classe e maiores cidades', 'Class shares and largest cities', 'Participação de cada classe em municípios, população e PIB (a) e os quinze municípios mais populosos (b).', 'Each class’s share of municipalities, population and GDP (a) and the fifteen most populous municipalities (b).'],
  ['Território', 'Territory', 'fig3_states_regions.png', 'Estados e macrorregiões', 'States and macro-regions', 'ID5G por UF (caixas: quartis e mediana) (a) e composição das classes por macrorregião (b).', 'ID5G by state (boxes: quartiles and median) (a) and class composition by macro-region (b).'],
  ['Território', 'Territory', 'fig4_population_size.png', 'Porte populacional', 'Population size', 'ID5G por faixa de população municipal (a) e composição das classes em cada faixa (b).', 'ID5G by municipal population bracket (a) and class composition within each bracket (b).'],
  ['Território', 'Territory', 'figA4_scatter.png', 'PIB per capita e densidade', 'GDP per capita and density', 'ID5G em função do PIB per capita (a) e da densidade demográfica (b), em escala logarítmica.', 'ID5G against GDP per capita (a) and population density (b), on a log scale.'],
  ['Componentes', 'Components', 'figA2_components.png', 'Componentes e correlações', 'Components and correlations', 'Histogramas dos cinco componentes (a) e matriz de correlação com o ID5G (b).', 'Histograms of the five components (a) and correlation matrix with the ID5G (b).'],
  ['Componentes', 'Components', 'figA7_bracket_profile.png', 'Perfil por faixa e por classe', 'Profile by bracket and class', 'ID5G por faixa de população (a) e média de cada componente por classe (b).', 'ID5G by population bracket (a) and mean of each component by class (b).'],
  ['Componentes', 'Components', 'fig5_components.png', 'Peso e variância', 'Weights and variance', 'Correlação dos componentes com o ID5G (a) e contribuição de cada peso para a variância do escore sob Dirichlet, κ = 50 (b).', 'Correlation of the components with the ID5G (a) and contribution of each weight to score variance under Dirichlet, κ = 50 (b).'],
  ['Robustez', 'Robustness', 'fig6_robustness.png', 'Robustez (Monte Carlo)', 'Robustness (Monte Carlo)', 'Correlação de Spearman entre o ranking-base e os simulados (a) e permanência na classe segundo a distância ao corte (b).', 'Spearman correlation between the baseline and simulated rankings (a) and class retention by distance to the cut-off (b).'],
];
let FIGG = 0; // índice do grupo selecionado (0 = todas)
R.figuras = async v => {
  const L = LANG == 'en' ? 1 : 0, G = [t('Todas', 'All'), ...new Set(FIGS.map(x => x[L]))];
  const sel = () => FIGG == 0 ? FIGS : FIGS.filter(x => x[L] == G[FIGG]);
  const draw = () => { $('#gal').innerHTML = sel().map(x => { const ti = x[3 + L], lg = x[5 + L]; return `<div class="fig" data-a="${FIG + x[2]}" data-t="${esc(ti)}. ${esc(lg)}"><img loading="lazy" src="${FIG + x[2]}" alt="${esc(ti)}"><div><b>${esc(ti)}</b><span>${esc(lg)}</span></div></div>`; }).join(''); };
  v.innerHTML = `<p class="lead">${t('Figuras do artigo geradas pelo pipeline (rótulos em inglês). Clique para ampliar.', 'Figures from the article, generated by the pipeline. Click to enlarge.')}</p><div class="tabs" id="tabs">${G.map((x, i) => `<button data-g="${i}" class="${i == FIGG ? 'on' : ''}">${x}</button>`).join('')}</div><div class="gal" id="gal"></div>`;
  draw();
  $('#tabs').onclick = e => { if (e.target.dataset.g != null) { FIGG = +e.target.dataset.g; document.querySelectorAll('#tabs button').forEach(b => b.classList.toggle('on', b == e.target)); draw(); } };
  $('#gal').onclick = e => { const c = e.target.closest('.fig'); if (c) { $('#lbimg').src = c.dataset.a; $('#lbcap').textContent = c.dataset.t; $('#lb').hidden = false; } };
};

R.metodo = async v => {
  const d = await dados(), r = d.robustez;
  const NOMES = {
    comp_economico: [t('Econômico', 'Economic'), t('PIB per capita', 'GDP per capita'), t('IBGE – PIB dos Municípios 2022 e Censo 2022', 'IBGE – Municipal GDP 2022 and 2022 Census')],
    comp_populacao: [t('População', 'Population'), t('população residente', 'resident population'), t('IBGE – Censo 2022', 'IBGE – 2022 Census')],
    comp_densidade: [t('Densidade', 'Density'), t('habitantes por km²', 'inhabitants per km²'), t('IBGE – Censo 2022', 'IBGE – 2022 Census')],
    comp_banda_larga_fixa: [t('Banda larga fixa', 'Fixed broadband'), t('acessos por 100 hab.', 'accesses per 100 inh.'), t('Anatel – dez./2022', 'Anatel – Dec./2022')],
    comp_movel_4g5g: [t('Móvel 4G/5G', '4G/5G mobile'), t('acessos por 100 hab.', 'accesses per 100 inh.'), t('Anatel – dez./2022', 'Anatel – Dec./2022')]};
  const P = Object.entries(d.pesos);
  v.innerHTML = `<p class="lead">${t('Como o ID5G é construído e o que ele significa.', 'How the ID5G is built and what it means.')}</p><div class="grid"><div class="card"><h3>${t('Componentes e pesos', 'Components and weights')}</h3><p class="sub">${t('Cada componente usa uma única variável, sem dupla contagem. Os pesos são definidos <i>a priori</i> e somam 1.', 'Each component uses a single variable, with no double counting. Weights are set <i>a priori</i> and sum to 1.')}</p>${bars(P.map(([k, w]) => ({l: NOMES[k][0], v: w * 100})), 50, x => nf(x, 1) + '%')}<table style="margin-top:10px"><tbody>${P.map(([k]) => `<tr><td><b>${NOMES[k][0]}</b> · ${NOMES[k][1]}</td><td style="color:var(--mute)">${NOMES[k][2]}</td></tr>`).join('')}</tbody></table></div>
  <div class="card"><h3>${t('Passo a passo', 'Step by step')}</h3><div class="steps"><div><b>${t('1. Winsorização', '1. Winsorization')}</b>${t('cada variável é limitada aos percentis 10 e 90.', 'each variable is capped at the 10th and 90th percentiles.')}</div><div><b>${t('2. Normalização', '2. Normalization')}</b>${t('escala mín–máx de 0 a 100 nos limites winsorizados.', 'min–max scaling from 0 to 100 within the winsorized bounds.')}</div><div><b>${t('3. Agregação', '3. Aggregation')}</b>${t('soma ponderada dos cinco componentes, de 0 a 100.', 'weighted sum of the five components, from 0 to 100.')}</div><div><b>${t('4. Classes', '4. Classes')}</b>${t('Muito Baixa &lt; 30 · Baixa 30–50 · Média 50–65 · Alta 65–80 · Muito Alta ≥ 80, com intervalos [a, b).', 'Very Low &lt; 30 · Low 30–50 · Medium 50–65 · High 65–80 · Very High ≥ 80, with intervals [a, b).')}</div><div><b>${t('5. Robustez', '5. Robustness')}</b>${t(`${nf(r.n)} vetores de pesos sorteados de uma Dirichlet centrada nos pesos-base (κ = ${r.kappa}): Spearman médio ${nf(r.spearman_media, 3)} (mínimo ${nf(r.spearman_min, 3)}).`, `${nf(r.n)} weight vectors drawn from a Dirichlet centred on the baseline weights (κ = ${r.kappa}): mean Spearman ${nf(r.spearman_media, 3)} (minimum ${nf(r.spearman_min, 3)}).`)}</div></div></div></div>
  <div class="grid"><div class="card"><h3>${t('Estabilidade das classes', 'Class stability')}</h3><p class="sub">${t(`Permanência na classe original nas simulações (κ = ${r.kappa}). Em média, ${nf(r.permanencia, 1)}%; ${nf(r.estavel_90, 1)}% dos municípios mantêm a classe em pelo menos 90% das simulações.`, `Retention of the original class across simulations (κ = ${r.kappa}). On average ${nf(r.permanencia, 1)}%; ${nf(r.estavel_90, 1)}% of municipalities keep their class in at least 90% of simulations.`)}</p><table><thead><tr><th>${t('Classe', 'Class')}</th><th class="num">${t('Municípios', 'Municipalities')}</th><th class="num">${t('Permanência', 'Retention')}</th><th class="num">${t('Estável 90%', 'Stable 90%')}</th></tr></thead><tbody>${r.por_classe.map(c => `<tr><td>${pill(c.classe)}</td><td class="num">${nf(c.municipios)}</td><td class="num">${nf(c.permanencia, 1)}%</td><td class="num">${nf(c.estavel_90, 1)}%</td></tr>`).join('')}</tbody></table></div>
  <div class="card"><h3>${t('Perto dos pontos de corte', 'Near the cut-offs')}</h3><p class="sub">${t('A instabilidade vem sobretudo dos limiares das classes.', 'Instability comes mainly from the class thresholds.')}</p>${bars([{l: t('Até 0,5 ponto', 'Up to 0.5 point'), v: r.perto_corte['ate_0,5'], c: '#ef3b2c'}, {l: t('Mais de 5 pontos', 'More than 5 points'), v: r.perto_corte['acima_de_5'], c: '#67000d'}], 100, x => nf(x, 1) + '%')}<p class="sub" style="margin-top:10px">${t('Percentual médio de simulações em que o município mantém a classe, segundo a distância do seu escore ao corte mais próximo.', 'Mean share of simulations in which a municipality keeps its class, by the distance of its score to the nearest cut-off.')}</p></div></div>
  <div class="card"><h3>${t('Limitações', 'Limitations')}</h3><table><tbody>
  <tr><td><b>${t('Pesos normativos', 'Normative weights')}</b></td><td>${t('são escolha dos autores; a análise de robustez mede a sensibilidade a perturbações em torno deles.', 'they are the authors’ choice; the robustness analysis measures sensitivity to perturbations around them.')}</td></tr>
  <tr><td><b>${t('Acessos, não cobertura', 'Accesses, not coverage')}</b></td><td>${t('a variável móvel mede linhas em uso por 100 habitantes, e não a área coberta pelo sinal.', 'the mobile variable counts lines in use per 100 inhabitants, not the area covered by the signal.')}</td></tr>
  <tr><td><b>${t('Sem custos', 'No costs')}</b></td><td>${t('o índice não inclui custo de implantação (backhaul, energia, topografia, espectro) e não indica onde a implantação comercial é viável.', 'the index does not include deployment cost (backhaul, energy, topography, spectrum) and does not show where commercial deployment is viable.')}</td></tr>
  <tr><td><b>${t('Índice relativo', 'Relative index')}</b></td><td>${t(`a winsorização satura as caudas: ${d.overview.n_teto} municípios atingem 100 em todos os componentes.`, `winsorization saturates the tails: ${d.overview.n_teto} municipalities score 100 on every component.`)}</td></tr>
  <tr><td><b>${t('Datas', 'Dates')}</b></td><td>${t('Censo (ago./2022), PIB (2022) e Anatel (dez./2022) têm datas de referência distintas.', 'Census (Aug./2022), GDP (2022) and Anatel (Dec./2022) have different reference dates.')}</td></tr>
  <tr><td><b>${t('Sem inferência espacial', 'No spatial inference')}</b></td><td>${t('a cartografia é descritiva; não há teste de autocorrelação espacial.', 'the maps are descriptive; there is no spatial autocorrelation test.')}</td></tr></tbody></table></div>`;
};

R.dados = async v => {
  const d = await dados(), rel = d.relatorio;
  const quando = rel ? t(`Gerado em <b>${esc(rel.quando)}</b> · documento ${esc(rel.id)}.`, `Generated on <b>${esc(rel.quando)}</b> · document ${esc(rel.id)}.`) : t('O relatório ainda não foi gerado: execute <code>python scripts/06_technical_report.py</code>.', 'The report has not been generated yet: run <code>python scripts/06_technical_report.py</code>.');
  v.innerHTML = `<p class="lead">${t('Resultados do pipeline deste repositório para os 5.570 municípios.', 'Pipeline results from this repository for the 5,570 municipalities.')}</p>
  <div class="card" style="border-left:4px solid var(--acc);margin-bottom:18px"><h3>${t('Relatório técnico (PDF)', 'Technical report (PDF)')}</h3><p class="sub">${t('Capa com data e hora de geração, sumário, dados e fontes, metodologia, resultados por classe, região, UF e porte, componentes, robustez, conclusões, limitações e dicionário de dados (cerca de 14 páginas, com as figuras do artigo).', 'Cover with generation date and time, contents, data and sources, methodology, results by class, region, state and size, components, robustness, conclusions, limitations and data dictionary (about 14 pages, with the article’s figures).')}</p><p class="sub">${quando} ${t('Para gerar uma nova versão com a data e a hora atuais, execute <code>python scripts/06_technical_report.py</code>. O relatório é emitido em português.', 'To produce a new version with the current date and time, run <code>python scripts/06_technical_report.py</code>. The report is issued in Portuguese.')}</p>${rel ? `<a class="btn" id="btpdf" href="${PDF}" download="relatorio_tecnico_id5g.pdf">${t('Baixar relatório técnico (PDF)', 'Download technical report (PDF)')}</a> <a class="btn ghost" href="${PDF}" target="_blank" rel="noopener">${t('Abrir no navegador', 'Open in browser')}</a>` : ''}</div>
  <div class="dl"><div class="card"><h3>${t('ID5G por município (CSV)', 'ID5G by municipality (CSV)')}</h3><p>${t('Variáveis de entrada, os cinco componentes, o índice e a classe.', 'Input variables, the five components, the index and the class.')}</p><a class="btn" id="btcsv" href="${CSV}" download="id5g_municipios.csv">${t('Baixar CSV', 'Download CSV')}</a></div><div class="card"><h3>${t('Código e reprodução', 'Code and reproduction')}</h3><p>${t('Instruções para reproduzir o índice, a robustez, os números do artigo, as figuras e o relatório estão no README do repositório.', 'Instructions to reproduce the index, the robustness analysis, the article’s numbers, the figures and the report are in the repository README.')}</p></div></div><div class="note" style="margin-top:18px">${t('Fontes: IBGE (Censo 2022 e PIB dos Municípios 2022, via SIDRA) e Anatel (acessos de banda larga fixa e de telefonia móvel 4G/5G, dez./2022).', 'Sources: IBGE (2022 Census and 2022 Municipal GDP, via SIDRA) and Anatel (fixed broadband and 4G/5G mobile accesses, Dec./2022).')}</div><p class="sub" id="dlmsg" aria-live="polite" style="margin-top:10px"></p>`;
  if ($('#btpdf')) $('#btpdf').onclick = e => baixar(e, 'relatorio_tecnico_id5g.pdf', async () => (await fetch(PDF)).blob());
  $('#btcsv').onclick = e => baixar(e, 'id5g_municipios.csv', async () => CSV ? (await fetch(CSV)).blob() : toCSV(d));
};

async function route(topo = true) {
  const p = location.hash.replace('#/', '') || 'visao', pg = PAGES.find(x => x[0] == p) || PAGES[0];
  document.querySelectorAll('nav a').forEach(a => a.classList.toggle('on', a.dataset.p == pg[0]));
  $('#titulo').textContent = t(pg[1], pg[2]); $('#side').classList.remove('open');
  document.title = 'ID5G · ' + t('Prontidão municipal para o 5G', 'Municipal 5G readiness');
  const v = $('#view'); if (topo) v.innerHTML = `<p class="lead">${t('Carregando…', 'Loading…')}</p>`;
  try { await R[pg[0]](v); } catch (e) { v.innerHTML = `<div class="note">${t('Não foi possível carregar os dados. Gere dashboard/data.json com <code>python scripts/07_dashboard_data.py</code> e abra o painel por um servidor local (<code>python -m http.server</code> na raiz do repositório).', 'The data could not be loaded. Generate dashboard/data.json with <code>python scripts/07_dashboard_data.py</code> and open the dashboard through a local server (<code>python -m http.server</code> at the repository root).')}</div>`; console.error(e); }
  if (topo) window.scrollTo(0, 0);
}
moldura();
addEventListener('hashchange', () => route());
route();
$('#lb').onclick = () => $('#lb').hidden = true;
