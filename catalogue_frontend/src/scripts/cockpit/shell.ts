import { $, h, me } from './ui';

// Shared start for every persona page: sign-in check, persona tabs, tool labels.
export async function start(persona: string) {
  const data = await me();
  if (!data) return null;
  const allowed: string[] = data.user.personas;
  document.querySelectorAll<HTMLAnchorElement>('[data-persona]').forEach((a) => {
    a.hidden = !allowed.includes(a.dataset.persona!);
    if (a.dataset.persona === persona) a.setAttribute('aria-current', 'page');
  });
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
