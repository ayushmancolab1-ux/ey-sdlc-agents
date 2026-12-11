import { HttpError } from './http.js';
import { SCHEMA } from './schema.js';
import { seed } from './seed.js';

let run = null; // (text, params) => Promise<rows>
let ready = null;

// Tests and the local dev server inject PGlite here; production uses Neon over HTTPS.
export function useDb(fn) {
  run = fn;
  ready = null;
}

async function connect() {
  const url = process.env.DATABASE_URL ?? process.env.POSTGRES_URL;
  if (!url) throw new HttpError(503, 'database not configured: attach Neon Postgres to the Vercel project');
  const { neon } = await import('@neondatabase/serverless');
  const sql = neon(url);
  return (text, params) => sql.query(text, params);
}

async function prepare() {
  for (const stmt of SCHEMA) await run(stmt, []);
  await seed(run);
}

export async function q(text, params = []) {
  if (!run) run = await connect();
  if (!ready) ready = prepare().catch((e) => { ready = null; throw e; });
  await ready;
  return run(text, params);
}

export const one = async (text, params) => (await q(text, params))[0] ?? null;
