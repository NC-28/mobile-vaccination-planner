import { readFileSync } from 'node:fs'
import react from '@vitejs/plugin-react'
import { defineConfig, loadEnv } from 'vite'
import { WORDS } from './src/pageWords.js'
import { OTHERS, PAGES as ONLY_PAGES, SITE_NAME, SITE_URL, fileOf } from './src/pages.js'

// the live api, as the policy in vercel.json names it
const LIVE_API = 'https://vaccination-planner-api.vercel.app'
const VERCEL = JSON.parse(readFileSync(new URL('./vercel.json', import.meta.url), 'utf8'))

// each public page with its description, and the heading and lead of those that are loaded later
const PAGES = ONLY_PAGES.map((page) => ({ ...page, ...WORDS[page.path] }))

const html = (text) => text.replace(/[&<>"]/g, (sign) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' })[sign])

// a page's file: its title, its description, what search engines and shared links read, and the words that are there
// before the script, where the app puts them. a page is one of PAGES or OTHERS
function pageHtml(base, { path, kind, title, description, heading, lead, hidden }, links) {
  const full = path === '/' || title === SITE_NAME ? title : `${title} | ${SITE_NAME}`
  const url = path && SITE_URL + path
  const head = [
    `<title>${html(full)}</title>`,
    description && `<meta name="description" content="${html(description)}" />`,
    !path || hidden ? '<meta name="robots" content="noindex" />' : `<link rel="canonical" href="${url}" />`,
    ...(url ? Object.entries({ title: full, description, url, type: 'website', image: `${SITE_URL}/preview.png` })
      .map(([name, text]) => `<meta property="og:${name}" content="${html(text)}" />`) : []),
    url && '<meta name="twitter:card" content="summary_large_image" />',
    ...links,
  ]
  const words = [`<p class="site-name">${SITE_NAME}</p>`, heading && `<h1>${html(heading)}</h1>`, lead && `<p class="lead">${html(lead)}</p>`]
  return base
    .replace(/<title>.*<\/title>/, () => head.filter(Boolean).join('\n    '))
    .replace('<div id="root"></div>', () => (
      `<div id="root"><div class="first-words" data-kind="${kind}">${words.filter(Boolean).join('')}</div></div>\n    <noscript>This app needs JavaScript.</noscript>`))
}

// the addresses that search engines may list: the public pages without log in and sign up
const listed = PAGES.filter(({ hidden }) => !hidden)
const sitemap = `<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
${listed.map(({ path }) => `  <url><loc>${SITE_URL}${path}</loc></url>`).join('\n')}
</urlset>
`
const robots = `User-agent: *
Allow: /

Sitemap: ${SITE_URL}/sitemap.xml
`

// one file for each public page, app.html for the private ones, 404.html for every other address, and the files for
// search engines
function pageFiles() {
  return {
    name: 'page-files',
    apply: 'build',
    enforce: 'post',
    generateBundle: {
      order: 'post',
      handler(_, bundle) {
        const index = bundle['index.html']
        const base = String(index.source)
        const font = Object.keys(bundle).find((name) => /public-sans-latin-wght-normal.*\.woff2$/.test(name))
        const map = Object.values(bundle).find((part) => part.type === 'chunk' && part.name === 'CountyMap')
        // the map's chunk and what it imports, like leaflet, but not what every page loads anyway
        const forMap = map ? [map.fileName, ...map.imports].filter((file) => !base.includes(file)) : []
        for (const page of [...PAGES, ...OTHERS]) {
          const source = pageHtml(base, page, [
            font && `<link rel="preload" as="font" type="font/woff2" crossorigin href="/${font}" />`,
            ...(page.path === '/map' ? forMap.map((file) => `<link rel="modulepreload" crossorigin href="/${file}" />`) : [])])
          if (page.path === '/') index.source = source
          else this.emitFile({ type: 'asset', fileName: fileOf(page), source })
        }
        this.emitFile({ type: 'asset', fileName: 'sitemap.xml', source: sitemap })
        this.emitFile({ type: 'asset', fileName: 'robots.txt', source: robots })
      },
    },
  }
}

// the headers of vercel.json, with the api of this mode in place of the live one, so vite preview tries them too
function headers(api) {
  return Object.fromEntries(VERCEL.headers.flatMap((rule) => rule.headers)
    .map(({ key, value }) => [key, value.replaceAll(LIVE_API, new URL(api).origin)]))
}

// https://vite.dev/config/
export default defineConfig(({ mode }) => ({
  plugins: [react(), pageFiles()],
  preview: { headers: headers(loadEnv(mode, process.cwd()).VITE_API_URL) },
  test: {
    // fake browser so components can render in tests
    environment: 'jsdom',
    setupFiles: './src/testdata/setup.js',
    // lets testing library clean up the page after each test
    globals: true,
    // ms, for slow computers
    testTimeout: 30000,
    // west of utc, where a date can be read as the day before. ci runs in utc,
    // where that mistake wouldn't show
    env: { TZ: 'America/New_York' },
  },
}))
