// Tool -> folder map and the dedupe rule (planning/01 §7.1). The map itself lives in catalog.yaml
// (copied to cli/catalog.json at build), so the CLI, the site and the zip builder share one source.
// Pure module: no Node imports, so the site's bundle tray can reuse it in the browser.

export function toolById(catalog, id) {
  const t = catalog.tools.find((x) => x.id === id);
  if (!t) throw new Error(`unknown tool '${id}' (choose from: ${catalog.tools.map((x) => x.id).join(', ')})`);
  return t;
}

// Aliases people type: claude, copilot, vibes, agentforce, gemini.
const ALIASES = { claude: 'claude-code', copilot: 'github-copilot', vibes: 'agentforce-vibes', agentforce: 'agentforce-vibes', gemini: 'antigravity', openai: 'codex' };
export const normaliseTool = (id) => ALIASES[id] ?? id;

/**
 * Decide which folders to write for the chosen tools.
 * @returns {{ dirs: {dir: string, tools: string[]}[], skipped: {tool: string, reason: string}[], notes: string[] }}
 * `dir` is relative to the project root, or starts with "~/" for global scope.
 */
export function plan(catalog, toolIds, { global = false, layout = 'dedupe' } = {}) {
  const tools = [...new Set(toolIds.map(normaliseTool))].map((id) => toolById(catalog, id));
  const skipped = [];
  const usable = tools.filter((t) => {
    const own = global ? t.global : t.project;
    if (!own) skipped.push({ tool: t.id, reason: `${t.label} has no documented ${global ? 'global' : 'project'} skills folder; use project scope` });
    return Boolean(own);
  });
  const own = (t) => (global ? t.global : t.project);
  const reads = (t) => new Set([own(t), ...((global ? t.reads_global : t.reads_project) ?? [])]);

  if (layout === 'per-tool') {
    const byDir = new Map();
    for (const t of usable) byDir.set(own(t), [...(byDir.get(own(t)) ?? []), t.id]);
    return { dirs: [...byDir].map(([dir, ids]) => ({ dir, tools: ids })), skipped, notes: [] };
  }

  // Greedy minimum cover: candidates are the selected tools' own folders.
  const candidates = [...new Set(usable.map(own))];
  const uncovered = new Set(usable.map((t) => t.id));
  const dirs = [];
  for (const t of usable) {
    if (!uncovered.has(t.id)) continue;
    const covers = (dir) => usable.filter((u) => uncovered.has(u.id) && reads(u).has(dir)).map((u) => u.id);
    let best = own(t);
    for (const c of candidates) {
      if (covers(c).includes(t.id) && covers(c).length > covers(best).length) best = c;
    }
    const ids = covers(best);
    ids.forEach((id) => uncovered.delete(id));
    dirs.push({ dir: best, tools: ids });
  }
  const notes = dirs.flatMap(({ dir, tools: ids }) =>
    ids
      .filter((id) => own(toolById(catalog, id)) !== dir)
      .map((id) => `${toolById(catalog, id).label} reads ${dir}, so it is not written twice (use --layout per-tool to override)`)
  );
  return { dirs, skipped, notes };
}

// How a user invokes a skill in a tool (site cards and CLI output).
export function invocation(tool, name) {
  return tool.invoke ? tool.invoke.replace('{name}', name) : 'ask naturally (triggers on its description)';
}
