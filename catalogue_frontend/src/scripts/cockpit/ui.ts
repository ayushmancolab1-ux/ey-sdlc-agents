// Small DOM and SVG helpers for the persona dashboards. Text is always set with textContent.
const SVG = 'http://www.w3.org/2000/svg';

export function h(tag: string, cls?: string, text?: string | number): HTMLElement {
  const el = document.createElement(tag);
  if (cls) el.className = cls;
  if (text !== undefined) el.textContent = String(text);
  return el;
}
export function s(tag: string, attrs: Record<string, string | number> = {}): SVGElement {
  const el = document.createElementNS(SVG, tag);
  for (const [k, v] of Object.entries(attrs)) el.setAttribute(k, String(v));
  return el;
}
export const $ = (id: string) => document.getElementById(id)!;
export const n = (v: number) => (v ?? 0).toLocaleString('en-US');
export const pct = (v: number) => `${Math.round((v ?? 0) * 100)}%`;
export const base = () => (document.documentElement.dataset.base ?? '/');

export function ago(iso?: string | null): string {
  if (!iso) return 'never';
  const m = Math.max(0, Math.round((Date.now() - Date.parse(iso)) / 60e3));
  if (m < 60) return `${Math.max(m, 1)} min ago`;
  if (m < 1440) return `${Math.round(m / 60)} h ago`;
  return `${Math.round(m / 1440)} d ago`;
}

export async function getJson(path: string) {
  const r = await fetch(`${base()}${path}`, { headers: { accept: 'application/json' }, credentials: 'same-origin' });
  const data = await r.json().catch(() => ({}));
  return { status: r.status, data };
}

// Signed-in user or a redirect to sign-in.
export async function me(): Promise<any | null> {
  try {
    const { data } = await getJson('api/auth?action=me');
    if (data.user) return data;
  } catch { /* no API on this host */ }
  location.href = `${base()}signin/?next=${encodeURIComponent(location.pathname + location.search)}`;
  return null;
}

export function kpi(label: string, value: string, sub = '', delta?: number) {
  const t = h('div', 'kpi');
  const v = h('p', 'kpi-value', value);
  t.append(h('p', 'kpi-label', label), v);
  const subEl = h('p', 'kpi-sub', sub);
  if (delta !== undefined && Number.isFinite(delta)) {
    const d = h('span', `delta ${delta >= 0 ? 'up' : 'down'}`, `${delta >= 0 ? '+' : ''}${Math.round(delta * 100)}%`);
    subEl.prepend(d, document.createTextNode(' '));
  }
  t.append(subEl);
  return t;
}
export const change = (now: number, prev: number) => (prev ? (now - prev) / prev : now ? 1 : 0);

// Area chart of one or two daily series.
export function trendChart(rows: { d: string; [k: string]: any }[], series: { key: string; label: string; cls: string }[], height = 260, width = 1200) {
  const W = width, H = height, L = 36, B = H - 26, T = 10;
  const max = Math.max(1, ...rows.flatMap((r) => series.map((x) => r[x.key] ?? 0)));
  const step = Math.pow(10, Math.floor(Math.log10(max)));
  const top = Math.ceil(max / step) * step;
  const x = (i: number) => L + (i / Math.max(1, rows.length - 1)) * (W - L - 6);
  const y = (v: number) => B - (v / top) * (B - T);
  const svg = s('svg', { viewBox: `0 0 ${W} ${H}`, role: 'img', class: 'chart' });
  svg.setAttribute('aria-label', series.map((x) => `${x.label}: ${n(rows.reduce((a, r) => a + (r[x.key] ?? 0), 0))} in ${rows.length} days`).join('. '));
  for (const f of [0, 0.5, 1]) {
    svg.append(s('line', { x1: L, x2: W - 6, y1: y(top * f), y2: y(top * f), class: 'grid' }));
    const t = s('text', { x: L - 6, y: y(top * f) + 4, 'text-anchor': 'end', class: 'axis-text' }); t.textContent = n(Math.round(top * f)); svg.append(t);
  }
  for (const se of series) {
    const pts = rows.map((r, i) => `${x(i).toFixed(1)},${y(r[se.key] ?? 0).toFixed(1)}`);
    svg.append(s('path', { d: `M${x(0)},${B} L${pts.join(' L')} L${x(rows.length - 1)},${B} Z`, class: `area ${se.cls}` }));
    svg.append(s('path', { d: `M${pts.join(' L')}`, class: `line ${se.cls}` }));
  }
  [0, Math.floor(rows.length / 2), rows.length - 1].forEach((i, k) => {
    const t = s('text', { x: x(i), y: H - 6, 'text-anchor': ['start', 'middle', 'end'][k], class: 'axis-text' });
    t.textContent = new Date(`${rows[i].d}T00:00:00Z`).toLocaleDateString('en-GB', { day: 'numeric', month: 'short', timeZone: 'UTC' });
    svg.append(t);
  });
  const wrap = h('div', 'chart-wrap');
  const legend = h('p', 'legend');
  for (const se of series) { legend.append(h('span', `sw ${se.cls}`), document.createTextNode(` ${se.label} `)); }
  wrap.append(svg, legend);
  return wrap;
}

export function sparkline(values: number[]) {
  const W = 120, H = 32, max = Math.max(1, ...values);
  const pts = values.map((v, i) => `${((i / Math.max(1, values.length - 1)) * W).toFixed(1)},${(H - 2 - (v / max) * (H - 4)).toFixed(1)}`);
  const svg = s('svg', { viewBox: `0 0 ${W} ${H}`, class: 'spark', preserveAspectRatio: 'none', 'aria-hidden': 'true' });
  svg.append(s('path', { d: `M0,${H} L${pts.join(' L')} L${W},${H} Z`, class: 'area inv' }), s('path', { d: `M${pts.join(' L')}`, class: 'line inv' }));
  return svg;
}

