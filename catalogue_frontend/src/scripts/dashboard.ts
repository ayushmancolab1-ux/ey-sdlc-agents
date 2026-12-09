// Agent Review Cockpit: renders /api/stats, or labelled sample data when live reporting is not connected.
// All values are written with textContent, never innerHTML.
interface Meta { skills: { name: string; display: string; kind: string; domain: string }[]; tools: { id: string; label: string }[] }
interface Stats {
  configured: boolean;
  totals: { install: number; invoke: number; download: number };
  skills: Record<string, { install: number; invoke: number; last?: string; machines?: number }>;
  tools: Record<string, { install: number; invoke: number }>;
  daily: { d: string; install: number; invoke: number }[];
  active: { d7: number; d30: number };
  feed: { t: string; e: string; skill: string; tool: string }[];
}

const SVG = 'http://www.w3.org/2000/svg';
const root = document.getElementById('cockpit');

function h(tag: string, cls?: string, text?: string): HTMLElement {
  const el = document.createElement(tag);
  if (cls) el.className = cls;
  if (text !== undefined) el.textContent = text;
  return el;
}
const $ = (id: string) => document.getElementById(id)!;
const n = (v: number) => v.toLocaleString('en-US');

function sample(meta: Meta): Stats {
  let seed = 20261209;
  const rnd = () => ((seed = (seed * 1664525 + 1013904223) >>> 0) / 2 ** 32);
  const now = Date.now();
  const skills: Stats['skills'] = {};
  meta.skills.forEach((s, i) => {
    if (i % 7 === 6) return; // some agents have no installs
    const install = 2 + Math.floor(rnd() * 14);
    const unused = i % 7 === 5;
    const invoke = unused ? 0 : Math.floor(install * (1 + rnd() * 9));
    skills[s.name] = { install, invoke, machines: Math.max(1, Math.ceil(install * 0.7)), last: invoke ? new Date(now - Math.floor(rnd() * rnd() * 20 * 864e5)).toISOString() : undefined };
  });
  const tools: Stats['tools'] = {};
  meta.tools.forEach((t, i) => { tools[t.id] = { install: Math.round(40 / (i + 1) + rnd() * 6), invoke: [112, 23, 0, 9, 0][i] ?? 0 }; });
  const daily = Array.from({ length: 30 }, (_, k) => {
    const day = new Date(now - (29 - k) * 864e5).toISOString().slice(0, 10);
    return { d: day, install: Math.floor(rnd() * 5), invoke: Math.floor(rnd() * 12 + k / 3) };
  });
  const names = Object.keys(skills).filter((s) => skills[s].invoke);
  const feed = Array.from({ length: 12 }, (_, k) => ({
    t: new Date(now - k * 47 * 60e3 - 3e5).toISOString(),
    e: k % 5 === 4 ? 'install' : 'invoke',
    skill: names[Math.floor(rnd() * names.length)],
    tool: meta.tools[Math.floor(rnd() * 2)].id,
  }));
  const sum = (k: 'install' | 'invoke') => Object.values(skills).reduce((a, s) => a + s[k], 0);
  return { configured: false, totals: { install: sum('install'), invoke: sum('invoke'), download: 0 }, skills, tools, daily, active: { d7: 9, d30: 17 }, feed };
}

function ago(iso?: string): string {
  if (!iso) return 'never';
  const m = Math.max(0, Math.round((Date.now() - Date.parse(iso)) / 60e3));
  if (m < 60) return `${Math.max(m, 1)} min ago`;
  if (m < 1440) return `${Math.round(m / 60)} h ago`;
  return `${Math.round(m / 1440)} d ago`;
}

