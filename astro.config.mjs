// @ts-check
import { defineConfig } from 'astro/config';

// TODO: set `site` to the real domain once it is bought, for example
// `site: 'https://tabstudio.lk'`. Until then the page leaves out its canonical
// and Open Graph URLs rather than pointing them at a placeholder domain.
export default defineConfig({
  build: {
    // It is a one-page site, so its CSS goes straight into the page instead of
    // separate files the browser would have to fetch before it can draw anything.
    inlineStylesheets: 'always',
  },
});
