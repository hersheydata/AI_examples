// One uploaded file (macro_daily.json) holds every dataset as a top-level key.
dash.loader('meta', {description: '파일의 meta 키: 수집 기준일과 실패한 소스', fn: ({answer}) => answer.meta});
dash.loader('kpis', {description: '파일의 kpis 키: 자산별 최신 값과 기간별 변화', fn: ({answer}) => answer.kpis});
dash.loader('macro', {description: '파일의 macro 키: 미국·한국 월간 지표', fn: ({answer}) => answer.macro});
dash.loader('policy', {description: '파일의 policy 키: 정책금리', fn: ({answer}) => answer.policy});
dash.loader('futures', {description: '파일의 futures 키: 연방기금선물 내재금리', fn: ({answer}) => answer.futures});
dash.loader('curve', {description: '파일의 curve 키: 미국 국채 수익률 곡선', fn: ({answer}) => answer.curve});
dash.loader('history', {description: '파일의 history 키: 최근 1년 일별 값', fn: ({answer}) => answer.history});
dash.loader('news', {description: '파일의 news 키: 섹션별 헤드라인', fn: ({answer}) => answer.news});
dash.loader('brief', {description: '파일의 brief 키: 헤드라인 요약', fn: ({answer}) => answer.brief});
dash.loader('tech_schema', {description: '파일의 tech_schema 키: TechCrunch 기술 분야(MECE)와 렌즈 정의', fn: ({answer}) => answer.tech_schema || []});
dash.loader('tech_news', {description: '파일의 tech_news 키: 분야별 최근 기사 3건', fn: ({answer}) => answer.tech_news || []});
dash.loader('geo_schema', {description: '파일의 geo_schema 키: 지정학 지역(MECE)과 렌즈 정의', fn: ({answer}) => answer.geo_schema || []});
dash.loader('geo_news', {description: '파일의 geo_news 키: 지역별 주요 기사 4건', fn: ({answer}) => answer.geo_news || []});
dash.loader('tech_takeaways', {description: '파일의 tech_takeaways 키: 분야 카드별 핵심 요약 3줄 (Claude 작성)', fn: ({answer}) => answer.tech_takeaways || []});
dash.loader('geo_takeaways', {description: '파일의 geo_takeaways 키: 지역 카드별 핵심 요약 3줄 (Claude 작성)', fn: ({answer}) => answer.geo_takeaways || []});
dash.loader('article', {description: '파일의 article 키: 요약 리포트 본문 (제목·리드·소제목·문단 순서대로)', fn: ({answer}) => answer.article || []});

dash.calc('rebased', {
  title: 'Rebase 100 (1년 전 = 100)',
  description: '금·TLT·IEF·달러인덱스를 네 자산이 모두 값을 가진 첫 날을 100으로 환산',
  inputs: ['history'],
  fn: (history) => {
    const keys = ['gold', 'tlt', 'ief', 'dxy'];
    const byDate = new Map();
    for (const row of history) {
      if (!keys.includes(row.key)) continue;
      if (!byDate.has(row.date)) byDate.set(row.date, {date: row.date});
      byDate.get(row.date)[row.key] = row.value;
    }
    const days = [...byDate.values()].filter((d) => keys.every((k) => d[k] != null)).sort((a, b) => (a.date < b.date ? -1 : 1));
    if (!days.length) return [];
    const base = days[0];
    return days.map((d) => Object.fromEntries([['date', d.date], ...keys.map((k) => [k, Math.round((d[k] / base[k]) * 1000) / 10])]));
  },
});

