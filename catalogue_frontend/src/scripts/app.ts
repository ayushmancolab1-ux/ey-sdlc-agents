// The only client script: copy buttons for commands and agent instructions.
const live = () => document.getElementById('live');

// Local builds have no SITE_URL, so absolute download links in agent instructions use this page's origin.
document.querySelectorAll('pre.cmd code').forEach((c) => {
  if (c.textContent?.includes('{ORIGIN}')) c.textContent = c.textContent.replaceAll('{ORIGIN}', location.origin);
});

document.addEventListener('click', async (e) => {
  const btn = (e.target as HTMLElement).closest<HTMLElement>('[data-copy]');
  if (!btn) return;
  const text = btn.parentElement?.querySelector('code')?.textContent ?? '';
  try {
    await navigator.clipboard.writeText(text);
    btn.classList.add('copied');
    setTimeout(() => btn.classList.remove('copied'), 1500);
    if (live()) live()!.textContent = 'Copied to clipboard';
  } catch {
    if (live()) live()!.textContent = 'Copy failed; select the text and copy it manually';
  }
});

// Back arrow: return to the previous page if it was on this site, otherwise follow the link (home).
document.addEventListener('click', (e) => {
  const back = (e.target as HTMLElement).closest<HTMLAnchorElement>('[data-back]');
  if (!back || e.metaKey || e.ctrlKey || e.shiftKey || e.button !== 0) return;
  let sameSite = false;
  try {
    sameSite = document.referrer !== '' && new URL(document.referrer).origin === location.origin;
  } catch { /* no referrer */ }
  if (sameSite && history.length > 1) {
    e.preventDefault();
    history.back();
  }
});
