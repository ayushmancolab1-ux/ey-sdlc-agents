#!/usr/bin/env node
// Local stand-in for Vercel: serves catalogue_frontend/dist and the api/ functions, on an in-memory PGlite database.
// Usage: DEMO_PASSWORD=... node tools/dev-server.mjs [--port 4322]
import fs from 'node:fs';
import http from 'node:http';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';
import { useDb } from '../api/_lib/db.js';
import { pglite } from '../api/_lib/pglite.js';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const DIST = path.join(ROOT, 'catalogue_frontend', 'dist');
const port = Number(process.argv[process.argv.indexOf('--port') + 1]) || 4322;
if (!process.env.DEMO_PASSWORD) {
  console.error('set DEMO_PASSWORD (the password every demo account gets in this local database)');
  process.exit(2);
}
useDb(await pglite());

const TYPES = { '.html': 'text/html; charset=utf-8', '.js': 'text/javascript', '.css': 'text/css', '.svg': 'image/svg+xml', '.png': 'image/png', '.json': 'application/json', '.zip': 'application/zip', '.woff2': 'font/woff2' };

async function api(req, res, name) {
  const file = path.join(ROOT, 'api', `${name}.js`);
  if (!/^[a-z]+$/.test(name) || !fs.existsSync(file)) return void res.writeHead(404).end('not found');
  const mod = await import(pathToFileURL(file).href);
  const fn = mod[req.method];
  if (!fn) return void res.writeHead(405).end('method not allowed');
  const chunks = [];
  for await (const c of req) chunks.push(c);
  const headers = new Headers();
  for (const [k, v] of Object.entries(req.headers)) if (typeof v === 'string') headers.set(k, v);
  const request = new Request(`http://${req.headers.host}${req.url}`, { method: req.method, headers, body: ['GET', 'HEAD'].includes(req.method) ? undefined : Buffer.concat(chunks) });
  const r = await fn(request);
  const out = {};
  r.headers.forEach((v, k) => { out[k] = v; });
  res.writeHead(r.status, out).end(Buffer.from(await r.arrayBuffer()));
}

function file(req, res) {
  let p = decodeURIComponent(new URL(req.url, 'http://x').pathname);
  let f = path.join(DIST, p);
  if (!f.startsWith(DIST)) return void res.writeHead(403).end();
  if (fs.existsSync(f) && fs.statSync(f).isDirectory()) f = path.join(f, 'index.html');
  if (!fs.existsSync(f)) return void res.writeHead(404, { 'content-type': 'text/html' }).end(fs.existsSync(path.join(DIST, '404.html')) ? fs.readFileSync(path.join(DIST, '404.html')) : 'not found');
  res.writeHead(200, { 'content-type': TYPES[path.extname(f)] ?? 'application/octet-stream' }).end(fs.readFileSync(f));
}

http.createServer((req, res) => {
  const m = req.url.match(/^\/api\/([a-z]+)/);
  (m ? api(req, res, m[1]) : Promise.resolve(file(req, res))).catch((e) => { console.error(e); res.writeHead(500).end('error'); });
}).listen(port, '127.0.0.1', () => console.log(`dev server: http://127.0.0.1:${port}`));