function kpis(s: Stats, meta: Meta) {
  const used = Object.values(s.skills).filter((v) => v.invoke > 0).length;
  const top = Object.entries(s.skills).sort((a, b) => b[1].invoke - a[1].invoke)[0];
  const name = (k: string) => meta.skills.find((x) => x.name === k)?.display ?? k;
  const tiles: [string, string, string][] = [
    ['Invocations', n(s.totals.invoke), 'all time'],
    ['Installs', n(s.totals.install), 'agent installs'],
    ['Active installs', n(s.active.d7), `${n(s.active.d30)} in 30 days`],
    ['Agents used', `${used} of ${meta.skills.length}`, 'called at least once'],
    ['Most used', top && top[1].invoke ? name(top[0]) : 'None yet', top && top[1].invoke ? `${n(top[1].invoke)} invocations` : ''],
  ];
  const box = $('kpis');
  box.replaceChildren(...tiles.map(([label, value, sub]) => {
    const t = h('div', 'kpi');
    t.append(h('p', 'kpi-label', label), h('p', 'kpi-value', value), h('p', 'kpi-sub', sub));
    return t;
  }));
}

function daily(s: Stats) {
  const W = 600, H = 250, base = 220, left = 8;
  const max = Math.max(1, ...s.daily.flatMap((d) => [d.invoke, d.install]));
  const bw = (W - left) / s.daily.length;
  const svg = document.createElementNS(SVG, 'svg');
  svg.setAttribute('viewBox', `0 0 ${W} ${H}`);
  svg.setAttribute('role', 'img');
  svg.setAttribute('aria-label', `Daily invocations and installs for the last ${s.daily.length} days. ${n(s.daily.reduce((a, d) => a + d.invoke, 0))} invocations and ${n(s.daily.reduce((a, d) => a + d.install, 0))} installs in total.`);
  const rect = (x: number, v: number, cls: string, title: string) => {
    const ht = Math.max(v ? 2 : 0, (v / max) * (base - 10));
    const r = document.createElementNS(SVG, 'rect');
    r.setAttribute('x', String(x)); r.setAttribute('y', String(base - ht));
    r.setAttribute('width', String(Math.max(2, bw / 2 - 1.5))); r.setAttribute('height', String(ht));
    r.setAttribute('rx', '1.5'); r.setAttribute('class', cls);
    const t = document.createElementNS(SVG, 'title'); t.textContent = title; r.append(t);
    return r;
  };
  s.daily.forEach((d, i) => {
    const x = left + i * bw;
    svg.append(rect(x, d.invoke, 'bar-invoke', `${d.d}: ${d.invoke} invocations`), rect(x + bw / 2 - 1, d.install, 'bar-install', `${d.d}: ${d.install} installs`));
  });
  const axis = document.createElementNS(SVG, 'line');
  axis.setAttribute('x1', '0'); axis.setAttribute('x2', String(W)); axis.setAttribute('y1', String(base)); axis.setAttribute('y2', String(base)); axis.setAttribute('class', 'axis');
  svg.append(axis);
  [0, Math.floor(s.daily.length / 2), s.daily.length - 1].forEach((i, k) => {
    const t = document.createElementNS(SVG, 'text');
    t.setAttribute('x', String(left + i * bw + (k === 2 ? bw : 0))); t.setAttribute('y', String(H - 8));
    t.setAttribute('text-anchor', k === 0 ? 'start' : k === 2 ? 'end' : 'middle'); t.setAttribute('class', 'axis-text');
    t.textContent = s.daily[i].d.slice(5);
    svg.append(t);
  });
  $('daily').replaceChildren(svg);
}

function tools(s: Stats, meta: Meta) {
  const max = Math.max(1, ...meta.tools.map((t) => (s.tools[t.id]?.invoke ?? 0) + (s.tools[t.id]?.install ?? 0)));
  $('tools').replaceChildren(...meta.tools.map((t) => {
    const v = s.tools[t.id] ?? { install: 0, invoke: 0 };
    const row = h('div', 'hrow');
    const bar = h('div', 'hbar');
    const a = h('span', 'seg-invoke'); a.style.width = `${(v.invoke / max) * 100}%`;
    const b = h('span', 'seg-install'); b.style.width = `${(v.install / max) * 100}%`;
    bar.append(a, b);
    row.append(h('span', 'hlabel', t.label), bar, h('span', 'hval', `${n(v.invoke)} calls · ${n(v.install)} installs`));
    return row;
  }));
}

