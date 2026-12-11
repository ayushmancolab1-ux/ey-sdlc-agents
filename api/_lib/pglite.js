// Dev and test only: an in-process Postgres with the same (text, params) => rows shape as Neon.
export async function pglite(dataDir) {
  const { PGlite } = await import('@electric-sql/pglite');
  const db = new PGlite(dataDir);
  return async (text, params = []) => (await db.query(text, params)).rows;
}
