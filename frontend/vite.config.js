import { existsSync, readFileSync } from 'node:fs'
import { join, resolve } from 'node:path'
import react from '@vitejs/plugin-react'
import { defineConfig, loadEnv } from 'vite'
import { FORM_PATH } from './src/api/paths.js'
import { LOGO } from './src/logo.js'
import { OTHERS, WORDS, fileOf } from './src/pageWords.js'
import { PAGES as ONLY_PAGES, PRIVATE_PATHS, SITE_NAME, SITE_URL } from './src/pages.js'

const VERCEL = JSON.parse(readFileSync(new URL('./vercel.json', import.meta.url), 'utf8'))

// each public page with the words of its own file
const PAGES = ONLY_PAGES.map((page) => ({ ...page, ...WORDS[page.path] }))

const html = (text) => text.replace(/[&<>"]/g, (sign) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' })[sign])

// the logo as Logo.jsx draws it: whole, and the name alone for a phone
const outlines = `<path class="ink" fill-rule="evenodd" d="${LOGO.ink}"/><path class="road" d="${LOGO.road}"/>`
  + `<path class="clinic" fill-rule="evenodd" d="${LOGO.clinic}"/>`
const logoSvg = (kind, height, more = '') => (
  `<svg class="${kind}" viewBox="0 0 ${LOGO.width} ${height}" aria-hidden="true">${outlines}${more}</svg>`)
const LOGO_HTML = '<span class="logo">'
  + logoSvg('full', LOGO.height, `<path class="line" fill-rule="evenodd" d="${LOGO.line}"/>`)
  + `${logoSvg('name', LOGO.nameHeight)}<span class="unseen">${SITE_NAME}</span></span>`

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
  const words = [`<p class="site-name">${LOGO_HTML}</p>`, heading && `<h1>${html(heading)}</h1>`, lead && `<p class="lead">${html(lead)}</p>`]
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
// search engines. api is the api's address: every page asks it for the campaign form at once, so the form comes while
// the script is still loading
function pageFiles(api) {
  return {
    name: 'page-files',
    apply: 'build',
    enforce: 'post',
    generateBundle: {
      order: 'post',
      handler(_, bundle) {
        const index = bundle['index.html']
        const base = String(index.source)
        if (!base.includes('<div id="root"></div>')) this.error('index.html has no empty #root for the first words')
        const font = Object.keys(bundle).find((name) => /public-sans-latin-wght-normal.*\.woff2$/.test(name))
        if (!font) this.error('Public Sans is missing, so no file can preload it')
        // a page's own chunk and what it imports, like leaflet for the map, but not what every page loads anyway
        const early = (name) => {
          const chunk = Object.values(bundle).find((part) => part.type === 'chunk' && part.name === name)
          if (!chunk) this.error(`the chunk ${name} is missing, so its page can't load it early`)
          return [chunk.fileName, ...chunk.imports].filter((file) => !base.includes(file))
        }
        for (const page of [...PAGES, ...OTHERS]) {
          const source = pageHtml(base, page, [
            `<link rel="preload" as="fetch" href="${api}${FORM_PATH}" crossorigin />`,
            `<link rel="preload" as="font" type="font/woff2" crossorigin href="/${font}" />`,
            ...(page.chunk ? early(page.chunk).map((file) => `<link rel="modulepreload" crossorigin href="/${file}" />`) : [])])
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
function headers(api, live) {
  return Object.fromEntries(VERCEL.headers.flatMap((rule) => rule.headers)
    .map(({ key, value }) => [key, value.replaceAll(new URL(live).origin, new URL(api).origin)]))
}

// vite preview answers like vercel does: the private pages with app.html, and an address without a file with 404.html
// and the status 404, with the same headers. elsewhere it would give every unknown address the home page's file
function likeVercel(sent) {
  let dir
  const takes = (source, path) => new RegExp(`^${source.replace(/:\w+/g, '[^/]+')}$`).test(path)
  return {
    name: 'like-vercel',
    apply: (_, { isPreview }) => Boolean(isPreview),
    configResolved(config) {
      dir = resolve(config.root, config.build.outDir)
    },
    configurePreviewServer(server) {
      server.middlewares.use((req, res, next) => {
        const { pathname } = new URL(req.url, 'http://localhost')
        if (PRIVATE_PATHS.some((path) => takes(path, pathname))) {
          req.url = '/app.html'
        } else if (pathname !== '/' && !existsSync(join(dir, pathname)) && !existsSync(join(dir, `${pathname}.html`))) {
          res.statusCode = 404
          for (const [key, value] of Object.entries(sent)) res.setHeader(key, value)
          res.setHeader('Content-Type', 'text/html')
          res.end(readFileSync(join(dir, '404.html')))
          return
        }
        next()
      })
    },
  }
}

// https://vite.dev/config/
export default defineConfig(({ mode }) => {
  const api = loadEnv(mode, process.cwd()).VITE_API_URL
  // the live api, which the policy in vercel.json names
  const live = loadEnv('production', process.cwd()).VITE_API_URL
  const sent = headers(api, live)
  return {
    plugins: [react(), pageFiles(api), likeVercel(sent)],
    preview: { headers: sent },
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
  }
})