const fmt = (v, digits = 2) => Number(v).toLocaleString('en-US', {minimumFractionDigits: digits, maximumFractionDigits: digits});
const rows = (id) => { const s = dash.data(id); return s.status === 'ok' ? s.data : null; };
const stateWord = (id) => (dash.data(id).status === 'error' ? '데이터를 불러오지 못했습니다.' : '—');
const parseDay = d3.utcParse('%Y-%m-%d');
const shortDay = d3.utcFormat('%m/%d');
const delta = (v, unit) => (v == null ? '—' : `${v > 0 ? '▲ +' : v < 0 ? '▼ ' : '– '}${fmt(v, unit === 'bp' ? 0 : 2)}${unit}`);
const dir = (v) => (v > 0 ? 'up' : v < 0 ? 'down' : 'flat');
const pick = (el) => {
  const data = rows(el.dataset.source);
  if (!data) return null;
  if (el.dataset.row != null) return data[+el.dataset.row];
  const [col, value] = el.dataset.where.split('=');
  return data.find((r) => String(r[col]) === value);
};
const put = (el, text) => {
  el.textContent = text;
  el.classList.toggle('dash-skeleton', dash.data(el.dataset.source).status === 'loading');
};
const state = {range: 90, tab: 'price'};

// ---- words and numbers ----------------------------------------------------
dash.draw('txt', (el) => { const r = pick(el); put(el, r && r[el.dataset.field] ? String(r[el.dataset.field]) : '—'); });
dash.draw('num', (el) => {
  const r = pick(el), v = r ? r[el.dataset.field] : null;
  put(el, v == null ? '—' : fmt(v, +(el.dataset.digits ?? 2)) + (el.dataset.unit || ''));
});
dash.draw('delta', (el) => {
  const r = pick(el), v = r ? r[el.dataset.field] : null;
  put(el, r ? delta(v, r.chg_unit) : '—');
  el.dataset.dir = dir(v);
});

// ---- tables ---------------------------------------------------------------
const tr = (key, cells) => {
  const row = document.createElement('tr');
  row.dataset.key = encodeURIComponent(key);
  for (const c of cells) {
    const td = document.createElement('td');
    td.textContent = c.text ?? c;
    if (c.dir) td.dataset.dir = c.dir;
    row.append(td);
  }
  return row;
};
const message = (tbody, text) => {
  const row = document.createElement('tr'), td = document.createElement('td');
  td.colSpan = 7; td.className = 'mt-msg'; td.textContent = text;
  row.append(td); tbody.replaceChildren(row);
};
dash.draw('kpi-rows', (tbody) => {
  const data = rows('kpis');
  if (!data) return message(tbody, stateWord('kpis'));
  const sections = tbody.dataset.section.split(',');
  const cols = [...tbody.closest('table').querySelectorAll('th')].map((th) => th.dataset.field).filter((f) => f && f.startsWith('chg_'));
  tbody.replaceChildren(...data.filter((r) => sections.includes(r.section)).map((r) => tr(r.key, [
    r.label, fmt(r.value, r.digits) + r.unit, ...cols.map((c) => ({text: delta(r[c], r.chg_unit), dir: dir(r[c])})),
  ])));
});
dash.draw('macro-rows', (tbody) => {
  const data = rows('macro');
  if (!data) return message(tbody, stateWord('macro'));
  const num = (v, r) => (v == null ? '—' : fmt(v, r.digits) + r.unit);
  tbody.replaceChildren(...data.filter((r) => r.section === tbody.dataset.section).map((r) => tr(r.indicator, [
    r.indicator, num(r.us_value, r), r.us_period || '—', num(r.us_prev, r), num(r.kr_value, r), r.kr_period || '—', num(r.kr_prev, r),
  ])));
});

