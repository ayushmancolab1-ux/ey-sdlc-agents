import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { test } from 'node:test';
import { bumpSource, installed, makeProject, makeSource, readZip, run, tmp, ROOT } from './helpers.js';

const env = () => ({ cwd: makeProject(), home: tmp('ey-home-'), src: makeSource() });
const lock = (root) => JSON.parse(fs.readFileSync(path.join(root, '.ey-agents', 'lock.json'), 'utf8'));

const PROJECT = {
  'claude-code': '.claude/skills',
  'github-copilot': '.github/skills',
  codex: '.agents/skills',
  antigravity: '.agents/skills',
  'agentforce-vibes': '.vibes/skills',
};
for (const [tool, dir] of Object.entries(PROJECT)) {
  test(`project install for ${tool} -> ${dir}`, () => {
    const e = env();
    const r = run(['add', 'bundle:both', '--tool', tool], e);
    assert.equal(r.code, 0, r.err);
    assert.deepEqual(installed(e.cwd, dir), ['ey-alpha', 'ey-tool']);
    for (const other of new Set(Object.values(PROJECT))) if (other !== dir) assert.deepEqual(installed(e.cwd, other), []);
    assert.ok(fs.existsSync(path.join(e.cwd, dir, 'ey-tool', 'scripts', 'run.py')));
    assert.deepEqual(lock(e.cwd).skills['ey-alpha'].installs, [{ dir, tools: [tool] }]);
  });
}

const GLOBAL = {
  'claude-code': '.claude/skills',
  'github-copilot': '.copilot/skills',
  codex: '.agents/skills',
  antigravity: '.gemini/config/skills',
};
for (const [tool, dir] of Object.entries(GLOBAL)) {
  test(`global install for ${tool} -> ~/${dir}`, () => {
    const e = env();
    const r = run(['add', 'ey-alpha', '--tool', tool, '--global'], e);
    assert.equal(r.code, 0, r.err);
    assert.deepEqual(installed(e.home, dir), ['ey-alpha']);
    assert.ok(fs.existsSync(path.join(e.home, '.ey-agents', 'lock.json')));
    assert.ok(!fs.existsSync(path.join(e.cwd, '.ey-agents', 'lock.json')));
  });
}

test('global install for agentforce-vibes is refused with a warning', () => {
  const e = env();
  const r = run(['add', 'ey-alpha', '--tool', 'agentforce-vibes', '--global'], e);
  assert.equal(r.code, 2);
  assert.match(r.err, /no documented global skills folder/);
});

test('dedupe: claude-code + github-copilot writes only .claude/skills', () => {
  const e = env();
  const r = run(['add', 'ey-alpha', '--tool', 'claude-code,github-copilot'], e);
  assert.equal(r.code, 0, r.err);
  assert.deepEqual(installed(e.cwd, '.claude/skills'), ['ey-alpha']);
  assert.deepEqual(installed(e.cwd, '.github/skills'), []);
  assert.match(r.out, /GitHub Copilot reads \.claude\/skills/);
});

test('dedupe: codex + antigravity + copilot writes .agents/skills once', () => {
  const e = env();
  assert.equal(run(['add', 'ey-alpha', '--tool', 'codex,antigravity,github-copilot'], e).code, 0);
  assert.deepEqual(installed(e.cwd, '.agents/skills'), ['ey-alpha']);
  assert.deepEqual(installed(e.cwd, '.github/skills'), []);
});

test('--layout per-tool writes explicit folders, and doctor then reports the duplicate', () => {
  const e = env();
  assert.equal(run(['add', 'ey-alpha', '--tool', 'claude-code,github-copilot', '--layout', 'per-tool'], e).code, 0);
  assert.deepEqual(installed(e.cwd, '.claude/skills'), ['ey-alpha']);
  assert.deepEqual(installed(e.cwd, '.github/skills'), ['ey-alpha']);
  const d = run(['doctor'], e);
  assert.equal(d.code, 1);
  assert.match(d.err, /GitHub Copilot sees ey-alpha twice/);
});

test('global dedupe: copilot + codex share ~/.agents/skills', () => {
  const e = env();
  assert.equal(run(['add', 'ey-alpha', '--tool', 'github-copilot,codex', '--global'], e).code, 0);
  assert.deepEqual(installed(e.home, '.agents/skills'), ['ey-alpha']);
  assert.deepEqual(installed(e.home, '.copilot/skills'), []);
});

