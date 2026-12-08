// formatName is imported by tools/gen.mjs through its emitted .js name
export function formatName(n: string): string {
  return shout(n);
}

function shout(n: string): string {
  return n.toUpperCase();
}

function neverCalled(): number {
  return 0;
}

export const LOCAL_ONLY = 3;
export const doubled = LOCAL_ONLY * 2;
export { formatName as fmt };