// ---- news brief -----------------------------------------------------------
const briefList = (ul, test) => {
  const data = rows('brief');
  const items = data ? data.filter(test) : [];
  const texts = items.length ? items : [{text: data ? '오늘 작성된 요약이 없습니다.' : stateWord('brief')}];
  ul.replaceChildren(...texts.map((r) => {
    const li = document.createElement('li');
    li.textContent = r.text;
    if (r.id) Object.assign(li.dataset, {source: 'brief', field: 'text', where: `id=${r.id}`});
    return li;
  }));
};
dash.draw('brief-top', (ul) => briefList(ul, (r) => r.section === 'top'));
dash.draw('brief-sec', (ul) => briefList(ul, (r) => r.section === state.tab));
dash.draw('news', (ol) => {
  const data = rows('news');
  const items = data ? data.filter((r) => r.section === state.tab) : [];
  if (!items.length) { const li = document.createElement('li'); li.textContent = data ? '수집된 헤드라인이 없습니다.' : stateWord('news'); return ol.replaceChildren(li); }
  ol.replaceChildren(...items.map((r) => {
    const li = document.createElement('li');
    const safe = /^https?:\/\//.test(r.link || '');
    const title = document.createElement(safe ? 'a' : 'span');
    title.textContent = r.title;
    if (safe) Object.assign(title, {href: r.link, target: '_blank', rel: 'noopener noreferrer'});
    const meta = document.createElement('span');
    meta.className = 'mt-news-meta';
    meta.textContent = [r.source, r.published ? shortDay(new Date(r.published)) : ''].filter(Boolean).join(' · ');
    li.append(title, meta);
    return li;
  }));
});
document.querySelectorAll('[data-news-tab]').forEach((btn) => btn.addEventListener('click', () => {
  state.tab = btn.dataset.newsTab;
  document.querySelectorAll('[data-news-tab]').forEach((b) => b.setAttribute('aria-selected', String(b === btn)));
  dash.draw('brief-sec'); dash.draw('news');
}));
document.querySelectorAll('[data-range]').forEach((btn) => btn.addEventListener('click', () => {
  state.range = +btn.dataset.range;
  document.querySelectorAll('[data-range]').forEach((b) => b.setAttribute('aria-pressed', String(b === btn)));
  dash.draw('line');
}));
dash.onData(() => {
  const meta = rows('meta');
  document.querySelectorAll('#mt-err').forEach((p) => { p.hidden = !(meta && meta[0] && meta[0].errors); });
});

// ---- report (narrative article) -------------------------------------------
dash.draw('art-body', (el) => {
  const data = rows('article');
  const body = data ? data.filter((r) => r.kind === 'h2' || r.kind === 'p') : [];
  if (!body.length) {
    const p = document.createElement('p');
    p.className = 'mt-note';
    p.textContent = data ? '오늘 작성된 요약 리포트가 없습니다. 대시보드 탭에서 수치를 확인하세요.' : stateWord('article');
    el.classList.toggle('dash-skeleton', dash.data('article').status === 'loading');
    return el.replaceChildren(p);
  }
  el.classList.remove('dash-skeleton');
  el.replaceChildren(...body.map((r) => {
    const node = document.createElement(r.kind === 'h2' ? 'h3' : 'p');
    node.className = r.kind === 'h2' ? 'mt-art-h' : 'mt-art-p';
    node.textContent = r.text;
    Object.assign(node.dataset, {source: 'article', field: 'text', where: `id=${encodeURIComponent(r.id)}`});
    return node;
  }));
});

