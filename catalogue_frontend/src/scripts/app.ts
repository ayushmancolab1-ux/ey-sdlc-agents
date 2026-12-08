// One small island for the whole site: tool picker, search, bundle tray, copy buttons.
import { bundleReadme } from '../../../cli/src/readme.js';

type Tool = { id: string; label: string; invoke: string; project: string; global: string };
type Data = {
  base: string; release: string; repo: { github: string }; tools: Tool[];
  templates: { profile: string; bundle_readme: string };
  skills: Record<string, { display: string; version: string; files: string[]; catalog: string }>;
};
const D: Data = JSON.parse(document.getElementById('ey-data')!.textContent!);
const $$ = <T extends Element = HTMLElement>(sel: string, root: ParentNode = document) => [...root.querySelectorAll<T>(sel)] as T[];
const store = {
  get: (k: string) => { try { return localStorage.getItem(k); } catch { return null; } },
  set: (k: string, v: string) => { try { localStorage.setItem(k, v); } catch { /* private mode */ } },
};
const announce = (msg: string) => { const l = document.getElementById('live'); if (l) l.textContent = msg; };
const npx = `npx github:${D.repo.github}`;
// Noon UTC so no timezone pushes it before the zip epoch (1980-01-01), which wraps to 2107+.
const ZIP_DATE = new Date(Date.UTC(1980, 0, 1, 12));
const params = new URLSearchParams(location.search);

// ---------- tool ----------
let tool: Tool = D.tools.find((t) => t.id === (params.get('tool') ?? store.get('ey.tool'))) ?? D.tools[0];
const invoke = (name: string) => (tool.invoke ? tool.invoke.replace('{name}', name) : 'ask naturally');

function applyTool() {
  $$('[data-set-tool]').forEach((b) => {
    const on = b.dataset.setTool === tool.id;
    b.setAttribute(b.getAttribute('role') === 'tab' ? 'aria-selected' : 'aria-pressed', String(on));
    if (b.getAttribute('role') === 'tab') b.tabIndex = on ? 0 : -1;
  });
  $$('[data-for-tool]').forEach((el) => (el.hidden = el.dataset.forTool !== tool.id));
  $$('[data-tool-label]').forEach((el) => (el.textContent = tool.label));
  $$('[data-tool-dir]').forEach((el) => (el.textContent = tool.project));
  $$<HTMLAnchorElement>('[data-download]').forEach((a) => (a.href = `${D.base}downloads/skill/${tool.id}/${a.dataset.download}.zip`));
  $$('[data-invoke]').forEach((el) => (el.textContent = invoke(el.dataset.invoke!)));
  renderTray();
}
function setTool(id: string) {
  tool = D.tools.find((t) => t.id === id) ?? tool;
  store.set('ey.tool', tool.id);
  const p = new URLSearchParams(location.search);
  p.set('tool', tool.id);
  history.replaceState(null, '', `${location.pathname}?${p}${location.hash}`);
  applyTool();
}
document.addEventListener('click', (e) => {
  const b = (e.target as HTMLElement).closest<HTMLElement>('[data-set-tool]');
  if (b) setTool(b.dataset.setTool!);
});
// Arrow keys move between tabs (WAI-ARIA tabs pattern).
document.addEventListener('keydown', (e) => {
  const t = (e.target as HTMLElement).closest<HTMLElement>('[role=tab]');
  if (!t || !['ArrowLeft', 'ArrowRight'].includes(e.key)) return;
  const tabs = $$('[role=tab]', t.parentElement!);
  const next = tabs[(tabs.indexOf(t) + (e.key === 'ArrowRight' ? 1 : tabs.length - 1)) % tabs.length];
  next.focus();
  setTool(next.dataset.setTool!);
});

// ---------- search ----------
const search = document.getElementById('search') as HTMLInputElement | null;
function runSearch() {
  const terms = (search?.value ?? '').toLowerCase().split(/\s+/).filter(Boolean);
  let shown = 0;
  $$('[data-search]').forEach((el) => {
    const hay = el.dataset.search!;
    const hit = terms.every((t) => hay.includes(t));
    el.hidden = !hit;
    if (hit) shown++;
  });
  $$('[data-search-group]').forEach((g) => (g.hidden = !$$('[data-search]', g).some((c) => !c.hidden)));
  $$('[data-search-section]').forEach((s) => (s.hidden = !$$('[data-search]', s).some((c) => !c.hidden)));
  $$('[data-search-empty]').forEach((el) => (el.hidden = shown > 0));
  if (terms.length) announce(`${shown} result${shown === 1 ? '' : 's'}`);
}
search?.addEventListener('input', runSearch);

