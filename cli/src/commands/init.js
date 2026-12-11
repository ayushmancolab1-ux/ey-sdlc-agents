import fs from 'node:fs';
import path from 'node:path';
import { exists } from '../fsutil.js';
import { pointerText, upsertBlock } from '../markers.js';
import { ask, confirm } from '../prompt.js';
import { UsageError } from '../args.js';

const read = (p) => (fs.existsSync(p) ? fs.readFileSync(p, 'utf8') : '');

// Detect the stack from manifests in the project root (and one level down).
export function detectStack(cwd) {
  const files = new Set();
  for (const e of fs.readdirSync(cwd, { withFileTypes: true })) {
    if (e.isFile()) files.add(e.name);
    else if (e.isDirectory() && !e.name.startsWith('.') && e.name !== 'node_modules') {
      for (const f of fs.readdirSync(path.join(cwd, e.name))) files.add(f);
    }
  }
  const has = (re) => [...files].some((f) => re.test(f));
  const pkg = read(path.join(cwd, 'package.json'));
  const pom = read(path.join(cwd, 'pom.xml')) + read(path.join(cwd, 'build.gradle')) + read(path.join(cwd, 'build.gradle.kts'));
  const py = read(path.join(cwd, 'pyproject.toml')) + read(path.join(cwd, 'requirements.txt'));
  const s = { languages: [], frameworks: [], platform: [], packs: ['ey-general'], unit: '', frontend: '', e2e: '' };
  const add = (k, v) => !s[k].includes(v) && s[k].push(v);
  if (pkg) {
    add('languages', files.has('tsconfig.json') || /"typescript"/.test(pkg) ? 'typescript' : 'javascript');
    for (const [re, fw] of [[/"react"/, 'react'], [/"@angular\/core"/, 'angular'], [/"vue"/, 'vue'], [/"next"/, 'next'], [/"express"/, 'express'], [/"@nestjs\/core"/, 'nestjs']]) if (re.test(pkg)) add('frameworks', fw);
    s.frontend = /"vitest"/.test(pkg) ? 'vitest' : /"jest"/.test(pkg) ? 'jest' : '';
    if (/"@playwright\/test"/.test(pkg)) s.e2e = 'playwright';
    add('packs', 'javascript-typescript');
  }
  if (pom) {
    add('languages', /kotlin/.test(pom) ? 'kotlin' : 'java');
    if (/spring-boot/.test(pom)) add('frameworks', 'spring-boot');
    s.unit = 'junit5';
    add('packs', 'java-spring');
  }
  if (has(/\.(csproj|sln)$/)) {
    add('languages', 'csharp');
    add('frameworks', 'dotnet');
    s.unit ||= 'xunit';
    add('packs', 'dotnet');
  }
  if (py) {
    add('languages', 'python');
    for (const fw of ['django', 'flask', 'fastapi']) if (new RegExp(fw, 'i').test(py)) add('frameworks', fw);
    s.unit ||= 'pytest';
    add('packs', 'python');
  }
  if (files.has('sfdx-project.json')) {
    add('languages', 'apex');
    add('frameworks', 'lwc');
    add('platform', 'salesforce');
    s.unit ||= 'apex';
    add('packs', 'salesforce-apex-lwc');
  }
  if (files.has('go.mod')) add('languages', 'go');
  add('packs', 'security-owasp');
  return s;
}

export function renderProfile(template, name, s) {
  const arr = (xs) => `[${xs.join(', ')}]`;
  return template
    .replace('project: { name: "", domain: "" }', `project: { name: ${JSON.stringify(name)}, domain: "" }`)
    .replace(/languages: \[\]/, `languages: ${arr(s.languages)}`)
    .replace(/frameworks: \[\]/, `frameworks: ${arr(s.frameworks)}`)
    .replace(/platform: \[\]/, `platform: ${arr(s.platform)}`)
    .replace(/packs: \[[^\]]*\]/, `packs: ${arr(s.packs)}`)
    .replace('testing: { unit: "", frontend: "", e2e: "",', `testing: { unit: "${s.unit}", frontend: "${s.frontend}", e2e: "${s.e2e}",`);
}

export async function init(ctx) {
  const { flags, source, log, cwd } = ctx;
  const dir = path.join(cwd, '.ey-agents');
  const profile = path.join(dir, 'profile.yaml');
  if (exists(profile) && !flags.force) {
    if (flags.project === undefined) log.info('.ey-agents/profile.yaml already exists (use --force to regenerate)');
  } else {
    const s = detectStack(cwd);
    log.info(`detected: languages ${s.languages.join(', ') || 'none'}; frameworks ${s.frameworks.join(', ') || 'none'}; packs ${s.packs.join(', ')}`);
    const name = await ask(flags, 'Project name?', path.basename(cwd));
    fs.mkdirSync(dir, { recursive: true });
    fs.writeFileSync(profile, renderProfile(source.catalog.templates.profile, name, s));
    log.ok('+ .ey-agents/profile.yaml (review and commit it)');
  }
  if (flags.project !== undefined) {
    const code = String(flags.project).trim();
    if (!/^[A-Za-z0-9_-]{1,40}$/.test(code)) throw new UsageError('--project takes an org project code such as PAY (see `ey-agents projects`)');
    const text = fs.readFileSync(profile, 'utf8');
    fs.writeFileSync(profile, /^org_project:/m.test(text) ? text.replace(/^org_project:.*$/m, `org_project: ${code}`) : `${text.trimEnd()}\n\n# Org project this repo belongs to: agent usage is reported against it.\norg_project: ${code}\n`);
    log.ok(`~ .ey-agents/profile.yaml (org_project: ${code})`);
  }
  // Keep toolkit reports out of git without touching the repo's own .gitignore.
  if (!exists(path.join(dir, '.gitignore'))) fs.writeFileSync(path.join(dir, '.gitignore'), 'reports/\n');
  const rules = path.join(dir, 'standards', 'project-rules.md');
  if (!exists(rules)) {
    fs.mkdirSync(path.dirname(rules), { recursive: true });
    fs.writeFileSync(rules, '# Project rules\n\nProject-specific coding rules. They override the standards packs. Use IDs like `PRJ-001`.\n');
  }
  const targets = ['AGENTS.md', 'CLAUDE.md', path.join('.github', 'copilot-instructions.md')];
  const wantMarkers = flags.markers || (await confirm(flags, `Add a short EY agents pointer block to ${targets.join(', ')}?`, false));
  if (wantMarkers) {
    const lockDirs = Object.values(ctx.lock?.skills ?? {}).flatMap((e) => e.installs.map((i) => i.dir));
    for (const t of targets) {
      if (upsertBlock(path.join(cwd, t), pointerText([...new Set(lockDirs)]))) log.ok(`~ ${t} (marker block)`);
    }
  }
  return 0;
}
