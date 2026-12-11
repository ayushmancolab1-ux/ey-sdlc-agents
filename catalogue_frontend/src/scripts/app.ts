// Site-wide script: copy buttons, back arrow, pager, dock, and the signed-in state in the header.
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

// Carousel paging: show `per` cards of the preceding grid at a time.
document.querySelectorAll<HTMLElement>('[data-pager]').forEach((nav) => {
  const grid = nav.previousElementSibling as HTMLElement;
  const cards = [...grid.children] as HTMLElement[];
  const per = Number(nav.dataset.pager);
  const pages = Math.ceil(cards.length / per);
  const dots = [...nav.querySelectorAll<HTMLButtonElement>('[data-page]')];
  const [prev, next] = [...nav.querySelectorAll<HTMLButtonElement>('[data-page-step]')];
  let page = 0;
  const show = (p: number, scroll = false) => {
    page = Math.max(0, Math.min(pages - 1, p));
    cards.forEach((c, i) => { c.hidden = Math.floor(i / per) !== page; });
    dots.forEach((d, i) => d.setAttribute('aria-current', String(i === page)));
    prev.disabled = page === 0;
    next.disabled = page === pages - 1;
    grid.classList.remove('page-in'); void grid.offsetWidth; grid.classList.add('page-in');
    if (scroll && grid.getBoundingClientRect().top < 0) grid.scrollIntoView({ block: 'start' });
  };
  nav.addEventListener('click', (e) => {
    const b = (e.target as HTMLElement).closest<HTMLButtonElement>('button');
    if (!b) return;
    show(b.dataset.page !== undefined ? Number(b.dataset.page) : page + Number(b.dataset.pageStep), true);
  });
  nav.hidden = false;
  show(0);
});

// Dock: icons grow from 40px to 60px as the pointer nears them (within 100px), like a macOS dock.
if (!matchMedia('(prefers-reduced-motion: reduce)').matches && matchMedia('(hover: hover)').matches) {
  const [BASE, MAG, DIST] = [40, 60, 100];
  document.querySelectorAll<HTMLElement>('.circles').forEach((dock) => {
    const icons = [...dock.querySelectorAll<HTMLElement>('.circle')];
    let frame = 0;
    dock.addEventListener('mousemove', (e) => {
      cancelAnimationFrame(frame);
      frame = requestAnimationFrame(() => icons.forEach((icon) => {
        const r = icon.getBoundingClientRect();
        const d = Math.abs(e.clientX - (r.left + r.width / 2));
        icon.style.setProperty('--s', `${d >= DIST ? BASE : BASE + (MAG - BASE) * (1 - d / DIST)}px`);
      }));
    });
    dock.addEventListener('mouseleave', () => {
      cancelAnimationFrame(frame);
      icons.forEach((icon) => icon.style.removeProperty('--s'));
    });
  });
}

// Header: show Dashboard and the person's name when signed in. Hosts without the API keep "Sign in".
void (async () => {
  const signin = document.getElementById('nav-signin');
  if (!signin) return;
  try {
    const r = await fetch(`${document.documentElement.dataset.base ?? '/'}api/auth?action=me`, { credentials: 'same-origin' });
    const user = r.ok ? (await r.json()).user : null;
    if (!user) return;
    signin.hidden = true;
    const account = document.getElementById('nav-account')!;
    account.textContent = user.display_name;
    account.hidden = false;
    document.getElementById('nav-dashboard')!.hidden = !user.personas.length;
  } catch { /* static host */ }
})();
