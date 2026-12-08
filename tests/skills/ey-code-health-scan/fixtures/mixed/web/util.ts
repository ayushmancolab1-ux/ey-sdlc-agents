export const pick = (a?: number, b?: number): number => {
  const v = a ?? b;
  return v !== undefined && v > 0 ? v : 0;
};

export async function load(id: string): Promise<string> {
  const url = `https://example.invalid/${id}?q={if}`;
  try {
    return await fetch(url).then((r) => r.text());
  } catch (e) {
    return "";
  }
}
