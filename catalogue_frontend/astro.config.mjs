import { defineConfig } from 'astro/config';

// SITE_URL / SITE_BASE are set by pages.yml (e.g. https://org.github.io and /ey-sdlc-agents/).
// On Vercel, the production domain is used automatically unless SITE_URL is set.
const vercel = process.env.VERCEL_PROJECT_PRODUCTION_URL;
export default defineConfig({
  site: process.env.SITE_URL || (vercel ? `https://${vercel}` : undefined),
  base: process.env.SITE_BASE || '/',
  trailingSlash: 'ignore',
  build: { format: 'directory', inlineStylesheets: 'always' },
});