// ---- tech trends ----------------------------------------------------------
const el = (tag, cls, text) => { const n = document.createElement(tag); if (cls) n.className = cls; if (text != null) n.textContent = text; return n; };
// key takeaways: up to 3 bullets per card, drawn inside the card's drawing (hidden when none)
const takeaways = (source, field, id) => {
  const items = (rows(source) || []).filter((r) => r[field] === id).sort((a, b) => a.n - b.n).slice(0, 3);
  if (!items.length) return null;
  const box = el('div', 'mt-take');
  box.append(el('p', 'mt-take-h', '핵심 요약'));
  const ul = el('ul', 'mt-take-list');
  for (const r of items) {
    const li = el('li', null, r.text);
    Object.assign(li.dataset, {source, field: 'text', where: `id=${r.id}`});
    ul.append(li);
  }
  box.append(ul);
  return box;
};
dash.draw('tech-grid', (grid) => {
  const schema = rows('tech_schema'), news = rows('tech_news');
  const domains = (schema || []).filter((r) => r.type === 'domain').sort((a, b) => a.order - b.order);
  if (!domains.length) {
    grid.classList.toggle('dash-skeleton', dash.data('tech_schema').status === 'loading');
    return grid.replaceChildren(el('p', 'mt-note', schema ? '분야 정의가 없습니다.' : stateWord('tech_schema')));
  }
  grid.classList.remove('dash-skeleton');
  const lensName = Object.fromEntries((schema || []).filter((r) => r.type === 'lens').map((r) => [r.id, r.name_ko]));
  grid.replaceChildren(...domains.map((d) => {
    const card = el('article', 'mt-card mt-tech-card');
    card.id = `tech-${d.id}`;
    const head = el('div', 'mt-tech-head');
    const name = el('h3', 'mt-h3', d.name_ko);
    Object.assign(name.dataset, {source: 'tech_schema', field: 'name_ko', where: `id=${d.id}`});
    head.append(name, el('span', 'mt-tech-en', d.name_en));
    const scope = el('p', 'mt-note', d.scope);
    Object.assign(scope.dataset, {source: 'tech_schema', field: 'scope', where: `id=${d.id}`});
    const items = (news || []).filter((n) => n.domain === d.id).sort((a, b) => a.rank - b.rank);
    const list = el('ol', 'mt-tech-list');
    if (!items.length) list.append(el('li', 'mt-note', news ? '최근 기사가 없습니다.' : stateWord('tech_news')));
    for (const n of items) {
      const li = el('li');
      const safe = /^https?:\/\//.test(n.link || '');
      const title = el(safe ? 'a' : 'span', 'mt-tech-title', n.title_ko || n.title);
      if (safe) Object.assign(title, {href: n.link, target: '_blank', rel: 'noopener noreferrer'});
      Object.assign(title.dataset, {source: 'tech_news', field: n.title_ko ? 'title_ko' : 'title', where: `id=${n.id}`});
      li.append(title);
      if (n.title_ko) li.append(el('span', 'mt-tech-orig', n.title));
      const lenses = (n.lenses || '').split(',').map((s) => lensName[s.trim()]).filter(Boolean);
      const outlet = n.outlet && n.outlet !== 'TechCrunch' ? n.outlet : '';
      li.append(el('span', 'mt-news-meta', [outlet, n.published ? n.published.slice(5).replace('-', '/') : '', ...lenses].filter(Boolean).join(' · ')));
      list.append(li);
    }
    card.append(...[head, scope, takeaways('tech_takeaways', 'domain', d.id), list].filter(Boolean));
    return card;
  }));
});
dash.draw('tech-schema-rows', (tbody) => {
  const data = rows('tech_schema');
  if (!data) return message(tbody, stateWord('tech_schema'));
  const sorted = [...data].sort((a, b) => (a.type === b.type ? a.order - b.order : a.type === 'domain' ? -1 : 1));
  tbody.replaceChildren(...sorted.map((r) => {
    const row = tr(r.id, [r.type === 'lens' ? `렌즈: ${r.name_ko}` : `${r.order}. ${r.name_ko}`, r.scope, r.tc_topics]);
    if (r.type === 'lens') row.className = 'mt-tech-lens';
    return row;
  }));
});

// ---- freshness line for the news tabs ----------------------------------------
dash.draw('fresh', (p) => {
  const r = (rows(p.dataset.source) || [])[0];
  if (!r) { p.textContent = ''; p.hidden = true; return; }
  p.hidden = false;
  const at = r.fetched_at ? `마지막 수집 ${r.fetched_at.replace('T', ' ').slice(0, 16)} KST` : `마지막 수집 ${r.as_of}`;
  p.dataset.stale = String((r.stale_days || 0) > 1);
  p.textContent = (r.stale_days || 0) > 1 ? `${at} · ${r.stale_days}일 전 데이터입니다. 최신 수집이 실패해 직전 결과를 보여 줍니다.` : at;
});

