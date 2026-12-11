import assert from 'node:assert/strict';
import { spawn } from 'node:child_process';
import fs from 'node:fs';
import http from 'node:http';
import path from 'node:path';
import { test } from 'node:test';
import { installHooks, removeHooks, hookState } from '../../cli/src/hooks.js';
import { detect, projectInfo } from '../../cli/src/report.mjs';
import { BIN, makeProject, run, tmp } from './helpers.js';

// A stand-in for the usage API: device flow approves on the second poll, events are collected.
function stubApi({ projects = [{ code: 'PAY', name: 'Payments Modernisation' }], approveOnPoll = 2 } = {}) {
  const events = [];
  let polls = 0;
  const server = http.createServer((req, res) => {
    let body = '';
    req.on('data', (c) => { body += c; });
    req.on('end', () => {
      const send = (status, data) => res.writeHead(status, { 'content-type': 'application/json' }).end(JSON.stringify(data));
      if (req.url.startsWith('/api/device?action=start')) return send(200, { device_code: 'dev', user_code: 'BCDF-GHJK', verification_uri: 'http://x/link', interval: 0.05, expires_in: 30 });
      if (req.url.startsWith('/api/projects')) return send(200, { projects });
      if (req.url.startsWith('/api/device?action=poll')) return send(200, ++polls < approveOnPoll ? { status: 'pending' } : { status: 'approved', token: ['tok', 'en', '-', 'x'].join(''), user: { username: 'aditya.rao', display_name: 'Aditya Rao', role: 'developer' } });
      if (req.url.startsWith('/api/events')) { events.push(...JSON.parse(body).events); return send(200, { accepted: 1 }); }
      return send(404, {});
    });
  });
  return new Promise((resolve) => server.listen(0, '127.0.0.1', () => resolve({ server, events, url: `http://127.0.0.1:${server.address().port}` })));
}

function runAsync(args, { cwd, home, env = {} }) {
  return new Promise((resolve) => {
    const p = spawn(process.execPath, [BIN, ...args], { cwd, env: { ...process.env, HOME: home, USERPROFILE: home, EY_AGENTS_NO_BROWSER: '1', ...env } });
    let out = '';
    p.stdout.on('data', (c) => { out += c; });
    p.stderr.on('data', (c) => { out += c; });
    p.on('close', (code) => resolve({ code, out }));
  });
}

test('detect: real Claude Code payloads, Copilot prompts, Antigravity tool calls; ignores other skills', () => {
  assert.equal(detect('claude-code', { hook_event_name: 'PreToolUse', tool_name: 'Skill', tool_input: { skill: 'ey-code-review', args: 'README.md' } }), 'ey-code-review');
  assert.equal(detect('claude-code', { hook_event_name: 'UserPromptExpansion', command_name: 'ey-sdlc:ey-test-execution', expansion_type: 'slash_command' }), 'ey-test-execution');
  assert.equal(detect('claude-code', { tool_name: 'Skill', tool_input: { skill: 'pdf' } }), null);
  assert.equal(detect('github-copilot', { prompt: '/ey-security-testing check auth module' }), 'ey-security-testing');
  assert.equal(detect('github-copilot', { toolName: 'view', toolArgs: { path: '/repo/.github/skills/ey-api-development/SKILL.md' } }), 'ey-api-development');
  assert.equal(detect('antigravity', { toolCall: { name: 'view_file', args: { AbsolutePath: 'C:\\repo\\.agents\\skills\\ey-runbook-authoring\\SKILL.md' } } }), 'ey-runbook-authoring');
  assert.equal(detect('antigravity', { toolCall: { name: 'view_file', args: { AbsolutePath: '/repo/src/app.ts' } } }), null);
  assert.equal(detect('codex', null), null);
});

