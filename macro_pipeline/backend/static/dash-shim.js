// Minimal stand-in for the Claude artifact `dash` runtime, so dashboard/app.js runs unchanged
// on the local FastAPI backend. Implements only what app.js uses:
// loader, calc, data, draw, onData, colors, setLink.
(() => {
  const loaders = new Map();   // id -> fn({answer})
  const calcs = new Map();     // id -> {inputs, fn}
  const draws = new Map();     // name -> fn(el)
  const listeners = [];
  const store = new Map();     // id -> {status, data, error}
  const status = (id) => store.get(id) || {status: 'loading', data: null};

  const dash = {
    colors: ['var(--series-1)', 'var(--series-2)', 'var(--series-3)', 'var(--series-4)'],
    loader(id, {fn}) { loaders.set(id, fn); },
    calc(id, spec) { calcs.set(id, spec); },
    data(id) { return status(id); },
    onData(fn) { listeners.push(fn); },
    setLink(name) { history.replaceState(null, '', `#${encodeURIComponent(name)}`); },
    draw(name, fn) {
      if (fn) { draws.set(name, fn); return; }
      const f = draws.get(name);
      if (!f) return;
      document.querySelectorAll(`[data-draw="${name}"]`).forEach((el) => {
        try { f(el); } catch (e) { console.error(`draw ${name}`, e); }
      });
    },
  };
  const redrawAll = () => { for (const name of draws.keys()) dash.draw(name); listeners.forEach((fn) => fn()); };

  const bar = () => document.getElementById('dash-local-bar');
  const setBar = (text, state = 'ok') => { const b = bar(); if (b) { b.textContent = text; b.dataset.state = state; } };

  async function load() {
    try {
      const resp = await fetch('/api/dashboard', {cache: 'no-store'});
      if (!resp.ok) throw new Error(`${resp.status} ${resp.statusText}`);
      const answer = await resp.json();
      for (const [id, fn] of loaders) {
        try { store.set(id, {status: 'ok', data: fn({answer}) ?? []}); } catch (e) { store.set(id, {status: 'error', data: null, error: e}); }
      }
      for (const [id, {inputs, fn}] of calcs) {
        const ins = inputs.map((i) => status(i));
        store.set(id, ins.every((s) => s.status === 'ok') ? {status: 'ok', data: fn(...ins.map((s) => s.data))} : {status: 'error', data: null});
      }
      store.set('re_profile', {status: 'ok', data: []});  // saved per reader in the artifact only; type it in locally
      const meta = (answer.meta || [])[0] || {};
      const tech = (answer.tech_news || [])[0] || {};
      const t = (v) => (v ? v.replace('T', ' ').slice(5, 16) : '—');
      setBar(`실시간 · 시장 ${t(meta.markets_at)} · 뉴스 ${t(meta.news_at)} · 테크 ${t(tech.fetched_at || tech.as_of)} · 월간지표 ${t(meta.macro_at)} 갱신 (KST) · 실시간 연결`);
    } catch (e) {
      for (const id of [...loaders.keys(), ...calcs.keys()]) store.set(id, {status: 'error', data: null, error: e});
      setBar(`데이터를 불러오지 못했습니다 (${e.message}). /api/health 를 확인하세요.`, 'error');
    }
    redrawAll();
  }

  // Live updates: the server sends an 'update' event whenever dashboard.json changes
  // (scheduled news refresh, a job, or a manual export). EventSource reconnects by itself.
  function live() {
    if (!window.EventSource) return;
    const es = new EventSource('/api/stream');
    let first = true;
    es.addEventListener('update', () => { if (first) { first = false; return; } load(); });
    es.onerror = () => setBar(`${bar() ? bar().textContent.replace(/ · 실시간 연결.*$/, '') : ''} · 실시간 연결 끊김, 재시도 중`, 'error');
    es.onopen = () => { const b = bar(); if (b && b.dataset.state === 'error') load(); };
  }

  window.dash = dash;
  document.addEventListener('DOMContentLoaded', () => {
    redrawAll();  // skeletons while loading
    load();
    live();
    let t = null;
    window.addEventListener('resize', () => { clearTimeout(t); t = setTimeout(redrawAll, 150); });
  });
})();