// ---- geopolitics -----------------------------------------------------------
dash.draw('geo-grid', (grid) => {
  const schema = rows('geo_schema'), news = rows('geo_news');
  const regions = (schema || []).filter((r) => r.type === 'region').sort((a, b) => a.order - b.order);
  if (!regions.length) {
    grid.classList.toggle('dash-skeleton', dash.data('geo_schema').status === 'loading');
    return grid.replaceChildren(el('p', 'mt-note', schema ? '아직 수집된 지정학 데이터가 없습니다.' : stateWord('geo_schema')));
  }
  grid.classList.remove('dash-skeleton');
  const lensName = Object.fromEntries((schema || []).filter((r) => r.type === 'lens').map((r) => [r.id, r.name_ko]));
  grid.replaceChildren(...regions.map((d) => {
    const card = el('article', 'mt-card mt-tech-card');
    card.id = `geo-${d.id}`;
    const head = el('div', 'mt-tech-head');
    const name = el('h3', 'mt-h3', d.name_ko);
    Object.assign(name.dataset, {source: 'geo_schema', field: 'name_ko', where: `id=${d.id}`});
    head.append(name, el('span', 'mt-tech-en', d.name_en));
    const items = (news || []).filter((n) => n.region === d.id).sort((a, b) => a.rank - b.rank);
    const list = el('ol', 'mt-tech-list');
    if (!items.length) list.append(el('li', 'mt-note', news ? '최근 기사가 없습니다.' : stateWord('geo_news')));
    for (const n of items) {
      const li = el('li');
      const safe = /^https?:\/\//.test(n.link || '');
      const title = el(safe ? 'a' : 'span', 'mt-tech-title', n.title);
      if (safe) Object.assign(title, {href: n.link, target: '_blank', rel: 'noopener noreferrer'});
      Object.assign(title.dataset, {source: 'geo_news', field: 'title', where: `id=${n.id}`});
      li.append(title);
      const lenses = (n.lenses || '').split(',').map((s) => lensName[s.trim()]).filter(Boolean);
      const cover = n.coverage ? `관련 보도 ${n.coverage}건` : '';
      li.append(el('span', 'mt-news-meta', [n.source, n.published ? n.published.slice(5).replace('-', '/') : '', cover, ...lenses].filter(Boolean).join(' · ')));
      if (n.markets) li.append(el('span', 'mt-geo-mkt', `시장 연결: ${n.markets}`));
      list.append(li);
    }
    card.append(...[head, el('p', 'mt-note', d.scope), takeaways('geo_takeaways', 'region', d.id), list].filter(Boolean));
    return card;
  }));
});
dash.draw('geo-lens-counts', (box) => {
  const schema = rows('geo_schema'), news = rows('geo_news');
  const lenses = (schema || []).filter((r) => r.type === 'lens').sort((a, b) => a.order - b.order);
  if (!lenses.length || !news || !news.length) return box.replaceChildren();
  box.replaceChildren(el('span', 'mt-note', '렌즈별 기사 수'), ...lenses.map((l) => {
    const count = news.filter((n) => (n.lenses || '').split(',').map((s) => s.trim()).includes(l.id)).length;
    return el('span', 'mt-tag', `${l.name_ko} ${count} · ${l.market}`);
  }));
});
dash.draw('geo-schema-rows', (tbody) => {
  const data = rows('geo_schema');
  if (!data) return message(tbody, stateWord('geo_schema'));
  if (!data.length) return message(tbody, '아직 수집된 지정학 데이터가 없습니다.');
  const sorted = [...data].sort((a, b) => (a.type === b.type ? a.order - b.order : a.type === 'region' ? -1 : 1));
  tbody.replaceChildren(...sorted.map((r) => {
    const row = tr(r.id, [r.type === 'lens' ? `렌즈: ${r.name_ko}` : `${r.order}. ${r.name_ko}`, r.scope, r.market || '—']);
    if (r.type === 'lens') row.className = 'mt-tech-lens';
    return row;
  }));
});