test('never overwrites a locally modified skill without --force', () => {
  const e = env();
  run(['add', 'ey-alpha', '--tool', 'claude-code'], e);
  const again = run(['add', 'ey-alpha', '--tool', 'claude-code'], e);
  assert.equal(again.code, 0);
  assert.match(again.out, /already at v1\.0\.0/);
  const f = path.join(e.cwd, '.claude/skills/ey-alpha/SKILL.md');
  fs.writeFileSync(f, 'my local edit\n');
  const r = run(['add', 'ey-alpha', '--tool', 'claude-code', '--yes'], e);
  assert.equal(r.code, 1);
  assert.match(r.err, /local changes/);
  assert.equal(fs.readFileSync(f, 'utf8'), 'my local edit\n');
  assert.equal(run(['add', 'ey-alpha', '--tool', 'claude-code', '--force'], e).code, 0);
  assert.match(fs.readFileSync(f, 'utf8'), /# Alpha/);
});

test('update: unmodified skills update; modified ones wait for --force', () => {
  const e = env();
  run(['add', 'bundle:both', '--tool', 'claude-code'], e);
  bumpSource(e.src, 'ey-alpha', 'references/a.md', 'new ref\n');
  bumpSource(e.src, 'ey-tool', 'scripts/run.py', 'print("v2")\n');
  fs.writeFileSync(path.join(e.cwd, '.claude/skills/ey-tool/scripts/run.py'), 'local\n');
  const dry = run(['update', '--dry-run'], e);
  assert.equal(dry.code, 1);
  assert.match(dry.out, /v1\.0\.0 → v1\.1\.0/);
  const r = run(['update', '--yes'], e);
  assert.equal(r.code, 1);
  assert.equal(fs.readFileSync(path.join(e.cwd, '.claude/skills/ey-alpha/references/a.md'), 'utf8'), 'new ref\n');
  assert.equal(fs.readFileSync(path.join(e.cwd, '.claude/skills/ey-tool/scripts/run.py'), 'utf8'), 'local\n');
  assert.equal(lock(e.cwd).skills['ey-alpha'].version, '1.1.0');
  assert.equal(run(['update', 'ey-tool', '--force'], e).code, 0);
  assert.equal(fs.readFileSync(path.join(e.cwd, '.claude/skills/ey-tool/scripts/run.py'), 'utf8'), 'print("v2")\n');
});

test('remove deletes the folder and the lock entry; keeps modified ones', () => {
  const e = env();
  run(['add', 'bundle:both', '--tool', 'codex'], e);
  fs.writeFileSync(path.join(e.cwd, '.agents/skills/ey-tool/SKILL.md'), 'edited\n');
  const r = run(['remove', 'ey-alpha', 'ey-tool', '--yes'], e);
  assert.equal(r.code, 1);
  assert.deepEqual(installed(e.cwd, '.agents/skills'), ['ey-tool']);
  assert.equal(lock(e.cwd).skills['ey-alpha'], undefined);
  assert.equal(run(['remove', 'ey-tool', '--force'], e).code, 0);
  assert.deepEqual(installed(e.cwd, '.agents/skills'), []);
});

test('bundle writes a zip laid out for the tool', () => {
  const e = env();
  const out = path.join(e.cwd, 'b.zip');
  const r = run(['bundle', 'bundle:both', '--tool', 'github-copilot', '--out', out], e);
  assert.equal(r.code, 0, r.err);
  const entries = readZip(out);
  const names = entries.map((x) => x.name);
  assert.ok(names.includes('.github/skills/ey-alpha/SKILL.md'));
  assert.ok(names.includes('.ey-agents/profile.template.yaml'));
  const readme = entries.find((x) => x.name === 'EY-AGENTS-README.txt').data.toString();
  assert.match(readme, /GitHub Copilot/);
  assert.match(readme, /ey-tool \(EY-TOOL, v1\.0\.0\)/);
  assert.equal(entries.find((x) => x.name.endsWith('scripts/run.py')).mode & 0o777, 0o755);
  assert.equal(entries.find((x) => x.name.endsWith('SKILL.md')).data.toString(), '---\nname: ey-alpha\n---\n# Alpha\n');
});

test('init --yes detects the stack and writes the profile; --markers is idempotent', () => {
  const e = env();
  fs.cpSync(path.join(ROOT, 'tests/sample-repos/salesforce-dx'), e.cwd, { recursive: true });
  fs.writeFileSync(path.join(e.cwd, 'package.json'), '{"devDependencies":{"jest":"29"}}');
  const r = run(['init', '--yes', '--markers'], e);
  assert.equal(r.code, 0, r.err);
  const profile = fs.readFileSync(path.join(e.cwd, '.ey-agents/profile.yaml'), 'utf8');
  assert.match(profile, /languages: \[javascript, apex\]/);
  assert.match(profile, /platform: \[salesforce\]/);
  assert.match(profile, /packs: \[hcl-general, javascript-typescript, salesforce-apex-lwc, security-owasp\]/);
  assert.equal(fs.readFileSync(path.join(e.cwd, '.ey-agents/.gitignore'), 'utf8'), 'reports/\n');
  const agents = fs.readFileSync(path.join(e.cwd, 'AGENTS.md'), 'utf8');
  run(['init', '--yes', '--markers'], e);
  assert.equal(fs.readFileSync(path.join(e.cwd, 'AGENTS.md'), 'utf8'), agents);
  assert.ok(fs.existsSync(path.join(e.cwd, '.github/copilot-instructions.md')));
  assert.equal(run(['doctor'], e).code, 0);
});

test('init without --markers leaves AGENTS.md alone', () => {
  const e = env();
  run(['init', '--yes'], e);
  assert.ok(!fs.existsSync(path.join(e.cwd, 'AGENTS.md')));
});

test('list, errors and help', () => {
  const e = env();
  const l = run(['list', '--json', '--catalog', 'toolkit'], e);
  assert.deepEqual(JSON.parse(l.out).map((s) => s.name), ['ey-tool']);
  assert.match(run(['list', '--phase', '03'], e).out, /ey-alpha/);
  assert.equal(run(['add', 'ey-nope', '--tool', 'codex'], e).code, 2);
  assert.match(run(['add', 'ey-alpha'], e).err, /--tool is required/);
  assert.equal(run(['frobnicate'], e).code, 2);
  assert.equal(run(['add', 'ey-alpha', '--tool', 'codex', '--layout', 'weird'], e).code, 2);
  assert.equal(run(['--help'], e).code, 0);
  assert.equal(run([], e).code, 2);
  assert.equal(run(['bundle', 'ey-alpha', '--tool', 'codex'], e).code, 2);
  assert.match(run(['--version'], e).out, /\d{4}\.\d+\.\d+/);
  assert.equal(run(['add', 'alpha', '--tool', 'claude'], e).code, 0); // prefix and alias are accepted
});

test('real source: ey-code-review installs into .github/skills for Copilot, and dedupes', { skip: !fs.existsSync(path.join(ROOT, 'skills/ey-code-review/SKILL.md')) }, () => {
  const cwd = makeProject();
  fs.cpSync(path.join(ROOT, 'tests/sample-repos/ts-react'), cwd, { recursive: true });
  const home = tmp('ey-home-');
  assert.equal(run(['add', 'ey-code-review', '--tool', 'github-copilot'], { cwd, home }).code, 0);
  assert.ok(fs.existsSync(path.join(cwd, '.github/skills/ey-code-review/SKILL.md')));
  const cwd2 = makeProject();
  assert.equal(run(['add', 'ey-code-review', '--tool', 'claude-code,github-copilot'], { cwd: cwd2, home }).code, 0);
  assert.deepEqual(installed(cwd2, '.claude/skills'), ['ey-code-review']);
  assert.ok(!fs.existsSync(path.join(cwd2, '.github')));
});

// Symlinks need admin rights on Windows runners; the lock-path checks are covered by the other tests.
const NO_SYMLINKS = process.platform === 'win32';

test('a hostile lock.json cannot steer update/remove outside skill folders', () => {
  const e = env();
  const victim = path.join(e.cwd, 'victim');
  fs.mkdirSync(path.join(victim, 'ey-alpha'), { recursive: true });
  fs.writeFileSync(path.join(victim, 'ey-alpha', 'keep.txt'), 'keep');
  fs.mkdirSync(path.join(e.cwd, '.ey-agents'), { recursive: true });
  fs.writeFileSync(path.join(e.cwd, '.ey-agents', 'lock.json'), JSON.stringify({
    skills: {
      'ey-alpha': { version: '0.1.0', sha256: 'x', installs: [{ dir: 'victim', tools: ['claude-code'] }] },
      '../escape': { version: '0.1.0', sha256: 'x', installs: [{ dir: '.claude/skills', tools: ['claude-code'] }] },
    },
  }));
  const u = run(['update', '--force'], e);
  assert.match(u.err, /ignored lock folder 'victim'/);
  assert.match(u.err, /ignored lock entry '\.\.\/escape'/);
  assert.equal(run(['remove', 'ey-alpha', '--force'], e).code, 0);
  assert.equal(fs.readFileSync(path.join(victim, 'ey-alpha', 'keep.txt'), 'utf8'), 'keep');
  assert.equal(run(['remove', '../victim', '--force'], e).code, 2);
  if (NO_SYMLINKS) return;
  fs.symlinkSync(path.join(victim, 'ey-alpha', 'keep.txt'), path.join(e.cwd, 'AGENTS.md'));
  assert.equal(run(['init', '--yes', '--markers'], e).code, 1);
  assert.equal(fs.readFileSync(path.join(victim, 'ey-alpha', 'keep.txt'), 'utf8'), 'keep');
});

test('project installs refuse to write or delete through a symlinked skills folder', { skip: NO_SYMLINKS }, () => {
  const e = env();
  const elsewhere = tmp('ey-elsewhere-');
  fs.mkdirSync(path.join(elsewhere, 'ey-alpha'));
  fs.writeFileSync(path.join(elsewhere, 'ey-alpha', 'keep.txt'), 'keep');
  fs.mkdirSync(path.join(e.cwd, '.claude'));
  fs.symlinkSync(elsewhere, path.join(e.cwd, '.claude', 'skills'), 'dir');
  const r = run(['add', 'ey-alpha', '--tool', 'claude-code', '--force'], e);
  assert.equal(r.code, 1);
  assert.match(r.err, /symlink; refusing/);
  assert.equal(run(['remove', 'ey-alpha', '--tool', 'claude-code', '--force'], e).code, 1);
  assert.deepEqual(fs.readdirSync(path.join(elsewhere, 'ey-alpha')), ['keep.txt']);
});