// Horizontal bars: label, value, optional secondary text.
export function bars(rows: { label: string; value: number; note?: string }[]) {
  const max = Math.max(1, ...rows.map((r) => r.value));
  const box = h('div', 'bars');
  for (const r of rows) {
    const row = h('div', 'bar-row');
    const track = h('div', 'bar-track');
    const fill = h('span'); fill.style.width = `${(r.value / max) * 100}%`;
    track.append(fill);
    row.append(h('span', 'bar-label', r.label), track, h('span', 'bar-val', r.note ?? n(r.value)));
    box.append(row);
  }
  return box;
}

// Grid heatmap: rows x columns of counts, shaded on the EY yellow scale.
export function heatmap(cols: string[], rows: { label: string; values: number[] }[], colLabel = (c: string) => c, unit = 'uses') {
  const max = Math.max(1, ...rows.flatMap((r) => r.values));
  const table = h('table', 'heat');
  const head = h('tr');
  head.append(h('th'));
  cols.forEach((c) => { const th = h('th', undefined, colLabel(c)); th.setAttribute('scope', 'col'); head.append(th); });
  const thead = h('thead'); thead.append(head); table.append(thead);
  const tbody = h('tbody');
  for (const r of rows) {
    const tr = h('tr');
    const th = h('th', undefined, r.label); th.setAttribute('scope', 'row'); tr.append(th);
    r.values.forEach((v, i) => {
      const td = h('td', `lv${v ? Math.min(4, 1 + Math.floor((v / max) * 4)) : 0}`, v ? n(v) : '');
      td.title = `${r.label}, ${colLabel(cols[i])}: ${n(v)}`;
      tr.append(td);
    });
    tbody.append(tr);
  }
  table.append(tbody);
  const wrap = h('div', 'table-wrap'); wrap.append(table);
  // Key: the count range behind each shade (cells are bucketed by quarter of the busiest cell).
  const key = h('div', 'heat-key');
  key.append(h('span', 'heat-key-title', unit));
  const step = (k: number) => {
    const lo = k === 1 ? 1 : Math.ceil(((k - 1) * max) / 4);
    const hi = k === 4 ? max : Math.ceil((k * max) / 4) - 1;
    return lo > hi ? null : lo === hi ? n(lo) : `${n(lo)}–${n(hi)}`;
  };
  const swatch = (lv: number, text: string) => {
    const item = h('span', 'heat-key-item');
    item.append(h('span', `heat-sw lv${lv}`), document.createTextNode(text));
    key.append(item);
  };
  swatch(0, 'None');
  for (let k = 1; k <= 4; k++) { const t = step(k); if (t) swatch(k, t); }
  const box = h('div');
  box.append(wrap, key);
  return box;
}

export function table(headers: { label: string; num?: boolean }[], rows: (string | number | Node)[][]) {
  const t = h('table', 'simple data');
  const tr = h('tr');
  headers.forEach((c) => { const th = h('th', c.num ? 'ncol' : undefined, c.label); th.setAttribute('scope', 'col'); tr.append(th); });
  const thead = h('thead'); thead.append(tr); t.append(thead);
  const tb = h('tbody');
  for (const r of rows) {
    const row = h('tr');
    r.forEach((c, i) => {
      const td = h(i === 0 ? 'th' : 'td', headers[i].num ? 'ncol' : undefined);
      if (i === 0) td.setAttribute('scope', 'row');
      if (c instanceof Node) td.append(c); else td.textContent = typeof c === 'number' ? n(c) : String(c ?? '');
      row.append(td);
    });
    tb.append(row);
  }
  t.append(tb);
  const wrap = h('div', 'table-wrap'); wrap.append(t);
  return wrap;
}

// Shows the first `keep` rows of a table with a button for the rest.
export function collapse(wrap: HTMLElement, keep: number, noun: string) {
  const rows = [...wrap.querySelectorAll('tbody tr')] as HTMLElement[];
  if (rows.length <= keep) return wrap;
  rows.slice(keep).forEach((r) => { r.hidden = true; });
  const btn = h('button', 'btn btn-small more', `Show all ${rows.length} ${noun}`) as HTMLButtonElement;
  btn.type = 'button';
  btn.setAttribute('aria-expanded', 'false');
  btn.addEventListener('click', () => {
    const open = btn.getAttribute('aria-expanded') === 'true';
    rows.slice(keep).forEach((r) => { r.hidden = open; });
    btn.setAttribute('aria-expanded', String(!open));
    btn.textContent = open ? `Show all ${rows.length} ${noun}` : `Show top ${keep}`;
  });
  const box = h('div');
  box.append(wrap, btn);
  return box;
}

export const badge = (text: string, tone: 'ok' | 'warn' | 'none' | 'bad') => h('span', `status st-${tone}`, text);

export function feedList(items: any[], tools: Record<string, string> = {}) {
  const ul = h('ul', 'feed');
  if (!items.length) ul.append(h('li', undefined, 'No activity yet.'));
  for (const f of items) {
    const li = h('li');
    const verb = f.kind === 'invoke' ? 'Used' : f.kind === 'install' ? 'Installed' : 'Downloaded';
    li.append(h('span', `ev ev-${f.kind}`, verb), h('span', undefined, ` ${f.display} · ${f.user_name ?? 'someone'}${f.project ? ` · ${f.project}` : ''}${f.tool ? ` · ${tools[f.tool] ?? f.tool}` : ''}`), h('time', undefined, ago(f.ts)));
    ul.append(li);
  }
  return ul;
}

export function panel(title: string, ...children: Node[]) {
  const p = h('section', 'panel');
  p.append(h('h2', undefined, title), ...children);
  return p;
}
