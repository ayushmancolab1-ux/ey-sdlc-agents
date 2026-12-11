export class HttpError extends Error {
  constructor(status, message) { super(message); this.status = status; }
}

export function json(status, data, headers = {}) {
  return new Response(JSON.stringify(data), {
    status,
    headers: { 'content-type': 'application/json; charset=utf-8', 'cache-control': 'no-store', ...headers },
  });
}

export function redirect(location, headers = {}) {
  return new Response(null, { status: 302, headers: { location, 'cache-control': 'no-store', ...headers } });
}

// CSRF guard for every state-changing request: browsers mark cross-site requests with Sec-Fetch-Site, and an exact
// application/json type cannot be sent cross-site without a CORS preflight (which this API never grants).
export async function body(req, limit = 16_384) {
  const type = (req.headers.get('content-type') ?? '').split(';')[0].trim().toLowerCase();
  if (type !== 'application/json') throw new HttpError(415, 'send application/json');
  const text = await req.text();
  if (text.length > limit) throw new HttpError(413, 'body too large');
  try {
    const v = JSON.parse(text || '{}');
    if (!v || typeof v !== 'object') throw new Error();
    return v;
  } catch {
    throw new HttpError(400, 'invalid JSON');
  }
}

export const action = (req) => new URL(req.url).searchParams.get('action') ?? '';
export const param = (req, k) => new URL(req.url).searchParams.get(k);
// Vercel sets x-real-ip (and rewrites x-forwarded-for) from the connection, so clients cannot choose it there.
export const clientIp = (req) => req.headers.get('x-real-ip') || (req.headers.get('x-forwarded-for') ?? '').split(',')[0].trim() || 'local';

// Wraps a handler: HttpError becomes its status, anything else a 500 without internals.
export function handle(fn) {
  return async (req) => {
    try {
      // CSRF: browsers mark cross-site requests; no state-changing call is ever legitimate from another site
      if (req.method !== 'GET' && req.headers.get('sec-fetch-site') === 'cross-site') throw new HttpError(403, 'cross-site request refused');
      return await fn(req);
    } catch (e) {
      if (e instanceof HttpError) return json(e.status, { error: e.message });
      console.error(e);
      return json(500, { error: 'server error' });
    }
  };
}