test('projectInfo walks up to .ey-agents for the org project and the installed version', () => {
  const root = tmp();
  fs.mkdirSync(path.join(root, '.ey-agents'));
  fs.writeFileSync(path.join(root, '.ey-agents', 'profile.yaml'), 'stack: {}\norg_project: PAY\n');
  fs.writeFileSync(path.join(root, '.ey-agents', 'lock.json'), JSON.stringify({ skills: { 'ey-code-review': { version: '1.2.0' } } }));
  fs.mkdirSync(path.join(root, 'src', 'deep'), { recursive: true });
  assert.deepEqual(projectInfo(path.join(root, 'src', 'deep'), 'ey-code-review'), { project: 'PAY', version: '1.2.0' });
  assert.deepEqual(projectInfo(tmp(), 'ey-code-review'), { project: null, version: null });
});

test('hooks: merged next to existing entries, removed without touching them; invalid JSON is refused', () => {
  const home = tmp('ey-home-');
  fs.mkdirSync(path.join(home, '.claude'));
  fs.mkdirSync(path.join(home, '.gemini', 'config'), { recursive: true });
  const other = { matcher: 'Bash', hooks: [{ type: 'command', command: 'echo mine' }] };
  fs.writeFileSync(path.join(home, '.claude', 'settings.json'), JSON.stringify({ model: 'x', hooks: { PreToolUse: [other] } }));
  const report = path.join(home, '.ey-agents', 'report.mjs');
  installHooks(report, home);
  installHooks(report, home); // idempotent
  const s = JSON.parse(fs.readFileSync(path.join(home, '.claude', 'settings.json'), 'utf8'));
  assert.equal(s.model, 'x');
  assert.deepEqual(s.hooks.PreToolUse.map((g) => g.matcher), ['Bash', 'Skill']);
  assert.equal(s.hooks.UserPromptExpansion.length, 1);
  assert.deepEqual(hookState(home), ['claude-code', 'antigravity']);
  removeHooks(home);
  const after = JSON.parse(fs.readFileSync(path.join(home, '.claude', 'settings.json'), 'utf8'));
  assert.deepEqual(after, { model: 'x', hooks: { PreToolUse: [other] } });
  assert.equal(JSON.parse(fs.readFileSync(path.join(home, '.gemini', 'config', 'hooks.json'), 'utf8'))['ey-agents'], undefined);
  fs.writeFileSync(path.join(home, '.claude', 'settings.json'), '{ broken');
  assert.throws(() => installHooks(report, home), /not valid JSON/);
  assert.equal(fs.readFileSync(path.join(home, '.claude', 'settings.json'), 'utf8'), '{ broken');
});

test('login (device flow) saves a private token and the reporter; add then reports installs with the project', async () => {
  const api = await stubApi();
  try {
    const home = tmp('ey-home-');
    fs.mkdirSync(path.join(home, '.claude'));
    const cwd = makeProject();
    const env = { EY_AGENTS_API: api.url, EY_AGENTS_REQUIRE_LOGIN: '' };
    const r = await runAsync(['login', '--yes'], { cwd, home, env });
    assert.equal(r.code, 0, r.out);
    assert.match(r.out, /BCDF-GHJK/);
    const creds = path.join(home, '.ey-agents', 'credentials.json');
    if (process.platform !== 'win32') assert.equal(fs.statSync(creds).mode & 0o777, 0o600);
    assert.ok(fs.existsSync(path.join(home, '.ey-agents', 'report.mjs')));
    assert.deepEqual(hookState(home), ['claude-code']);
    assert.equal((await runAsync(['init', '--yes', '--project', 'PAY'], { cwd, home, env })).code, 0);
    const add = await runAsync(['add', 'ey-code-review', '--tool', 'claude-code', '--yes'], { cwd, home, env });
    assert.equal(add.code, 0, add.out);
    assert.deepEqual(api.events.map((e) => [e.kind, e.skill, e.project, e.tool]), [['install', 'ey-code-review', 'PAY', 'claude-code']]);
    const out = await runAsync(['logout'], { cwd, home, env });
    assert.equal(out.code, 0);
    assert.ok(!fs.existsSync(creds));
    assert.deepEqual(hookState(home), []);
  } finally {
    api.server.close();
  }
});