// ---- pages: 요약 리포트 / 대시보드 / 테크 트렌드 / 지정학 ------------------------------
const showPage = (name, link = true) => {
  document.querySelectorAll('[data-page]').forEach((b) => b.setAttribute('aria-selected', String(b.dataset.page === name)));
  document.querySelectorAll('.mt-page').forEach((sec) => { sec.hidden = sec.id !== name; });
  if (link) dash.setLink(name);
};
document.querySelectorAll('[data-page]').forEach((btn) => btn.addEventListener('click', () => showPage(btn.dataset.page)));
{
  const hash = decodeURIComponent(location.hash.slice(1));
  const target = hash && document.getElementById(hash);
  const page = target && target.closest('.mt-page');
  if (page && page.id !== 'report') showPage(page.id, false);
}
let printOpen = null;
window.addEventListener('beforeprint', () => {
  if (printOpen) return;
  printOpen = [...document.querySelectorAll('.mt-page')].filter((sec) => !sec.hidden).map((sec) => sec.id);
  document.querySelectorAll('.mt-page').forEach((sec) => { sec.hidden = false; });
});
window.addEventListener('afterprint', () => {
  if (!printOpen) return;
  document.querySelectorAll('.mt-page').forEach((sec) => { sec.hidden = !printOpen.includes(sec.id); });
  printOpen = null;
});

