import fs from 'node:fs';
import path from 'node:path';
import { list, UsageError } from '../args.js';
import { listFiles } from '../fsutil.js';
import { bundleReadme } from '../readme.js';
import { resolveSkills } from '../registry.js';
import { normaliseTool, toolById } from '../targets.js';
import { makeZip } from '../zip.js';

// Offline zip with the same layout as the site downloads (planning/01 §7.3).
export async function bundle(ctx) {
  const { flags, names, source, log } = ctx;
  const ids = list(flags.tool);
  if (ids.length !== 1) throw new UsageError('bundle: pass exactly one --tool');
  if (!flags.out) throw new UsageError('bundle: --out <file.zip> is required');
  const tool = toolById(source.catalog, normaliseTool(ids[0]));
  const skills = resolveSkills(source.catalog, names.length ? names : ['bundle:sdlc-full-journey']);
  const entries = [];
  for (const s of skills) {
    const src = path.join(source.skillsDir, s.name);
    for (const rel of listFiles(src)) {
      entries.push({
        name: `${tool.project}/${s.name}/${rel}`,
        data: fs.readFileSync(path.join(src, ...rel.split('/'))),
        executable: rel.startsWith('scripts/') && rel.endsWith('.py') && !path.basename(rel).startsWith('_'),
      });
    }
  }
  entries.push({ name: '.ey-agents/profile.template.yaml', data: Buffer.from(source.catalog.templates.profile) });
  entries.push({ name: 'EY-AGENTS-README.txt', data: Buffer.from(bundleReadme(source.catalog, tool, skills)) });
  const out = path.resolve(ctx.cwd, String(flags.out));
  fs.mkdirSync(path.dirname(out), { recursive: true });
  fs.writeFileSync(out, makeZip(entries));
  log.ok(`wrote ${out} (${skills.length} skill(s) for ${tool.label}; unzip at your repository root)`);
  return 0;
}
