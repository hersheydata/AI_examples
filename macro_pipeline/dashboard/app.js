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
dash.loader('weekly', {description: '파일의 weekly 키: 주차별 위클리 요약 본문 (week = 그 주 월요일)', fn: ({answer}) => answer.weekly || []});
dash.loader('weekly_moves', {description: '파일의 weekly_moves 키: 주차별 자산 변화 (그 주 마지막 종가 대 전주 마지막 종가)', fn: ({answer}) => answer.weekly_moves || []});
dash.loader('re_article', {description: '파일의 re_article 키: 부동산 리포트 본문', fn: ({answer}) => answer.re_article || []});
dash.loader('re_kpis', {description: '파일의 re_kpis 키: 시장·금리·꼬마빌딩 핵심 수치', fn: ({answer}) => answer.re_kpis || []});
dash.loader('re_regions', {description: '파일의 re_regions 키: 지역별 주간 아파트값과 규제 여부', fn: ({answer}) => answer.re_regions || []});
dash.loader('re_prices', {description: '파일의 re_prices 키: 독산·일산 등 후보 시세', fn: ({answer}) => answer.re_prices || []});
dash.loader('re_types', {description: '파일의 re_types 키: 주거 유형 비교', fn: ({answer}) => answer.re_types || []});
dash.loader('re_loans', {description: '파일의 re_loans 키: 대출 상품 조건', fn: ({answer}) => answer.re_loans || []});
dash.loader('re_rules', {description: '파일의 re_rules 키: 주요 규제', fn: ({answer}) => answer.re_rules || []});
dash.loader('re_experts', {description: '파일의 re_experts 키: 꼬마빌딩 전문가 글 정리', fn: ({answer}) => answer.re_experts || []});
dash.loader('re_series', {description: '파일의 re_series 키: 거래량과 BIS 주택가격지수', fn: ({answer}) => answer.re_series || []});
dash.loader('re_news', {description: '파일의 re_news 키: 주제별 부동산 뉴스', fn: ({answer}) => answer.re_news || []});
dash.loader('re_couple_loans', {description: '파일의 re_couple_loans 키: 신혼부부 대출 조건', fn: ({answer}) => answer.re_couple_loans || []});
dash.loader('re_couple_homes', {description: '파일의 re_couple_homes 키: 신혼부부 분양·임대 유형', fn: ({answer}) => answer.re_couple_homes || []});

dash.loader('da_schema', {description: '파일의 da_schema 키: 디지털 자산 탭의 나라와 주제 정의', fn: ({answer}) => answer.da_schema || []});
dash.loader('da_brief', {description: '파일의 da_brief 키: 디지털 자산 핵심 결론 (Claude 작성)', fn: ({answer}) => answer.da_brief || []});
dash.loader('da_kpis', {description: '파일의 da_kpis 키: 스테이블코인·ETF·토큰화 시장 규모', fn: ({answer}) => answer.da_kpis || []});
dash.loader('da_prices', {description: '파일의 da_prices 키: 비트코인·이더리움·코인베이스·서클 최신 값', fn: ({answer}) => answer.da_prices || []});
dash.loader('da_cells', {description: '파일의 da_cells 키: 나라와 주제별 제도 현황', fn: ({answer}) => answer.da_cells || []});
dash.loader('da_outlook', {description: '파일의 da_outlook 키: 나라별 한 줄 판단과 다음 볼 것 (Claude 작성)', fn: ({answer}) => answer.da_outlook || []});
dash.loader('da_library', {description: '파일의 da_library 키: 기관 보고서 요약과 운용사 토큰화 사업 (Claude 작성)', fn: ({answer}) => answer.da_library || []});
dash.loader('da_news', {description: '파일의 da_news 키: 나라별 주요 기사', fn: ({answer}) => answer.da_news || []});