// ---- charts ---------------------------------------------------------------
const DASHES = [null, '5 4', '1 4'];
// series: [{name, color, dash (0 solid | 1 dashed | 2 dotted), dots, pts: [{x, y}]}]
function chart(el, {series, time, domain, digits = 2, unit = '', ref, label, xFormat}) {
  el.replaceChildren();
  series = series.map((s) => ({...s, pts: s.pts.filter((p) => p.y != null)})).filter((s) => s.pts.length);
  if (!series.length) { el.textContent = stateWord(el.dataset.source.split(' ')[0]); return; }
  const plot = d3.select(el).append('div').attr('class', 'mt-plot');
  if (series.length > 1) {
    const legend = plot.append('div').attr('class', 'mt-legend');
    for (const s of series) {
      const item = legend.append('span');
      item.append('i').attr('class', 'mt-swatch').attr('data-dash', s.dash || 0).style('border-color', s.color);
      item.append('span').text(s.name);
    }
  }
  const all = series.flatMap((s) => s.pts);
  const width = Math.max(el.clientWidth, 220), height = 210;
  let [lo, hi] = d3.extent(all.map((p) => p.y).concat(ref ? [ref.y] : []));
  const pad = (hi - lo) * 0.1 || Math.abs(hi) * 0.01 || 1;
  const y = d3.scaleLinear([lo - pad, hi + pad], [height - 26, 10]).nice(4);
  const ticks = y.ticks(4), tick = (v) => fmt(v, digits);
  const left = d3.max(ticks, (t) => tick(t).length) * 6.8 + 10;
  const x = time ? d3.scaleUtc(d3.extent(all, (p) => p.x), [left, width - 14]) : d3.scalePoint(domain, [left, width - 14]).padding(0.4);
  const svg = plot.append('svg').attr('width', width).attr('height', height).attr('role', 'img').attr('aria-label', label);

  const grid = svg.append('g');
  grid.selectAll('line').data(ticks).join('line').attr('x1', left).attr('x2', width - 14).attr('y1', y).attr('y2', y).style('stroke', 'var(--cds-chart-grid)');
  grid.selectAll('text').data(ticks).join('text').attr('x', left - 8).attr('y', y).attr('dy', '0.32em').attr('text-anchor', 'end').text(tick);
  const xs = time ? x.ticks(Math.max(2, Math.floor((width - left) / 90))) : domain.filter((_, i) => i % Math.ceil((domain.length * 58) / (width - left)) === 0);
  svg.append('g').selectAll('text').data(xs).join('text').attr('x', (d) => x(d)).attr('y', height - 6).attr('text-anchor', 'middle').text((d) => (time ? shortDay(d) : xFormat ? xFormat(d) : d));
  if (ref) {
    svg.append('line').attr('x1', left).attr('x2', width - 14).attr('y1', y(ref.y)).attr('y2', y(ref.y)).style('stroke', 'var(--cds-chart-reference)').attr('stroke-dasharray', '2 3');
    svg.append('text').attr('x', width - 14).attr('y', y(ref.y) - 5).attr('text-anchor', 'end').text(ref.label);
  }
  const line = d3.line().x((p) => x(p.x)).y((p) => y(p.y));
  for (const s of series) {
    svg.append('path').attr('d', line(s.pts)).attr('fill', 'none').attr('stroke-width', 2).attr('stroke-linejoin', 'round').attr('stroke-dasharray', DASHES[s.dash || 0]).style('stroke', s.color);
    if (s.dots) svg.append('g').selectAll('circle').data(s.pts).join('circle').attr('cx', (p) => x(p.x)).attr('cy', (p) => y(p.y)).attr('r', 4).style('fill', s.color).style('stroke', 'var(--color-panel)').attr('stroke-width', 2);
  }

  // hover: crosshair + tooltip listing every series at the nearest x
  const cross = svg.append('line').attr('y1', 10).attr('y2', height - 26).style('stroke', 'var(--cds-chart-axis)').style('display', 'none');
  const marks = svg.append('g');
  const tip = plot.append('div').attr('class', 'mt-tip').style('display', 'none');
  const xsAll = time ? [...new Set(all.map((p) => +p.x))].sort((a, b) => a - b).map((t) => new Date(t)) : domain;
  const hide = () => { cross.style('display', 'none'); tip.style('display', 'none'); marks.selectAll('*').remove(); };
  svg.append('rect').attr('x', left).attr('y', 0).attr('width', width - 14 - left).attr('height', height).attr('fill', 'transparent')
    .on('pointerleave', hide)
    .on('pointermove', (event) => {
      const [px] = d3.pointer(event);
      const at = xsAll.reduce((best, d) => (Math.abs(x(d) - px) < Math.abs(x(best) - px) ? d : best), xsAll[0]);
      const hits = series.map((s) => ({s, p: s.pts.find((p) => +p.x === +at || p.x === at)})).filter((h) => h.p);
      if (!hits.length) return hide();
      cross.style('display', null).attr('x1', x(at)).attr('x2', x(at));
      marks.selectAll('circle').data(hits).join('circle').attr('cx', x(at)).attr('cy', (h) => y(h.p.y)).attr('r', 4).style('fill', (h) => h.s.color).style('stroke', 'var(--color-panel)').attr('stroke-width', 2);
      tip.style('display', null).html('');
      tip.append('div').attr('class', 'mt-tip-date').text(time ? d3.utcFormat('%Y-%m-%d')(at) : xFormat ? xFormat(at) : at);
      for (const h of hits) {
        const row = tip.append('div').attr('class', 'mt-tip-row');
        row.append('i').attr('class', 'mt-swatch').attr('data-dash', h.s.dash || 0).style('border-color', h.s.color);
        row.append('span').text(h.s.name);
        row.append('b').text(fmt(h.p.y, digits) + unit);
      }
      const box = tip.node().offsetWidth;
      tip.style('left', `${Math.max(0, Math.min(width - box, x(at) + 12 + box > width ? x(at) - box - 12 : x(at) + 12))}px`);
    });
}

