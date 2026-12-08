// Pure module (no Node imports): also used by the site's bundle tray.
// Text for EY-AGENTS-README.txt, filled from the shared template (same as tools/build_downloads.py).
export function bundleReadme(catalog, tool, skills) {
  const invokeHelp = tool.invoke
    ? `In ${tool.label}, ask naturally (skills trigger on their description) or invoke one directly, e.g. ${tool.invoke.replace('{name}', 'ey-code-review')}`
    : `In ${tool.label}, ask naturally: skills trigger on their description.`;
  const values = {
    tool_label: tool.label,
    dir: tool.project,
    count: String(skills.length),
    skills: skills.map((s) => `  - ${s.name} (${s.display}, v${s.version})`).join('\n'),
    invoke_help: invokeHelp,
    repo: catalog.repo.github,
    tool_id: tool.id,
  };
  return catalog.templates.bundle_readme.replace(/\{\{(\w+)\}\}/g, (m, k) => values[k] ?? m);
}