function table(s: Stats, meta: Meta) {
  const max = Math.max(1, ...Object.values(s.skills).map((v) => v.invoke));
  const week = Date.now() - 7 * 864e5;
  const rows = meta.skills.map((m) => ({ m, v: s.skills[m.name] ?? { install: 0, invoke: 0 } }))
    .sort((a, b) => b.v.invoke - a.v.invoke || b.v.install - a.v.install || a.m.display.localeCompare(b.m.display));
  $('agent-rows').replaceChildren(...rows.map(({ m, v }) => {
    const tr = h('tr');
    const status = !v.install ? ['Not installed', 'st-none'] : !v.invoke ? ['Installed, unused', 'st-warn'] : v.last && Date.parse(v.last) >= week ? ['Active', 'st-ok'] : ['Quiet this week', 'st-none'];
    const bar = h('div', 'cell-bar');
    const fill = h('span'); fill.style.width = `${(v.invoke / max) * 100}%`;
    bar.append(fill, h('b', undefined, n(v.invoke)));
    const cell = (node: HTMLElement | string, cls?: string) => { const td = h('td', cls); td.append(node); return td; };
    const name = h('th'); name.scope = 'row'; name.textContent = m.display;
    tr.append(name, cell(m.kind === 'toolkit' ? `${m.domain} (toolkit)` : m.domain), cell(n(v.install), 'num'), cell(bar),
      cell(v.install ? (v.invoke / v.install).toFixed(1) : '-', 'num'), cell(ago(v.last)), cell(h('span', `status ${status[1]}`, status[0])));
    return tr;
  }));
}

function feed(s: Stats, meta: Meta) {
  const name = (k: string) => meta.skills.find((x) => x.name === k)?.display ?? k;
  const tool = (k: string) => meta.tools.find((x) => x.id === k)?.label ?? k;
  $('feed').replaceChildren(...(s.feed.length ? s.feed.map((f) => {
    const li = h('li');
    li.append(h('span', `ev ev-${f.e}`, f.e === 'invoke' ? 'Called' : f.e === 'install' ? 'Installed' : 'Downloaded'), h('span', undefined, ` ${name(f.skill)} in ${tool(f.tool)}`), h('time', undefined, ago(f.t)));
    return li;
  }) : [h('li', undefined, 'No activity yet.')]));
}

function render(s: Stats, meta: Meta, banner?: string) {
  const b = $('banner');
  b.style.visibility = banner ? 'visible' : 'hidden';
  if (banner) b.textContent = banner;
  kpis(s, meta); daily(s); tools(s, meta); table(s, meta); feed(s, meta);
}

async function main(el: HTMLElement) {
  const meta: Meta = JSON.parse($('cockpit-meta').textContent!);
  const forced = new URLSearchParams(location.search).has('sample');
  let live: Stats | null = null;
  if (!forced && el.dataset.api) {
    try {
      const r = await fetch(el.dataset.api!, { headers: { accept: 'application/json' } });
      const j = r.ok && (r.headers.get('content-type') ?? '').includes('json') ? await r.json() : null;
      if (j?.configured) live = j as Stats;
    } catch { /* falls back to sample data */ }
  }
  if (live) {
    render(live, meta);
    setInterval(() => void fetch(el.dataset.api!).then((r) => r.json()).then((j) => j.configured && render(j, meta)).catch(() => {}), 30_000);
  } else {
    render(sample(meta), meta, 'SAMPLE DATA. Live usage reporting is not connected yet, so every number below is illustrative.');
  }
}

if (root) void main(root);
