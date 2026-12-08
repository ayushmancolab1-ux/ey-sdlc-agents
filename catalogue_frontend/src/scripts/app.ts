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
