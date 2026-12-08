// Small markdown renderer for SKILL.md section text from the registry (our own content).
// Escapes all HTML first; supports paragraphs, nested lists, fenced code, tables, **bold**, *em*, `code`, links.
// shortcut: no blockquotes, images or HTML passthrough; switch to a full markdown library if sections need them.
const esc = (s) => s.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');

export function inline(text, link = (h) => h) {
  const codes = [];
  let s = esc(text).replace(/`([^`]+)`/g, (_, c) => `\u0000${codes.push(c) - 1}\u0000`);
  s = s
    .replace(/\[([^\]]+)\]\(([^)\s]+)\)/g, (_, t, h) => {
      const href = link(h.replace(/&amp;/g, '&'));
      return /^(https?:|\/|#|\.)/.test(href) || !/^[a-z]+:/i.test(href) ? `<a href="${esc(href)}">${t}</a>` : t;
    })
    .replace(/\*\*([^*]+)\*\*/g, '<strong>$1</strong>')
    .replace(/(^|[^*\w])\*([^*\s][^*]*)\*/g, '$1<em>$2</em>');
  return s.replace(/\u0000(\d+)\u0000/g, (_, i) => `<code>${codes[i]}</code>`);
}

export function render(md, link) {
  const lines = String(md ?? '').replace(/\r\n/g, '\n').split('\n');
  const out = [];
  let i = 0;
  const listAt = (indent) => {
    const ordered = /^\s*\d+\.\s/.test(lines[i]);
    const html = [ordered ? '<ol>' : '<ul>'];
    while (i < lines.length) {
      const m = lines[i].match(/^(\s*)([-*]|\d+\.)\s+(.*)$/);
      if (!m || m[1].length < indent) break;
      if (m[1].length > indent) {
        html.push(listAt(m[1].length));
        continue;
      }
      let item = m[3];
      i++;
      while (i < lines.length && lines[i].trim() && !/^\s*([-*]|\d+\.)\s/.test(lines[i]) && /^\s+/.test(lines[i])) item += ` ${lines[i++].trim()}`;
      html.push(`<li>${inline(item, link)}`);
      if (i < lines.length && /^(\s*)([-*]|\d+\.)\s/.test(lines[i]) && lines[i].match(/^\s*/)[0].length > indent) html.push(listAt(lines[i].match(/^\s*/)[0].length));
      html.push('</li>');
      while (i < lines.length && !lines[i].trim() && /^\s*([-*]|\d+\.)\s/.test(lines[i + 1] ?? '') && (lines[i + 1].match(/^\s*/)[0].length >= indent)) i++;
    }
    html.push(ordered ? '</ol>' : '</ul>');
    return html.join('');
  };
  while (i < lines.length) {
    const line = lines[i];
    if (!line.trim()) { i++; continue; }
    const fence = line.match(/^\s*```(\w*)/);
    if (fence) {
      const body = [];
      i++;
      while (i < lines.length && !/^\s*```/.test(lines[i])) body.push(lines[i++]);
      i++;
      out.push(`<pre><code>${esc(body.join('\n'))}</code></pre>`);
    } else if (/^\s*([-*]|\d+\.)\s/.test(line)) {
      out.push(listAt(line.match(/^\s*/)[0].length));
    } else if (/^\s*\|/.test(line) && /^\s*\|?\s*:?-{2,}/.test(lines[i + 1] ?? '')) {
      const cells = (l) => l.trim().replace(/^\||\|$/g, '').split('|').map((c) => inline(c.trim(), link));
      const head = cells(line);
      i += 2;
      const rows = [];
      while (i < lines.length && /^\s*\|/.test(lines[i])) rows.push(cells(lines[i++]));
      out.push(`<table class="simple"><thead><tr>${head.map((c) => `<th>${c}</th>`).join('')}</tr></thead><tbody>${rows.map((r) => `<tr>${r.map((c) => `<td>${c}</td>`).join('')}</tr>`).join('')}</tbody></table>`);
    } else if (/^#{1,6}\s/.test(line)) {
      out.push(`<h3>${inline(line.replace(/^#+\s*/, ''), link)}</h3>`);
      i++;
    } else {
      const para = [];
      while (i < lines.length && lines[i].trim() && !/^\s*([-*]|\d+\.)\s|^\s*```|^\s*\||^#{1,6}\s/.test(lines[i])) para.push(lines[i++].trim());
      out.push(`<p>${inline(para.join(' '), link)}</p>`);
    }
  }
  return out.join('\n');
}
