import assert from 'node:assert/strict';
import { test } from 'node:test';
import { render, inline } from '../../catalogue_frontend/src/lib/md.js';

test('inline formatting escapes HTML and keeps code literal', () => {
  assert.equal(inline('**a** *b* `<x>` <script>'), '<strong>a</strong> <em>b</em> <code>&lt;x&gt;</code> &lt;script&gt;');
  assert.equal(inline('`**not bold**`'), '<code>**not bold**</code>');
  assert.equal(inline('[r](references/a.md)', (h) => `https://x/${h}`), '<a href="https://x/references/a.md">r</a>');
  assert.doesNotMatch(inline('[bad](javascript:alert)'), /href/);
});

test('blocks: lists, nesting, code, tables, paragraphs', () => {
  const html = render('Intro line\ncontinues.\n\n1. One\n   - sub a\n   - sub b\n2. Two\n\n```bash\necho <hi>\n```\n\n| A | B |\n|---|---|\n| 1 | `2` |');
  assert.match(html, /^<p>Intro line continues\.<\/p>/);
  assert.match(html, /<ol><li>One<ul><li>sub a<\/li><li>sub b<\/li><\/ul><\/li><li>Two<\/li><\/ol>/);
  assert.match(html, /<pre><code>echo &lt;hi&gt;<\/code><\/pre>/);
  assert.match(html, /<td><code>2<\/code><\/td>/);
  assert.equal(render(''), '');
});
