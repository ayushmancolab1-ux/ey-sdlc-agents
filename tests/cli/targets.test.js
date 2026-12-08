import assert from 'node:assert/strict';
import { test } from 'node:test';
import { plan, invocation, normaliseTool } from '../../cli/src/targets.js';
import { REAL_CATALOG as C } from './helpers.js';

const dirs = (ids, opts) => plan(C, ids, opts).dirs.map((d) => d.dir);

test('project paths per tool', () => {
  assert.deepEqual(dirs(['claude-code']), ['.claude/skills']);
  assert.deepEqual(dirs(['github-copilot']), ['.github/skills']);
  assert.deepEqual(dirs(['codex']), ['.agents/skills']);
  assert.deepEqual(dirs(['antigravity']), ['.agents/skills']);
  assert.deepEqual(dirs(['agentforce-vibes']), ['.vibes/skills']);
});

test('dedupe rule (planning/01 §7.1)', () => {
  assert.deepEqual(dirs(['claude-code', 'github-copilot']), ['.claude/skills']);
  assert.deepEqual(dirs(['github-copilot', 'claude-code']), ['.claude/skills']);
  assert.deepEqual(dirs(['codex', 'antigravity']), ['.agents/skills']);
  assert.deepEqual(dirs(['codex', 'antigravity', 'github-copilot']), ['.agents/skills']);
  assert.deepEqual(dirs(['claude-code', 'github-copilot', 'codex']), ['.claude/skills', '.agents/skills']);
  assert.deepEqual(dirs(['claude-code', 'agentforce-vibes']), ['.claude/skills', '.vibes/skills']);
  assert.deepEqual(dirs(['claude-code', 'github-copilot'], { layout: 'per-tool' }), ['.claude/skills', '.github/skills']);
  assert.deepEqual(dirs(['codex', 'antigravity'], { layout: 'per-tool' }), ['.agents/skills']);
  const p = plan(C, ['claude-code', 'github-copilot']);
  assert.deepEqual(p.dirs[0].tools, ['claude-code', 'github-copilot']);
  assert.match(p.notes[0], /GitHub Copilot reads \.claude\/skills/);
});

test('global scope paths and dedupe', () => {
  assert.deepEqual(dirs(['claude-code'], { global: true }), ['~/.claude/skills']);
  assert.deepEqual(dirs(['github-copilot'], { global: true }), ['~/.copilot/skills']);
  assert.deepEqual(dirs(['codex'], { global: true }), ['~/.agents/skills']);
  assert.deepEqual(dirs(['antigravity'], { global: true }), ['~/.gemini/config/skills']);
  assert.deepEqual(dirs(['github-copilot', 'codex'], { global: true }), ['~/.agents/skills']);
  assert.deepEqual(dirs(['claude-code', 'github-copilot'], { global: true }), ['~/.claude/skills', '~/.copilot/skills']);
  const v = plan(C, ['agentforce-vibes'], { global: true });
  assert.deepEqual(v.dirs, []);
  assert.equal(v.skipped[0].tool, 'agentforce-vibes');
});

test('aliases, unknown tools and invocation text', () => {
  assert.equal(normaliseTool('copilot'), 'github-copilot');
  assert.deepEqual(dirs(['claude', 'copilot']), ['.claude/skills']);
  assert.throws(() => plan(C, ['cursor']), /unknown tool 'cursor'/);
  assert.equal(invocation(C.tools.find((t) => t.id === 'codex'), 'ey-code-review'), '$ey-code-review');
  assert.match(invocation(C.tools.find((t) => t.id === 'antigravity'), 'x'), /ask naturally/);
});
