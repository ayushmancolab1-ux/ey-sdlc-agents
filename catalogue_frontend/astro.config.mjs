import { defineConfig } from 'astro/config';

// SITE_URL / SITE_BASE are set by pages.yml (e.g. https://org.github.io and /ey-sdlc-agents/).
export default defineConfig({
  site: process.env.SITE_URL || undefined,
  base: process.env.SITE_BASE || '/',
  trailingSlash: 'ignore',
  build: { format: 'directory', inlineStylesheets: 'always' },
  // The CLI's pure modules (tool map, dedupe, README template) are shared with the site.
  vite: { server: { fs: { allow: ['..'] } } },
});
