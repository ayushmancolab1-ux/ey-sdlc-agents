// Copies build outputs and brand files into the site. Never draws or substitutes brand artwork:
// a missing file becomes a labelled placeholder (logo) or a text chip (tool icons), with a warning.
import fs from 'node:fs';
import path from 'node:path';
import { createRequire } from 'node:module';
import { fileURLToPath } from 'node:url';

const SITE = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const ROOT = path.resolve(SITE, '..');
const BRAND = path.join(ROOT, 'planning', 'reference', 'brand');
const PUB = path.join(SITE, 'public');
const DATA = path.join(SITE, 'src', 'data');
const warn = (m) => console.warn(`\x1b[33m[site] warning:\x1b[0m ${m}`);

const regPath = path.join(ROOT, 'dist', 'registry.json');
if (!fs.existsSync(regPath)) {
  console.error('[site] dist/registry.json is missing: run `npm run build` (or tools/build_registry.py) first');
  process.exit(1);
}
const registry = JSON.parse(fs.readFileSync(regPath, 'utf8'));
fs.mkdirSync(DATA, { recursive: true });
fs.writeFileSync(path.join(DATA, 'registry.json'), JSON.stringify(registry));

const copyTree = (from, to) => {
  fs.rmSync(to, { recursive: true, force: true });
  if (fs.existsSync(from)) fs.cpSync(from, to, { recursive: true });
  else warn(`${path.relative(ROOT, from)} is missing; downloads will 404 until the build has run`);
};
copyTree(path.join(ROOT, 'dist', 'downloads'), path.join(PUB, 'downloads'));
// Raw skill files for the in-browser bundle builder.
copyTree(path.join(ROOT, 'skills'), path.join(PUB, 'downloads', 'skills'));

// Brand files: copied as-is, never modified.
const brandOut = path.join(PUB, 'brand');
fs.rmSync(brandOut, { recursive: true, force: true });
fs.mkdirSync(path.join(brandOut, 'agent-icons'), { recursive: true });
const brand = { logo: null, icons: {}, fonts: [] };
const logo = path.join(BRAND, registry.brand.logo);
if (fs.existsSync(logo)) {
  fs.copyFileSync(logo, path.join(brandOut, registry.brand.logo));
  brand.logo = `brand/${registry.brand.logo}`;
} else warn(`brand logo ${path.relative(ROOT, logo)} not found: rendering a labelled "EY logo" placeholder`);
for (const t of registry.tools) {
  const f = path.join(BRAND, 'agent-icons', t.icon);
  if (fs.existsSync(f)) {
    fs.copyFileSync(f, path.join(brandOut, 'agent-icons', t.icon));
    brand.icons[t.id] = `brand/agent-icons/${t.icon}`;
  } else {
    brand.icons[t.id] = null;
    warn(`agent icon ${path.relative(ROOT, f)} not found: using a text chip for ${t.label}`);
  }
}
const fontDir = path.join(BRAND, 'fonts');
for (const f of fs.existsSync(fontDir) ? fs.readdirSync(fontDir) : []) {
  if (!/\.(woff2?|ttf|otf)$/i.test(f)) continue;
  fs.mkdirSync(path.join(brandOut, 'fonts'), { recursive: true });
  fs.copyFileSync(path.join(fontDir, f), path.join(brandOut, 'fonts', f));
  brand.fonts.push(`brand/fonts/${f}`);
}
if (!brand.fonts.length) warn('no licensed EYInterstate font files supplied: using the system UI font stack');
fs.writeFileSync(path.join(DATA, 'brand.json'), JSON.stringify(brand, null, 2));

// Lucide line icons, inlined at build time (no runtime fetch).
const require = createRequire(import.meta.url);
const lucideDir = path.join(path.dirname(require.resolve('lucide-static/package.json')), 'icons');
const UI = ['kanban', 'drafting-compass', 'rocket', 'activity', 'log-in', 'log-out', 'user', 'laptop', 'layout-dashboard', 'briefcase', 'users', 'folder-kanban', 'trending-up', 'trending-down', 'circle-alert', 'arrow-left', 'arrow-right', 'route', 'code', 'search-code', 'shield-check', 'download', 'search', 'check', 'x', 'copy', 'chevron-right', 'package', 'terminal', 'folder', 'file', 'git-branch', 'book-open', 'circle', 'plus', 'layers'];
const names = new Set([...UI, ...registry.skills.map((s) => s.icon), ...registry.kits.map((k) => k.icon)]);
const icons = {};
for (const n of names) {
  const f = path.join(lucideDir, `${n}.svg`);
  if (!fs.existsSync(f)) {
    warn(`lucide icon '${n}' not found: using 'circle'`);
    continue;
  }
  icons[n] = fs.readFileSync(f, 'utf8').replace(/<!--[\s\S]*?-->/g, '').match(/<svg[^>]*>([\s\S]*)<\/svg>/)[1].trim();
}
fs.writeFileSync(path.join(DATA, 'icons.json'), JSON.stringify(icons));
console.log(`[site] prepared ${registry.skills.length} skills, ${Object.keys(icons).length} icons`);
