import { $, h, me } from './ui';

// Shared start for every persona page: sign-in check, persona tabs, tool labels.
export async function start(persona: string) {
  const data = await me();
  if (!data) return null;
  const allowed: string[] = data.user.personas;
  document.querySelectorAll<HTMLAnchorElement>('[data-persona]').forEach((a) => {
    a.hidden = !allowed.includes(a.dataset.persona!);
  });
  personaMenu(allowed.length > 1);
  $('who').textContent = `${data.user.display_name} · ${data.user.title ?? data.user.role}`;
  const body = $('cockpit-body');
  if (!allowed.includes(persona)) {
    body.replaceChildren(h('p', 'empty-note', allowed.length
      ? 'This view is not part of your role. Use the tabs above.'
      : 'Dashboards are for IT, project managers and project leads. Your laptops and projects are on your Account page.'));
    return null;
  }
  const tools: Record<string, string> = JSON.parse($('tool-labels').textContent!);
  return { user: data.user, projects: data.projects, tools, body };
}

export function fail(body: HTMLElement, status: number, msg?: string) {
  body.replaceChildren(h('p', 'empty-note', status === 503 ? 'Usage data is not available yet: the database is not connected.' : msg ?? `Could not load usage data (${status}).`));
}

// "View as" dropdown. Opens from its trigger; keyboard opening skips the animation (it is used repeatedly).
function personaMenu(enabled: boolean) {
  const trigger = $('persona-trigger') as HTMLButtonElement;
  const menu = $('persona-menu');
  if (!enabled) {
    trigger.classList.add('static');
    trigger.removeAttribute('aria-haspopup');
    trigger.removeAttribute('aria-expanded');
    trigger.tabIndex = -1;
    return;
  }
  const items = () => [...menu.querySelectorAll<HTMLAnchorElement>('[data-persona]:not([hidden])')];
  const setOpen = (open: boolean, instant = false) => {
    menu.toggleAttribute('data-instant', instant);
    menu.dataset.open = String(open);
    trigger.setAttribute('aria-expanded', String(open));
  };
  const focusItem = (i: number) => { const list = items(); list[(i + list.length) % list.length]?.focus(); };
  trigger.addEventListener('click', (e) => {
    const open = menu.dataset.open !== 'true';
    const keyboard = (e as MouseEvent).detail === 0;
    setOpen(open, keyboard);
    if (open && keyboard) focusItem(Math.max(0, items().findIndex((a) => a.getAttribute('aria-current') === 'page')));
  });
  trigger.addEventListener('keydown', (e) => {
    if (e.key === 'ArrowDown' || e.key === 'ArrowUp') {
      e.preventDefault();
      setOpen(true, true);
      focusItem(e.key === 'ArrowDown' ? 0 : -1);
    }
  });
  menu.addEventListener('keydown', (e) => {
    const list = items();
    const i = list.indexOf(document.activeElement as HTMLAnchorElement);
    if (e.key === 'ArrowDown') { e.preventDefault(); focusItem(i + 1); }
    else if (e.key === 'ArrowUp') { e.preventDefault(); focusItem(i - 1); }
    else if (e.key === 'Home') { e.preventDefault(); focusItem(0); }
    else if (e.key === 'End') { e.preventDefault(); focusItem(-1); }
    else if (e.key === 'Escape') { e.preventDefault(); setOpen(false, true); trigger.focus(); }
    else if (e.key === 'Tab') setOpen(false, true);
  });
  document.addEventListener('pointerdown', (e) => {
    if (menu.dataset.open === 'true' && !$('persona').contains(e.target as Node)) setOpen(false);
  });
}