// ---------- bundle ----------
const bundle = new Set<string>(
  (params.get('b') ?? store.get('ey.bundle') ?? '').split(',').filter((n) => n in D.skills)
);
const saveBundle = () => store.set('ey.bundle', [...bundle].join(','));
const ordered = () => Object.keys(D.skills).filter((n) => bundle.has(n));

function renderTray() {
  const tray = document.getElementById('tray');
  if (!tray) return;
  tray.hidden = bundle.size === 0;
  $$('[data-tray-count]').forEach((el) => (el.textContent = String(bundle.size)));
  $$<HTMLInputElement>('[data-add]').forEach((c) => (c.checked = bundle.has(c.dataset.add!)));
  const names = ordered().join(' ');
  $$('[data-tray-cmd=global]').forEach((el) => (el.textContent = tool.global ? `${npx} add ${names} --tool ${tool.id} --global` : `${tool.label} has no global skills folder; install per project.`));
  const link = $$<HTMLAnchorElement>('[data-tray-link]')[0];
  if (link) link.href = `${D.base}?tool=${tool.id}&b=${ordered().join(',')}`;
}
function toggle(names: string[], on: boolean) {
  names.forEach((n) => (on ? bundle.add(n) : bundle.delete(n)));
  saveBundle();
  renderTray();
  announce(on ? `Added ${names.length === 1 ? D.skills[names[0]].display : `${names.length} skills`} to bundle. ${bundle.size} selected.` : `Removed from bundle. ${bundle.size} selected.`);
}
document.addEventListener('change', (e) => {
  const c = e.target as HTMLInputElement;
  if (c.dataset?.add) toggle([c.dataset.add], c.checked);
});
document.addEventListener('click', (e) => {
  const el = e.target as HTMLElement;
  const many = el.closest<HTMLElement>('[data-add-many]');
  if (many) toggle(many.dataset.addMany!.split(',').filter((n) => n in D.skills), true);
  if (el.closest('[data-tray-clear]')) { bundle.clear(); saveBundle(); renderTray(); announce('Bundle cleared'); }
  if (el.closest('[data-tray-copy]')) copy(`${npx} add ${ordered().join(' ')} --tool ${tool.id}`, el.closest('button')!);
  if (el.closest('[data-tray-zip]')) downloadZip(el.closest('button') as HTMLButtonElement);
  const cp = el.closest<HTMLElement>('[data-copy]');
  if (cp) copy(cp.parentElement!.querySelector('code')!.textContent ?? '', cp);
});

async function copy(text: string, btn: HTMLElement) {
  try {
    await navigator.clipboard.writeText(text);
    announce('Copied to clipboard');
    btn.classList.add('copied');
    setTimeout(() => btn.classList.remove('copied'), 1200);
  } catch {
    announce('Copy failed; select the text and copy it manually');
  }
}

// Built in the browser with the same layout as the release zips (planning/01 §7.3).
async function downloadZip(btn: HTMLButtonElement) {
  const label = btn.querySelector('span:last-child')!;
  const old = label.textContent;
  btn.disabled = true;
  label.textContent = 'Building…';
  try {
    const { default: JSZip } = await import('jszip');
    const zip = new JSZip();
    const names = ordered();
    await Promise.all(names.flatMap((n) => D.skills[n].files.map(async (f) => {
      const r = await fetch(`${D.base}downloads/skills/${n}/${f}`);
      if (!r.ok) throw new Error(`${n}/${f}: HTTP ${r.status}`);
      const exec = f.startsWith('scripts/') && f.endsWith('.py') && !f.split('/').pop()!.startsWith('_');
      zip.file(`${tool.project}/${n}/${f}`, await r.arrayBuffer(), { unixPermissions: exec ? 0o755 : 0o644, date: ZIP_DATE, createFolders: false });
    })));
    const meta = names.map((n) => ({ name: n, display: D.skills[n].display, version: D.skills[n].version }));
    zip.file('.ey-agents/profile.template.yaml', D.templates.profile, { date: ZIP_DATE, createFolders: false });
    zip.file('EY-AGENTS-README.txt', bundleReadme(D, tool, meta), { date: ZIP_DATE });
    const blob = await zip.generateAsync({ type: 'blob', compression: 'DEFLATE', platform: 'UNIX' });
    const a = document.createElement('a');
    a.href = URL.createObjectURL(blob);
    a.download = `ey-sdlc-bundle-${tool.id}.zip`;
    a.click();
    setTimeout(() => URL.revokeObjectURL(a.href), 10_000);
    announce(`Bundle zip with ${names.length} skills downloaded`);
  } catch (err) {
    announce(`Could not build the zip: ${(err as Error).message}`);
    console.error(err);
  } finally {
    btn.disabled = false;
    label.textContent = old;
  }
}

applyTool();
