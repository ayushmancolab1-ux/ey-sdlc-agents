// Checks every internal href/src in the built site resolves to a file. Usage: node tools/check_links.mjs <dist>
import fs from 'node:fs';
import path from 'node:path';

const dist = path.resolve(process.argv[2] ?? 'catalogue_frontend/dist');
const base = (process.env.SITE_BASE ?? '/').replace(/\/?$/, '/');
const pages = [];
const walk = (d) => fs.readdirSync(d, { withFileTypes: true }).forEach((e) => {
  const p = path.join(d, e.name);
  if (e.isDirectory()) walk(p);
  else if (e.name.endsWith('.html')) pages.push(p);
});
walk(dist);
const missing = [];
for (const page of pages) {
  const html = fs.readFileSync(page, 'utf8');
  for (const [, url] of html.matchAll(/(?:href|src)="([^"#?]+)[^"]*"/g)) {
    if (/^(https?:|mailto:|data:)/.test(url) || !url.startsWith(base) || url.startsWith(`${base}api/`)) continue; // api/ is served by functions
    let p = path.join(dist, decodeURI(url.slice(base.length)));
    if (fs.existsSync(p) && fs.statSync(p).isDirectory()) p = path.join(p, 'index.html');
    if (!fs.existsSync(p)) missing.push(`${path.relative(dist, page)} -> ${url}`);
  }
}
missing.forEach((m) => console.error(`broken: ${m}`));
console.log(`links: ${pages.length} pages checked, ${missing.length} broken`);
process.exit(missing.length ? 1 : 0);