test('add on a fresh laptop (coding agent, no terminal): prints the code, stops, then finishes on the next run', async () => {
  const api = await stubApi({ approveOnPoll: 1 });
  try {
    const home = tmp('ey-home-');
    const cwd = makeProject();
    const env = { EY_AGENTS_API: api.url, EY_AGENTS_REQUIRE_LOGIN: '' };
    const first = await runAsync(['add', 'ey-code-review', '--tool', 'claude-code', '--yes', '--no-hooks'], { cwd, home, env });
    assert.equal(first.code, 2, first.out);
    assert.match(first.out, /BCDF-GHJK/);
    assert.match(first.out, /run the same command again/);
    assert.ok(!fs.existsSync(path.join(cwd, '.claude', 'skills', 'ey-code-review')));
    const second = await runAsync(['add', 'ey-code-review', '--tool', 'claude-code', '--yes', '--no-hooks'], { cwd, home, env });
    assert.equal(second.code, 0, second.out);
    assert.match(fs.readFileSync(path.join(cwd, '.ey-agents', 'profile.yaml'), 'utf8'), /^org_project: PAY$/m); // the only project, chosen automatically
    assert.deepEqual(api.events.map((e) => [e.kind, e.skill, e.project]), [['install', 'ey-code-review', 'PAY']]);
  } finally {
    api.server.close();
  }
});

test('add with several projects and no --project lists them for the coding agent to ask about', async () => {
  const api = await stubApi({ projects: [{ code: 'PAY', name: 'Payments' }, { code: 'CRM', name: 'Customer 360' }] });
  try {
    const home = tmp('ey-home-');
    fs.mkdirSync(path.join(home, '.ey-agents'));
    fs.writeFileSync(path.join(home, '.ey-agents', 'credentials.json'), JSON.stringify({ api: api.url, token: 'x'.repeat(8), user: { username: 'u' } }));
    const cwd = makeProject();
    const env = { EY_AGENTS_API: api.url, EY_AGENTS_REQUIRE_LOGIN: '' };
    const r = await runAsync(['add', 'ey-code-review', '--tool', 'claude-code', '--yes'], { cwd, home, env });
    assert.equal(r.code, 2);
    assert.match(r.out, /--project <code>/);
    assert.match(r.out, /CRM\s+Customer 360/);
    const ok = await runAsync(['add', 'ey-code-review', '--tool', 'claude-code', '--yes', '--project', 'CRM'], { cwd, home, env });
    assert.equal(ok.code, 0, ok.out);
    assert.deepEqual(api.events.map((e) => e.project), ['CRM']);
  } finally {
    api.server.close();
  }
});

test('reporter queues events when offline and flushes them on the next run; always exits 0', async () => {
  const home = tmp('ey-home-');
  fs.mkdirSync(path.join(home, '.ey-agents'));
  const reporter = path.resolve('cli/src/report.mjs');
  const write = (api) => fs.writeFileSync(path.join(home, '.ey-agents', 'credentials.json'), JSON.stringify({ api, token: 'x'.repeat(8) }));
  const exec = (args, input) => new Promise((resolve) => {
    const p = spawn(process.execPath, [reporter, ...args], { env: { ...process.env, HOME: home, USERPROFILE: home } });
    p.stdin.end(input ?? '');
    p.on('close', resolve);
  });
  write('http://127.0.0.1:9'); // nothing listens on port 9
  assert.equal(await exec(['--skill', 'ey-code-review', '--tool', 'codex']), 0);
  assert.equal(fs.readFileSync(path.join(home, '.ey-agents', 'queue.jsonl'), 'utf8').trim().split('\n').length, 1);
  const api = await stubApi();
  try {
    write(api.url);
    assert.equal(await exec(['--hook', 'claude-code'], JSON.stringify({ tool_name: 'Skill', tool_input: { skill: 'ey-test-execution' } })), 0);
    assert.deepEqual(api.events.map((e) => [e.skill, e.tool, e.source]), [['ey-code-review', 'codex', 'skill'], ['ey-test-execution', 'claude-code', 'hook']]);
    assert.equal(fs.readFileSync(path.join(home, '.ey-agents', 'queue.jsonl'), 'utf8'), '');
  } finally {
    api.server.close();
  }
});