// rows {date, <key>: index} with every key at 100 on the first day all of them have a value
const rebase = (history, keys) => {
  const byDate = new Map();
  for (const row of history) {
    if (!keys.includes(row.key)) continue;
    if (!byDate.has(row.date)) byDate.set(row.date, {date: row.date});
    byDate.get(row.date)[row.key] = row.value;
  }
  const days = [...byDate.values()].filter((d) => keys.every((k) => d[k] != null)).sort((a, b) => (a.date < b.date ? -1 : 1));
  const base = days[0];
  return days.map((d) => Object.fromEntries([['date', d.date], ...keys.map((k) => [k, Math.round((d[k] / base[k]) * 1000) / 10])]));
};
dash.calc('da_rebased', {
  title: '비트코인·이더리움·금 (1년 전 = 100)',
  description: '비트코인·이더리움·금을 세 자산이 모두 값을 가진 첫 날을 100으로 환산',
  inputs: ['history'],
  fn: (history) => rebase(history, ['btc', 'eth', 'gold']),
});
dash.calc('rebased', {
  title: 'Rebase 100 (1년 전 = 100)',
  description: '금·TLT·IEF·달러인덱스를 네 자산이 모두 값을 가진 첫 날을 100으로 환산',
  inputs: ['history'],
  fn: (history) => rebase(history, ['gold', 'tlt', 'ief', 'dxy']),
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
const state = {range: 90, tab: 'price', week: null};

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
const artNode = (r, source) => {
  const node = document.createElement(r.kind === 'h2' ? 'h3' : 'p');
  node.className = {h2: 'mt-art-h', title: 'mt-art-title', dek: 'mt-art-dek'}[r.kind] || 'mt-art-p';
  node.textContent = r.text;
  Object.assign(node.dataset, {source, field: 'text', where: `id=${encodeURIComponent(r.id)}`});
  return node;
};
dash.draw('art-body', (el) => {
  const source = el.dataset.source;
  const data = rows(source);
  const body = data ? data.filter((r) => r.kind === 'h2' || r.kind === 'p') : [];
  if (!body.length) {
    const p = document.createElement('p');
    p.className = 'mt-note';
    p.textContent = data ? '오늘 작성된 요약 리포트가 없습니다. 대시보드 탭에서 수치를 확인하세요.' : stateWord(source);
    el.classList.toggle('dash-skeleton', dash.data(source).status === 'loading');
    return el.replaceChildren(p);
  }
  el.classList.remove('dash-skeleton');
  el.replaceChildren(...body.map((r) => artNode(r, source)));
});

// ---- weekly summary -------------------------------------------------------
// every week with prices or a written summary, newest first (a week is named by its Monday)
const weekList = () => [...new Set([...(rows('weekly_moves') || []), ...(rows('weekly') || [])].map((r) => r.week))].sort().reverse();
const currentWeek = (weeks) => (weeks.includes(state.week) ? state.week : weeks[0]);
const weekLabel = (week) => {
  const monday = parseDay(week), today = rows('meta')?.[0]?.as_of;
  const day = d3.utcFormat('%y.%m.%d'), ago = today ? d3.utcMonday.count(monday, parseDay(today)) : null;
  return `${ago == null ? '' : ago === 1 ? '직전 주 · ' : `${ago}주 전 · `}${day(monday)}~${shortDay(d3.utcDay.offset(monday, 6))}`;
};
const showWeek = (week) => { state.week = week; ['week-pick', 'week-lead', 'week-moves', 'week-body'].forEach((name) => dash.draw(name)); };
dash.draw('week-pick', (sel) => {
  const weeks = weekList(), written = new Set((rows('weekly') || []).map((r) => r.week));
  sel.replaceChildren(...weeks.map((w) => new Option(weekLabel(w) + (written.has(w) ? '' : ' (수치만)'), w)));
  sel.value = currentWeek(weeks) ?? '';
  sel.onchange = () => showWeek(sel.value);
  const at = weeks.indexOf(sel.value);
  document.querySelectorAll('[data-week-step]').forEach((b) => { b.disabled = !weeks[at + +b.dataset.weekStep]; });
});
document.querySelectorAll('[data-week-step]').forEach((btn) => btn.addEventListener('click', () => {
  const weeks = weekList(), next = weeks[weeks.indexOf(currentWeek(weeks)) + +btn.dataset.weekStep];
  if (next) showWeek(next);
}));
document.querySelectorAll('[data-jump]').forEach((btn) => btn.addEventListener('click', () => {
  const target = document.getElementById(btn.dataset.jump);
  if (target) target.scrollIntoView({behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth'});
}));
const weekText = (el, kinds) => {
  const week = currentWeek(weekList());
  el.replaceChildren(...(rows('weekly') || []).filter((r) => r.week === week && kinds.includes(r.kind)).map((r) => artNode(r, 'weekly')));
};
dash.draw('week-lead', (el) => {
  weekText(el, ['title', 'dek']);
  if (el.childElementCount) return;
  const p = document.createElement('p');
  p.className = 'mt-note';
  p.textContent = rows('weekly') ? '이 주는 작성된 요약 글이 없어 수치만 보여 드립니다.' : stateWord('weekly');
  el.append(p);
});
dash.draw('week-body', (el) => weekText(el, ['h2', 'p']));
dash.draw('week-moves', (tbody) => {
  const data = rows('weekly_moves'), week = currentWeek(weekList());
  const items = data ? data.filter((r) => r.week === week) : [];
  if (!items.length) return message(tbody, data ? '이 주의 수치가 없습니다.' : stateWord('weekly_moves'));
  tbody.replaceChildren(...items.map((r) => tr(r.id, [
    r.label, fmt(r.base, r.digits) + r.unit, fmt(r.last, r.digits) + r.unit, {text: delta(r.chg, r.chg_unit), dir: dir(r.chg)},
  ])));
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

// ---- metropolitan real estate -------------------------------------------------
// The reader's own numbers live only in their saved row (re_profile) and in the form, never in the data file.
const HOUSE_COST = {apt: 0.02, villa: 0.02, officetel: 0.055};  // tax, broker and registration, share of price
const HOUSE_NAME = {apt: '아파트', villa: '빌라', officetel: '오피스텔'};
const CASH_STEPS = [5000, 10000, 15000];
const ME_KEYS = ['income', 'cash', 'saving', 'birth', 'spouse_income', 'spouse_cash'];
const me = {...Object.fromEntries(ME_KEYS.map((k) => [k, null])), edited: false};
const won = (v) => {  // 만원 -> 억/만원
  const n = Math.round(v / 10) * 10;
  if (n < 10000) return `${fmt(n, 0)}만원`;
  return `${fmt(n / 10000, 2).replace(/\.?0+$/, '')}억`;
};
const payment = (loan, rate, years) => { const i = rate / 1200, n = years * 12; return loan * i / (1 - (1 + i) ** -n); };
const perWon = (rate, years) => payment(1, rate, years);
const incomeLimit = (l, income = me.income) => {
  if (l.limit_basis === 'none' || !income) return Infinity;
  const share = l.limit_basis === 'dti60' ? 0.6 : 0.4;
  return (income * share / 12) / perWon(l.calc_rate + (l.stress || 0), l.term);
};
const types = (l) => (l.house_types || '').split(',');
// {ok, text}: age by calendar year, so a birthday later this year is not assumed to have passed
const eligible = (l) => {
  if (l.income_cap && me.income > l.income_cap) return {ok: false, text: `소득 기준(${won(l.income_cap)}) 초과`};
  if (me.birth) {
    const oldest = +(rows('re_article')?.[0]?.as_of || String(new Date().getFullYear())).slice(0, 4) - me.birth;
    if (l.max_age && oldest - 1 > l.max_age) return {ok: false, text: `나이 기준(만 ${l.max_age}세) 초과`};
    if (l.min_age && oldest < l.min_age) return {ok: false, text: `${me.birth + l.min_age}년 생일부터 가능`};
  }
  if (l.income_cap && me.income >= l.income_cap * 0.95) return {ok: true, text: '소득이 기준선에 가까워 증빙 소득 확인 필요'};
  return {ok: true, text: '나이·소득 요건 충족'};
};
const buyLoans = () => (rows('re_loans') || []).filter((l) => l.kind === '구입');
const loanFor = (l, price, income) => Math.min(l.ltv * price, l.cap, incomeLimit(l, income));
const maxPrice = (l, cash, type, income) => {
  const k = HOUSE_COST[type], top = Math.min(l.cap, incomeLimit(l, income));
  return Math.min(cash / (1 - l.ltv + k), (cash + top) / (1 + k), l.price_cap || Infinity);
};
const bestLoan = (p, loans = buyLoans().filter((l) => eligible(l).ok), income = me.income) => {  // least cash, then lowest rate
  const options = loans.filter((l) => types(l).includes(p.type) && (!l.price_cap || p.price <= l.price_cap)).map((l) => {
    const loan = loanFor(l, p.price, income);
    return {l, loan, cash: p.price * (1 + HOUSE_COST[p.type]) - loan, monthly: payment(loan, l.calc_rate, l.term)};
  });
  return options.sort((a, b) => Math.round(a.cash - b.cash) || a.l.calc_rate - b.l.calc_rate)[0];
};
const ready = () => me.income > 0 && me.cash != null;
const ask = '연소득과 보유 현금을 입력하면 계산합니다.';
const srcLine = (r) => {
  const p = el('p', 'mt-re-src', '출처 ');
  const safe = /^https?:\/\//.test(r.link || '');
  const a = el(safe ? 'a' : 'span', null, r.source);
  if (safe) Object.assign(a, {href: r.link, target: '_blank', rel: 'noopener noreferrer'});
  p.append(a, ` · ${r.as_of} 기준`);
  return p;
};
const mark = (node, source, field, id) => { Object.assign(node.dataset, {source, field, where: `id=${encodeURIComponent(id)}`}); return node; };
const emptyBox = (box, id) => { const d = rows(id); if (d && d.length) return false; box.replaceChildren(el('p', 'mt-note', d ? '아직 데이터가 없습니다.' : stateWord(id))); return true; };

dash.draw('re-kpis', (box) => {
  if (emptyBox(box, 're_kpis')) return;
  box.replaceChildren(...rows('re_kpis').filter((r) => r.section === box.dataset.section).map((r) => {
    const card = el('article', 'mt-kpi');
    card.id = `re-kpi-${r.id}`;
    const signed = r.unit === '%' && /주간|지수/.test(r.label) && r.value > 0 ? '+' : '';
    card.append(el('h3', 'mt-kpi-label', r.label), mark(el('div', 'mt-kpi-value', signed + fmt(r.value, r.digits) + r.unit), 're_kpis', 'value', r.id), el('div', 'mt-kpi-foot', r.note), srcLine(r));
    return card;
  }));
});
dash.draw('re-verdict', (p) => {
  const prices = rows('re_prices'), loans = rows('re_loans');
  if (!prices || !loans) { p.textContent = '—'; return; }
  if (!ready()) { p.textContent = ask; return; }
  const fits = prices.map((r) => ({r, b: bestLoan(r)})).filter((x) => x.b).sort((a, b) => a.b.cash - b.b.cash);
  if (!fits.length) { p.textContent = '지금 조건으로 계산할 수 있는 상품이 없습니다.'; return; }
  const open = fits.filter((x) => x.b.cash <= me.cash);
  const next = fits.find((x) => x.b.cash > me.cash);
  const wait = next && me.saving > 0 ? ` 매월 ${won(me.saving)}씩 모으면 약 ${Math.ceil((next.b.cash - me.cash) / me.saving)}개월 걸립니다.` : '';
  const head = open.length ? `현금 ${won(me.cash)}으로 후보 ${fits.length}곳 중 ${open.length}곳을 살 수 있습니다.` : `현금 ${won(me.cash)}으로는 아직 살 수 있는 후보가 없습니다.`;
  p.textContent = head + (next ? ` 가장 가까운 다음 목표는 ${next.r.label}(${won(next.r.price)})이고, 현금 ${won(next.b.cash)}이 필요합니다.${wait}` : '');
});
const steps = () => [...new Set([me.cash, ...CASH_STEPS.filter((c) => c > (me.cash || 0))])].filter((c) => c != null);
dash.draw('re-scen-head', (thead) => {
  const tr0 = el('tr');
  tr0.append(el('th', null, '대출 상품'), ...(ready() ? steps() : []).map((c, i) => el('th', null, i ? `현금 ${won(c)}` : `지금 ${won(c)}`)));
  thead.replaceChildren(tr0);
});
dash.draw('re-scen', (tbody) => {
  if (!rows('re_loans')) return message(tbody, stateWord('re_loans'));
  if (!ready()) return message(tbody, ask);
  const lines = buyLoans().flatMap((l) => {
    const names = [...new Set(types(l).map((t) => HOUSE_NAME[t]))].filter(Boolean).join('·');
    const e = eligible(l);
    return [tr(l.id, [`${l.name} (${names})${e.ok ? '' : ' · ' + e.text}`, ...steps().map((c) => won(maxPrice(l, c, types(l)[0])))])];
  });
  const rent = rows('re_loans').find((l) => l.kind === '전세');
  if (rent) lines.push(tr(rent.id, [`${rent.name} · 보증금 상한`, ...steps().map((c) => won(Math.min(c / (1 - rent.ltv), c + rent.cap, rent.price_cap)))]));
  tbody.replaceChildren(...lines);
});
dash.draw('re-ladder', (box) => {
  if (emptyBox(box, 're_prices')) return;
  if (!ready()) return box.replaceChildren(el('p', 'mt-note', ask));
  const list = rows('re_prices').map((r) => ({r, b: bestLoan(r)}));
  const fits = list.filter((x) => x.b).sort((a, b) => a.b.cash - b.b.cash);
  const top = Math.max(me.cash, ...fits.map((x) => x.b.cash)) * 1.02;
  box.replaceChildren(...fits.map(({r, b}) => {
    const row = el('div', 'mt-re-row');
    row.id = `re-home-${r.id}`;
    const head = el('div', 'mt-re-row-head');
    const name = el('span');
    name.append(el('b', null, r.label), ` ${won(r.price)}`);
    const short = b.cash - me.cash;
    head.append(name, el('span', null, short <= 0 ? `필요 현금 ${won(b.cash)} · 지금 가능` : `필요 현금 ${won(b.cash)} · ${won(short)} 부족`));
    const bar = el('div', 'mt-re-bar'), fill = el('i'), now = el('u');
    fill.style.width = `${b.cash / top * 100}%`;
    fill.style.background = short <= 0 ? dash.colors[2] : dash.colors[0];
    now.style.left = `${me.cash / top * 100}%`;
    bar.append(fill, now);
    const share = b.monthly / (me.income / 12) * 100;
    const soon = /예정/.test(b.l.status) ? '(1월 출시 예정)' : '';
    const reg = (rows('re_regions') || []).find((g) => g.id === r.region);
    const permit = r.type === 'apt' && reg && reg.regulated ? ' · 토지거래허가, 2년 실거주' : '';
    row.append(head, bar, el('span', 'mt-re-src', `${b.l.name}${soon} ${won(b.loan)} · 월 ${fmt(b.monthly, 0)}만원(세전 월소득의 ${fmt(share, 0)}%)${permit}`));
    const src = srcLine(r);
    src.prepend(`${r.basis} · `);
    row.append(src);
    return row;
  }));
});
dash.draw('re-types', (box) => {
  if (emptyBox(box, 're_types')) return;
  box.replaceChildren(...rows('re_types').map((r) => {
    const card = el('article', 'mt-card mt-tech-card'), dl = el('dl', 'mt-re-dl');
    card.id = `re-type-${r.id}`;
    for (const [k, f] of [['장점', 'good'], ['주의', 'bad'], ['대출', 'loan'], ['취득세', 'tax']]) dl.append(el('dt', null, k), mark(el('dd', null, r[f]), 're_types', f, r.id));
    card.append(mark(el('h3', 'mt-h3', r.name), 're_types', 'name', r.id), mark(el('p', 'mt-note', r.what), 're_types', 'what', r.id), dl, srcLine(r));
    return card;
  }));
});
dash.draw('re-loans', (box) => {
  if (emptyBox(box, 're_loans')) return;
  box.replaceChildren(...rows('re_loans').map((r) => {
    const card = el('article', 'mt-card mt-tech-card'), head = el('div', 'mt-tech-head'), dl = el('dl', 'mt-re-dl');
    card.id = `re-loan-${r.id}`;
    head.append(mark(el('h3', 'mt-h3', r.name), 're_loans', 'name', r.id), mark(el('span', 'mt-tag', r.status), 're_loans', 'status', r.id));
    for (const [k, f] of [['대상', 'target'], ['금리', 'rate']]) dl.append(el('dt', null, k), mark(el('dd', null, r[f]), 're_loans', f, r.id));
    dl.append(el('dt', null, '한도'), el('dd', null, `${r.kind === '전세' ? '보증금' : '집값'}의 ${fmt(r.ltv * 100, 0)}%, 최대 ${won(r.cap)}`));
    if (r.kind === '구입' && me.income) dl.append(el('dt', null, '내 소득 한도'), el('dd', null, won(Math.min(r.cap, incomeLimit(r)))));
    card.append(head, el('p', 'mt-re-fit', me.income && me.birth ? eligible(r).text : '내 집 찾기에서 조건을 입력하면 자격을 확인합니다.'), dl, mark(el('p', 'mt-note', r.note), 're_loans', 'note', r.id), srcLine(r));
    return card;
  }));
});
dash.draw('re-rules', (ul) => {
  if (emptyBox(ul, 're_rules')) return;
  ul.replaceChildren(...rows('re_rules').map((r) => { const li = el('li'); li.append(mark(el('b', null, r.title), 're_rules', 'title', r.id), mark(el('span', null, r.text), 're_rules', 'text', r.id), srcLine(r)); return li; }));
});
dash.draw('re-experts', (box) => {
  if (emptyBox(box, 're_experts')) return;
  box.replaceChildren(...rows('re_experts').map((r) => {
    const card = el('article', 'mt-card mt-tech-card');
    card.id = `re-expert-${r.id}`;
    card.append(mark(el('span', 'mt-tech-en', r.author), 're_experts', 'author', r.id), mark(el('h3', 'mt-h3', r.title), 're_experts', 'title', r.id), mark(el('p', 'mt-lede', r.text), 're_experts', 'text', r.id), srcLine(r));
    return card;
  }));
});
dash.draw('re-news', (box) => {
  if (emptyBox(box, 're_news')) return;
  box.replaceChildren(...box.dataset.topics.split(',').map((topic) => {
    const items = rows('re_news').filter((r) => r.topic === topic);
    if (!items.length) return null;
    const card = el('article', 'mt-card mt-tech-card'), list = el('ol', 'mt-tech-list');
    card.id = `re-news-${topic}`;
    for (const n of items) {
      const li = el('li'), safe = /^https?:\/\//.test(n.link || '');
      const title = mark(el(safe ? 'a' : 'span', 'mt-tech-title', n.title), 're_news', 'title', n.id);
      if (safe) Object.assign(title, {href: n.link, target: '_blank', rel: 'noopener noreferrer'});
      li.append(title, el('span', 'mt-news-meta', [n.source, n.published.slice(5).replace('-', '/')].join(' · ')));
      list.append(li);
    }
    card.append(el('h3', 'mt-h3', items[0].topic_label), list);
    return card;
  }).filter(Boolean));
});
let pickedTile = 'geumcheon';
dash.draw('re-tiles', (box) => {
  if (emptyBox(box, 're_regions')) return;
  const data = rows('re_regions'), grid = el('div', 'mt-re-grid');
  for (const r of [...data].sort((a, b) => a.row - b.row || a.col - b.col)) {
    const b = el('button', 'mt-re-tile');
    b.type = 'button';
    b.style.gridArea = `${r.row + 1} / ${r.col + 1}`;
    b.dataset.free = String(!r.regulated);
    b.setAttribute('aria-pressed', String(r.id === pickedTile));
    if (r.chg) b.style.background = `color-mix(in srgb, ${dash.colors[r.chg > 0 ? 1 : 0]} ${Math.round(15 + Math.min(Math.abs(r.chg) / 0.5, 1) * 50)}%, transparent)`;
    b.append(el('span', null, r.name), el('span', null, r.chg == null ? '—' : `${r.chg > 0 ? '+' : ''}${fmt(r.chg)}`));
    b.onclick = () => { pickedTile = r.id; dash.draw('re-tiles'); };
    grid.append(b);
  }
  const p = data.find((r) => r.id === pickedTile) || data[0], info = el('div');
  info.setAttribute('role', 'status');
  info.append(el('p', 'mt-re-fit', `${p.name}: ${p.chg == null ? '확인된 주간 수치 없음' : `${p.chg > 0 ? '+' : ''}${fmt(p.chg)}%`} · ${p.regulated ? '규제지역' : '비규제지역'}`));
  if (p.source) info.append(srcLine(p));
  box.replaceChildren(grid, info);
});
dash.draw('re-vol', (box) => {
  const data = rows('re_series');
  if (!data) { box.replaceChildren(); box.textContent = stateWord('re_series'); return; }
  const pts = data.filter((r) => r.key === 'vol');
  chart(box, {domain: pts.map((r) => r.period), digits: 0, unit: '건', label: '서울 아파트 월별 매매 거래량', xFormat: (d) => `${+d.slice(5, 7)}월`,
    series: [{name: '거래량', color: dash.colors[0], dots: true, pts: pts.map((r) => ({x: r.period, y: r.value}))}]});
});
dash.draw('re-bis', (box) => {
  const data = rows('re_series');
  if (!data) { box.replaceChildren(); box.textContent = stateWord('re_series'); return; }
  const pts = (key) => data.filter((r) => r.key === key).map((r) => ({x: r.period, y: r.value}));
  chart(box, {domain: pts('bis_nominal').map((p) => p.x), digits: 0, label: '전국 주택가격지수, 명목과 실질', xFormat: (d) => `${d.slice(2, 4)}.${+d.slice(5, 7)}`,
    series: [{name: '명목', color: dash.colors[0], pts: pts('bis_nominal')}, {name: '실질(물가 반영)', color: dash.colors[1], dash: 1, pts: pts('bis_real')}]});
});
// Couple view: the same arithmetic with two incomes and pooled cash.
const coupleCash = () => (me.cash || 0) + (me.spouse_cash || 0);
const spouseIncome = () => me.spouse_income ?? me.income;  // blank: assume the same income
const jointIncome = (dual) => me.income + (dual ? spouseIncome() : 0);
const coupleFit = (l, dual) => {  // joint cap, or one partner under the individual cap (rule since Oct 2026)
  const joint = jointIncome(dual), cap = (dual && l.dual_cap) || l.income_cap;
  if (!cap && !l.solo_cap) return true;
  return (cap && joint <= cap) || (l.solo_cap && Math.min(me.income, dual ? spouseIncome() : me.income) <= l.solo_cap);
};
const coupleBuy = (dual) => (rows('re_couple_loans') || []).filter((l) => l.kind === '구입' && coupleFit(l, dual))
  .map((l) => (l.solo_add && jointIncome(dual) > l.income_cap ? {...l, calc_rate: l.calc_rate + l.solo_add} : l));  // surcharge on the individual route
const JOINT_STEPS = [8500, 10000, 11000, 13000];  // just around the income caps of the products
const loanAt = (l, joint) => {
  const cap = l.dual_cap || l.income_cap;
  if ((!cap && !l.solo_cap) || (cap && joint <= cap)) return '가능';
  const low = Math.min(me.income, joint - me.income);
  if (!l.solo_cap || low > l.solo_cap) return '초과';
  return low >= l.solo_cap * 0.95 ? '한 명 기준, 경계' : '한 명 기준 가능';
};
const fitWords = (one, two) => (one && two ? '외벌이·맞벌이 모두 소득 기준 충족' : one ? '외벌이만 소득 기준 충족' : two ? '맞벌이만 소득 기준 충족' : '소득 기준 초과');
const topApt = (loans, cash, income) => Math.max(0, ...loans.filter((l) => types(l).includes('apt')).map((l) => maxPrice(l, cash, 'apt', income)));
const topDeposit = (l, cash) => Math.min(cash / (1 - l.ltv), cash + l.cap, l.price_cap);
const coupleSteps = () => [...new Set([coupleCash(), ...[5000, 10000, 20000].filter((c) => c > coupleCash())])];
const coupleReady = () => ready() && rows('re_couple_loans') && rows('re_loans');
dash.draw('re-couple-verdict', (p) => {
  if (!rows('re_couple_loans') || !rows('re_loans') || !rows('re_prices')) { p.textContent = '—'; return; }
  if (!ready()) { p.textContent = `'내 집 찾기'에서 ${ask}`; return; }
  const c = coupleCash(), home = rows('re_prices').map((r) => ({r, b: bestLoan(r, coupleBuy(false), me.income)})).filter((x) => x.b).sort((a, b) => a.b.cash - b.b.cash);
  const rent = rows('re_couple_loans').find((l) => l.id === 'beotim');
  const next = home.find((x) => x.b.cash > c), open = home.filter((x) => x.b.cash <= c).length;
  const first = open ? `합친 현금 ${won(c)}으로 후보 ${home.length}곳 중 ${open}곳을 살 수 있습니다.` : `합친 현금 ${won(c)}으로는 결혼해도 바로 살 수 있는 후보가 없습니다.`;
  p.textContent = `${first}${next ? ` 다음 목표는 ${next.r.label}이고 현금 ${won(next.b.cash)}이 필요합니다.` : ''}${rent ? ` 전세는 보증금 ${won(topDeposit(rent, c))}까지 가능합니다.` : ''}`;
});
dash.draw('re-couple-scen-head', (thead) => {
  const row = el('tr');
  row.append(el('th', null, '기준'), ...(ready() ? coupleSteps() : []).map((c, i) => el('th', null, i ? `현금 ${won(c)}` : `지금 ${won(c)}`)));
  thead.replaceChildren(row);
});
dash.draw('re-couple-scen', (tbody) => {
  if (!rows('re_couple_loans')) return message(tbody, stateWord('re_couple_loans'));
  if (!ready()) return message(tbody, ask);
  if (!coupleReady()) return message(tbody, stateWord('re_loans'));
  const line = (key, label, fn) => tr(key, [label, ...coupleSteps().map((c) => won(fn(c)))]);
  const [beotim, seoul] = ['beotim', 'seoul'].map((id) => rows('re_couple_loans').find((l) => l.id === id));
  tbody.replaceChildren(
    line('single', '결혼 전', (c) => topApt(buyLoans().filter((l) => eligible(l).ok), c, me.income)),
    line('one', '신혼 외벌이', (c) => topApt(coupleBuy(false), c, jointIncome(false))),
    line('two', `신혼 맞벌이(배우자 ${won(spouseIncome())}${me.spouse_income == null ? ' 가정' : ''})`, (c) => topApt(coupleBuy(true), c, jointIncome(true))),
    ...[beotim, seoul].filter(Boolean).map((l) => line(l.id, `전세 보증금: ${l.name}`, (c) => topDeposit(l, c))),
  );
});
dash.draw('re-couple-caps-head', (thead) => {
  const row = el('tr');
  row.append(el('th', null, '부부 합산 연소득'), ...JOINT_STEPS.map((j) => el('th', null, won(j))));
  thead.replaceChildren(row);
});
dash.draw('re-couple-caps', (tbody) => {
  const loans = rows('re_couple_loans'), homes = rows('re_couple_homes');
  if (!loans || !homes) return message(tbody, stateWord(loans ? 're_couple_homes' : 're_couple_loans'));
  if (!ready()) return message(tbody, ask);
  tbody.replaceChildren(
    ...loans.filter((l) => l.income_cap || l.solo_cap).map((l) => tr(l.id, [l.name, ...JOINT_STEPS.map((j) => loanAt(l, j))])),
    ...homes.filter((h) => h.dual_cap).map((h) => tr(h.id, [h.name, ...JOINT_STEPS.map((j) => (j / 12 <= h.dual_cap ? '가능' : '초과'))])),
  );
});
dash.draw('re-couple-diff', (tbody) => {
  if (!rows('re_prices')) return message(tbody, stateWord('re_prices'));
  if (!ready()) return message(tbody, ask);
  if (!coupleReady()) return message(tbody, stateWord('re_couple_loans'));
  const pay = (b) => (b ? `${fmt(b.monthly, 0)}만원 (${b.l.name.replace(/^신혼부부 /, '').replace(/\(.*\)/, '')})` : '—');
  tbody.replaceChildren(...rows('re_prices').filter((r) => r.type === 'apt').map((r) => ({r, one: bestLoan(r), two: bestLoan(r, coupleBuy(false), jointIncome(false)), dual: bestLoan(r, coupleBuy(true), jointIncome(true))}))
    .filter((x) => x.two).sort((a, b) => a.two.cash - b.two.cash)
    .map(({r, one, two, dual}) => tr(r.id, [`${r.label} ${won(r.price)}`, dual && dual.cash < two.cash ? `${won(two.cash)} (맞벌이 ${won(dual.cash)})` : won(two.cash), pay(one), pay(two), pay(dual)])));
});
dash.draw('re-couple-homes', (box) => {
  if (emptyBox(box, 're_couple_homes')) return;
  box.replaceChildren(...rows('re_couple_homes').filter((r) => r.group === box.dataset.group).map((r) => {
    const card = el('article', 'mt-card mt-tech-card'), dl = el('dl', 'mt-re-dl');
    card.id = `re-couple-home-${r.id}`;
    for (const [k, f] of [['비용', 'cost'], ['거주', 'stay'], ['소득', 'income']]) dl.append(el('dt', null, k), mark(el('dd', null, r[f]), 're_couple_homes', f, r.id));
    if (r.one_cap) dl.append(el('dt', null, '월 상한'), el('dd', null, r.one_cap === r.dual_cap ? `${fmt(r.one_cap, 0)}만원` : `외벌이 ${fmt(r.one_cap, 0)}만원, 맞벌이 ${fmt(r.dual_cap, 0)}만원`));
    card.append(mark(el('h3', 'mt-h3', r.name), 're_couple_homes', 'name', r.id), mark(el('p', 'mt-note', r.what), 're_couple_homes', 'what', r.id));
    if (r.one_cap && me.income) card.append(el('p', 'mt-re-fit', fitWords(jointIncome(false) / 12 <= r.one_cap, jointIncome(true) / 12 <= r.dual_cap)));
    card.append(dl, mark(el('p', 'mt-lede', r.tip), 're_couple_homes', 'tip', r.id), srcLine(r));
    return card;
  }));
});
dash.draw('re-couple-loans', (box) => {
  if (emptyBox(box, 're_couple_loans')) return;
  box.replaceChildren(...rows('re_couple_loans').map((r) => {
    const card = el('article', 'mt-card mt-tech-card'), head = el('div', 'mt-tech-head'), dl = el('dl', 'mt-re-dl');
    card.id = `re-couple-loan-${r.id}`;
    head.append(mark(el('h3', 'mt-h3', r.name), 're_couple_loans', 'name', r.id), mark(el('span', 'mt-tag', r.status), 're_couple_loans', 'status', r.id));
    for (const [k, f] of [['대상', 'target'], ['금리', 'rate']]) dl.append(el('dt', null, k), mark(el('dd', null, r[f]), 're_couple_loans', f, r.id));
    dl.append(el('dt', null, '한도'), el('dd', null, `${r.kind === '전세' ? '보증금' : '집값'}의 ${fmt(r.ltv * 100, 0)}%, 최대 ${won(r.cap)}`));
    const caps = [r.income_cap && `합산 ${won(r.income_cap)}`, r.dual_cap && `맞벌이 ${won(r.dual_cap)}`, r.solo_cap && `한 명 ${won(r.solo_cap)}`].filter(Boolean);
    if (caps.length) dl.append(el('dt', null, '소득'), el('dd', null, `${caps.join(' 또는 ')} 이하`));
    if (r.kind === '구입' && r.limit_basis !== 'none' && me.income) dl.append(el('dt', null, '소득별 한도'), el('dd', null, `외벌이 ${won(Math.min(r.cap, incomeLimit(r, jointIncome(false))))}, 맞벌이 ${won(Math.min(r.cap, incomeLimit(r, jointIncome(true))))}`));
    card.append(head);
    if (me.income && caps.length) card.append(el('p', 'mt-re-fit', fitWords(coupleFit(r, false), coupleFit(r, true))));
    card.append(dl, mark(el('p', 'mt-note', r.note), 're_couple_loans', 'note', r.id), srcLine(r));
    return card;
  }));
});
const RE_PERSONAL = ['re-verdict', 're-scen-head', 're-scen', 're-ladder', 're-loans', 're-couple-verdict', 're-couple-scen-head', 're-couple-scen', 're-couple-caps', 're-couple-diff', 're-couple-homes', 're-couple-loans'];
const reForms = () => [...document.querySelectorAll('.mt-re-form')];
const readForm = (form) => { for (const k of ME_KEYS) { const v = form.elements[k]?.value; if (v != null) me[k] = v === '' ? null : Number(v); } };
reForms().forEach((form) => {
  form.addEventListener('input', () => {
    me.edited = true;
    readForm(form);
    document.querySelectorAll('.re-saved, .re-unsaved').forEach((p) => { p.hidden = true; });
    RE_PERSONAL.forEach((name) => dash.draw(name));
  });
  form.addEventListener('submit', async (event) => {
    event.preventDefault();
    readForm(form);
    const row = Object.fromEntries(ME_KEYS.map((k) => [k, me[k]]));
    let ok = true;
    try {
      const [db, user] = await Promise.all([claude.use('db'), claude.use('user')]);
      await db.doc(`data/users/${await user.id()}/realestate/profile/main`).set(row);
    } catch { ok = false; }
    form.parentElement.querySelectorAll('.re-saved').forEach((p) => { p.hidden = !ok; });
    form.parentElement.querySelectorAll('.re-unsaved').forEach((p) => { p.hidden = ok; });
  });
});
dash.onData(() => {  // runs before the drawings: take the saved row unless the reader is typing
  if (me.edited) return;
  const saved = (rows('re_profile') || []).find((r) => r.id === 'main');
  if (!saved) return;
  const before = JSON.stringify(me);
  for (const k of ME_KEYS) {
    me[k] = saved[k] == null ? null : Number(saved[k]);
    reForms().forEach((form) => { if (form.elements[k]) form.elements[k].value = me[k] ?? ''; });
  }
  if (JSON.stringify(me) !== before) RE_PERSONAL.forEach((name) => dash.draw(name));
});
const showPane = (id) => {
  document.querySelectorAll('[data-re-tab]').forEach((b) => b.setAttribute('aria-pressed', String(b.dataset.reTab === id)));
  document.querySelectorAll('.mt-re-pane').forEach((sec) => { sec.hidden = sec.id !== id; });
};
document.querySelectorAll('[data-re-tab]').forEach((b) => b.addEventListener('click', () => { showPane(b.dataset.reTab); dash.setLink(b.dataset.reTab); }));

// ---- digital assets: two sectors (증권업, 지급결제), each one row per country and one column per theme (all from da_schema) ------
const STAGE_NAME = {live: '시행', pilot: '시험', draft: '논의', blocked: '제한', unknown: '미확인'};
const daSchema = (type) => (rows('da_schema') || []).filter((r) => r.type === type).sort((a, b) => a.order - b.order);
let daSector = 'sec';
const daThemes = () => daSchema('theme').filter((t) => t.sector === daSector);
const daRows = (id) => (rows(id) || []).filter((r) => r.sector === daSector);
const daCell = (country, theme) => (rows('da_cells') || []).find((r) => r.country === country && r.theme === theme);
const stagePill = (c) => { const p = el('span', 'mt-stage', STAGE_NAME[c?.stage] || STAGE_NAME.unknown); p.dataset.stage = c?.stage || 'unknown'; return p; };
let daGroup = 'all';
dash.draw('da-leads', (box) => {
  const leads = (rows('da_brief') || []).filter((r) => r.kind === 'lead');
  if (!leads.length) return box.replaceChildren(el('p', 'mt-note', stateWord('da_brief')));
  box.replaceChildren(...daSchema('sector').map((s) => [s, leads.find((r) => r.sector === s.id)]).filter(([, r]) => r).map(([s, r]) => {
    const line = el('p');
    line.append(el('strong', null, s.name_ko), mark(el('span', null, r.text), 'da_brief', 'text', r.id));
    return line;
  }));
});
dash.draw('da-sector-name', (h) => {
  const s = daSchema('sector').find((r) => r.id === daSector);
  h.textContent = s ? `${s.name_ko}: ${s.scope}` : stateWord('da_schema');
});
const daStory = (n, tags) => {
  const li = el('li'), safe = /^https?:\/\//.test(n.link || ''), title = mark(el(safe ? 'a' : 'span', 'mt-tech-title', n.title_ko || n.title), 'da_news', n.title_ko ? 'title_ko' : 'title', n.id);
  if (safe) Object.assign(title, {href: n.link, target: '_blank', rel: 'noopener noreferrer'});
  li.append(title, el('span', 'mt-news-meta', [n.source, n.published ? n.published.slice(5).replace('-', '/') : '', ...tags].filter(Boolean).join(' · ')));
  return li;
};
dash.draw('da-lenses', (grid) => {
  if (emptyBox(grid, 'da_schema')) return;
  const countryName = Object.fromEntries(daSchema('country').map((c) => [c.id, c.name_ko]));
  grid.replaceChildren(...daSchema('lens').map((x) => {
    const card = el('article', 'mt-card mt-tech-card mt-da-card'), notes = el('ul', 'mt-da-notes'), list = el('ol', 'mt-tech-list');
    card.id = `da-lens-${x.id}`;
    notes.append(...daRows('da_brief').filter((r) => r.kind === 'lens' && r.lens === x.id).map((r) => {
      const li = el('li');
      li.append(mark(el('span', null, r.text), 'da_brief', 'text', r.id), srcLine(r));
      return li;
    }));
    const items = daRows('da_news').filter((n) => n.lens === x.id).sort((a, b) => a.rank - b.rank);
    if (!items.length) list.append(el('li', 'mt-note', rows('da_news') ? '최근 기사가 없습니다.' : stateWord('da_news')));
    list.append(...items.map((n) => daStory(n, [countryName[n.country]])));
    card.append(el('h3', 'mt-h3', x.name_ko), notes, el('p', 'mt-da-sub', '최근 뉴스'), list);
    return card;
  }));
});
const BASIS_NAME = {full: '원문 읽고 요약', excerpt: '원문 발췌로 요약', press: '보도로 요약'};
dash.draw('da-library', (grid) => {
  if (emptyBox(grid, 'da_library')) return;
  grid.replaceChildren(...daRows('da_library').filter((r) => r.kind === 'report').map((r) => {
    const card = el('article', 'mt-card mt-tech-card mt-da-card'), safe = /^https?:\/\//.test(r.link || ''), title = mark(el(safe ? 'a' : 'span', null, r.title), 'da_library', 'title', r.id);
    if (safe) Object.assign(title, {href: r.link, target: '_blank', rel: 'noopener noreferrer'});
    const head = el('h3', 'mt-h3'), more = el('details');
    head.append(title);
    more.append(el('summary', null, '요약 더 보기'), mark(el('p', 'mt-da-detail', r.detail), 'da_library', 'detail', r.id));
    card.id = `da-lib-${r.id}`;
    card.append(el('p', 'mt-da-sub', [r.org, r.as_of, r.format, BASIS_NAME[r.basis] + (r.basis === 'press' ? ` (${r.source})` : '')].join(' · ')), head, mark(el('p', 'mt-da-detail', r.text), 'da_library', 'text', r.id), more);
    return card;
  }));
});
dash.draw('da-biz', (list) => {
  const items = daRows('da_library').filter((r) => r.kind === 'biz');
  document.getElementById('da-biz').hidden = !items.length;
  list.replaceChildren(...items.map((r) => {
    const li = el('li');
    li.append(el('b', null, `${r.org}: `), mark(el('span', null, r.text), 'da_library', 'text', r.id), srcLine(r));
    return li;
  }));
});
dash.draw('da-prices', (box) => {
  if (emptyBox(box, 'da_prices')) return;
  const cards = daRows('da_prices').map((r) => {
    const card = el('article', 'mt-kpi'), value = el('div', 'mt-kpi-value', fmt(r.value, r.digits)), chg = el('div', 'mt-delta', delta(r.chg_1d, r.chg_unit)), line = el('div', 'mt-spark');
    card.id = `da-price-${r.key}`;
    Object.assign(value.dataset, {source: 'da_prices', field: 'value', where: `key=${r.key}`});
    Object.assign(chg.dataset, {source: 'da_prices', field: 'chg_1d', where: `key=${r.key}`, dir: dir(r.chg_1d)});
    line.dataset.key = r.key;
    card.append(el('h3', 'mt-kpi-label', r.label), value, chg, el('div', 'mt-kpi-foot', `1개월 ${delta(r.chg_1m, '%')} · 1년 ${delta(r.chg_1y, '%')}`), line);
    return card;
  });
  box.replaceChildren(...cards);
  box.querySelectorAll('.mt-spark').forEach(spark);  // after the cards have a width
});
dash.draw('da-kpis', (box) => {
  if (emptyBox(box, 'da_kpis')) return;
  box.replaceChildren(...daRows('da_kpis').map((r) => {
    const card = el('article', 'mt-kpi');
    card.id = `da-kpi-${r.id}`;
    card.append(el('h3', 'mt-kpi-label', `${r.label} (${r.unit})`), mark(el('div', 'mt-kpi-value', fmt(r.value, r.digits)), 'da_kpis', 'value', r.id), el('div', 'mt-kpi-foot', r.note), srcLine(r));
    return card;
  }));
});
dash.draw('da-grid-head', (thead) => {
  const row = el('tr');
  row.append(el('th', null, '나라'), ...daThemes().map((t) => { const th = el('th', null, t.name_ko); th.title = t.scope; return th; }));
  thead.replaceChildren(row);
});
dash.draw('da-grid', (tbody) => {
  const countries = daSchema('country'), themes = daThemes();
  if (!countries.length || !rows('da_cells')) return message(tbody, rows('da_schema') ? '아직 데이터가 없습니다.' : stateWord('da_schema'));
  tbody.replaceChildren(...countries.map((c, i) => {
    const row = el('tr'), name = el('td');
    row.dataset.key = c.id;
    row.dataset.first = String(i > 0 && countries[i - 1].group !== c.group);
    name.append(el('span', null, c.name_ko), el('span', 'mt-news-meta', c.group_label));
    row.append(name, ...themes.map((t) => {
      const cell = daCell(c.id, t.id), td = el('td');
      td.append(stagePill(cell));
      if (cell && cell.stage !== 'unknown') td.append(mark(el('span', null, cell.short), 'da_cells', 'short', cell.id));
      return td;
    }));
    return row;
  }));
});
dash.draw('da-cards', (grid) => {
  if (emptyBox(grid, 'da_schema')) return;
  const themes = daThemes(), themeName = Object.fromEntries(themes.map((t) => [t.id, t.name_ko]));
  const opened = new Set([...grid.querySelectorAll('details[open]')].map((d) => d.closest('article').id));
  const shown = daSchema('country').filter((c) => daGroup === 'all' || c.id === daGroup || (daGroup === 'sea' && ['sea', 'watch'].includes(c.group)));
  grid.replaceChildren(...shown.map((c) => {
    const card = el('article', 'mt-card mt-tech-card mt-da-card'), head = el('div', 'mt-tech-head');
    card.id = `da-${c.id}`;
    head.append(el('h3', 'mt-h3', c.name_ko), el('span', 'mt-tech-en', c.scope));
    card.append(head);
    const view = (rows('da_outlook') || []).find((r) => r.id === `${c.id}/${daSector}`);
    if (view) {
      const next = el('p', 'mt-note', '다음 볼 것: ');
      next.append(mark(el('span', null, view.watch), 'da_outlook', 'watch', view.id));
      card.append(mark(el('p', 'mt-lede', view.stance), 'da_outlook', 'stance', view.id), next);
    }
    const more = el('details');
    more.open = opened.has(card.id);
    more.append(el('summary', null, '주제별 내용과 출처'));
    for (const t of themes) {
      const cell = daCell(c.id, t.id);
      if (!cell) continue;
      const box = el('div', 'mt-da-cell'), line = el('p');
      line.append(stagePill(cell), ` ${t.name_ko}`);
      box.append(line, mark(el('p', null, cell.text), 'da_cells', 'text', cell.id));
      if (cell.source) box.append(srcLine(cell));
      more.append(box);
    }
    const list = el('ol', 'mt-tech-list'), items = daRows('da_news').filter((n) => !n.lens && n.country === c.id).sort((a, b) => a.rank - b.rank);
    if (!items.length) list.append(el('li', 'mt-note', rows('da_news') ? '위 네 갈래에 실린 것 외에 최근 기사가 없습니다.' : stateWord('da_news')));
    list.append(...items.map((n) => daStory(n, (n.themes || '').split(',').map((t) => themeName[t.trim()]))));
    card.append(more, list);
    return card;
  }));
});
document.querySelectorAll('[data-da-group]').forEach((btn) => btn.addEventListener('click', () => {
  daGroup = btn.dataset.daGroup;
  document.querySelectorAll('[data-da-group]').forEach((b) => b.setAttribute('aria-pressed', String(b === btn)));
  dash.draw('da-cards');
}));
const showSector = (id) => {
  daSector = id;
  document.querySelectorAll('[data-da-sector]').forEach((b) => b.setAttribute('aria-pressed', String(b.dataset.daSector === id)));
  for (const only of ['da-rebase', 'da-price-note']) document.getElementById(only).hidden = id !== 'sec';
  ['da-sector-name', 'da-lenses', 'da-library', 'da-biz', 'da-prices', 'da-kpis', 'da-rebase', 'da-grid-head', 'da-grid', 'da-cards'].forEach((name) => dash.draw(name));
};
document.querySelectorAll('[data-da-sector]').forEach((b) => b.addEventListener('click', () => { showSector(b.dataset.daSector); dash.setLink(b.id); }));

// ---- pages: 요약 리포트 / 대시보드 / 테크 트렌드 / 지정학 / 디지털 자산 / 수도권 부동산 ------------------------------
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
  const pane = target && target.closest('.mt-re-pane');
  if (pane) showPane(pane.id);
  if (target && target.dataset.daSector) showSector(target.dataset.daSector);
}
let printOpen = null, panesOpen = [];
window.addEventListener('beforeprint', () => {
  if (printOpen) return;
  printOpen = [...document.querySelectorAll('.mt-page')].filter((sec) => !sec.hidden).map((sec) => sec.id);
  panesOpen = [...document.querySelectorAll('.mt-re-pane')].filter((sec) => !sec.hidden).map((sec) => sec.id);
  document.querySelectorAll('.mt-page, .mt-re-pane').forEach((sec) => { sec.hidden = false; });
});
window.addEventListener('afterprint', () => {
  if (!printOpen) return;
  document.querySelectorAll('.mt-page').forEach((sec) => { sec.hidden = !printOpen.includes(sec.id); });
  document.querySelectorAll('.mt-re-pane').forEach((sec) => { sec.hidden = !panesOpen.includes(sec.id); });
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
const spark = (el) => {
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
};
dash.draw('spark', spark);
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
dash.draw('da-rebase', (el) => {
  const data = rows('da_rebased');
  if (!data) { el.replaceChildren(); el.textContent = stateWord('da_rebased'); return; }
  const names = {btc: '비트코인', eth: '이더리움', gold: '금'};
  chart(el, {
    time: true, digits: 1, label: '비트코인, 이더리움, 금을 1년 전 100으로 환산한 추이', ref: {y: 100, label: '100'},
    series: Object.keys(names).map((key, i) => ({name: names[key], color: dash.colors[i], pts: data.map((r) => ({x: parseDay(r.date), y: r[key]}))})),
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
