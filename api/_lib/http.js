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

// JSON bodies only: a cross-site <form> cannot send application/json without a CORS preflight, which blocks CSRF.
export async function body(req, limit = 16_384) {
  if (!(req.headers.get('content-type') ?? '').includes('application/json')) throw new HttpError(415, 'send application/json');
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
export const clientIp = (req) => (req.headers.get('x-forwarded-for') ?? '').split(',')[0].trim() || req.headers.get('x-real-ip') || 'local';

// Wraps a handler: HttpError becomes its status, anything else a 500 without internals.
export function handle(fn) {
  return async (req) => {
    try {
      return await fn(req);
    } catch (e) {
      if (e instanceof HttpError) return json(e.status, { error: e.message });
      console.error(e);
      return json(500, { error: 'server error' });
    }
  };
}