dash.draw('line', (el) => {
  const data = rows('history');
  if (!data) { el.replaceChildren(); el.textContent = stateWord('history'); return; }
  const keys = el.dataset.keys.split(','), names = el.dataset.names.split(',');
  const last = d3.max(data, (r) => r.date);
  const from = d3.utcFormat('%Y-%m-%d')(d3.utcDay.offset(parseDay(last), -state.range));
  chart(el, {
    time: true, digits: +el.dataset.digits, label: `${names.join(', ')} 일별 추이`,
    series: keys.map((key, i) => ({name: names[i], color: dash.colors[i], pts: data.filter((r) => r.key === key && r.date >= from).map((r) => ({x: parseDay(r.date), y: r.value}))})),
  });
});
dash.draw('spark', (el) => {
  const data = rows('history');
  el.replaceChildren();
  if (!data) return;
  const pts = data.filter((r) => r.key === el.dataset.key).slice(-60).map((r) => r.value);
  if (pts.length < 2) return;
  const width = Math.max(el.clientWidth, 60), height = 32;
  const x = d3.scaleLinear([0, pts.length - 1], [2, width - 5]), y = d3.scaleLinear(d3.extent(pts), [height - 4, 4]);
  const svg = d3.select(el).append('svg').attr('width', width).attr('height', height).attr('role', 'img').attr('aria-label', '최근 60거래일 추이');
  svg.append('path').attr('d', d3.line().x((_, i) => x(i)).y((v) => y(v))(pts)).attr('fill', 'none').attr('stroke-width', 1.5).style('stroke', dash.colors[0]);
  svg.append('circle').attr('cx', x(pts.length - 1)).attr('cy', y(pts[pts.length - 1])).attr('r', 3).style('fill', dash.colors[0]);
});
dash.draw('curve', (el) => {
  const data = rows('curve');
  if (!data) { el.replaceChildren(); el.textContent = stateWord('curve'); return; }
  const of = (field) => data.map((r) => ({x: r.tenor, y: r[field]}));
  chart(el, {
    domain: data.map((r) => r.tenor), unit: '%', label: '미국 국채 수익률 곡선: 오늘, 1주 전, 1개월 전',
    series: [
      {name: '1개월 전', color: 'var(--cds-chart-muted)', dash: 2, pts: of('yield_1m')},
      {name: '1주 전', color: 'var(--cds-chart-muted)', dash: 1, pts: of('yield_1w')},
      {name: '최신', color: dash.colors[0], dots: true, pts: of('yield')},
    ],
  });
});
dash.draw('futures', (el) => {
  const data = rows('futures'), policy = rows('policy');
  if (!data) { el.replaceChildren(); el.textContent = stateWord('futures'); return; }
  const us = (policy || []).find((r) => r.area === 'US');
  const of = (field) => data.map((r) => ({x: r.contract, y: r[field]}));
  chart(el, {
    domain: data.map((r) => r.contract), digits: 3, unit: '%', label: '연방기금선물 계약월별 내재금리',
    xFormat: (c) => c.slice(2).replace('-', '/'),
    ref: us ? {y: us.rate, label: `현 기준금리 ${fmt(us.rate, 3)}%`} : null,
    series: [
      {name: '1주 전', color: 'var(--cds-chart-muted)', dash: 1, pts: of('implied_1w')},
      {name: '최신', color: dash.colors[0], dots: true, pts: of('implied')},
    ],
  });
});
dash.draw('rebase', (el) => {
  const data = rows('rebased');
  if (!data) { el.replaceChildren(); el.textContent = stateWord('rebased'); return; }
  const names = {gold: '금', tlt: 'TLT (20년+ 국채)', ief: 'IEF (7~10년 국채)', dxy: '달러인덱스'};
  chart(el, {
    time: true, digits: 1, label: '금, 미국 채권 ETF, 달러인덱스를 1년 전 100으로 환산한 추이', ref: {y: 100, label: '100'},
    series: Object.keys(names).map((key, i) => ({name: names[key], color: dash.colors[i], pts: data.map((r) => ({x: parseDay(r.date), y: r[key]}))})),
  });
});
