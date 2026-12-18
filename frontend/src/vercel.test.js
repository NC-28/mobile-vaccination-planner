import { readFileSync } from 'node:fs'
import { expect, test } from 'vitest'
import { SCRIPT_URL } from './components/PersonCheck.jsx'
import { OTHERS, WORDS, fileOf } from './pageWords.js'
import { PAGES, PRIVATE_PATHS } from './pages.js'
import { STREETS_URL } from './streets.js'

const VERCEL = JSON.parse(readFileSync('vercel.json', 'utf8'))
// the api that the build for vercel talks to
const API = readFileSync('.env.production', 'utf8').match(/^VITE_API_URL=(.+)$/m)[1].trim()
// whether a rewrite's source takes this address, as vercel reads it: :id is one part of a path
const takes = (source, path) => new RegExp(`^${source.replace(/:\w+/g, '[^/]+').replace('(.*)', '.*')}$`).test(path)
const ID = '6b23369c7f69dfca0b075130'

test('every page has its own file or a rewrite to the app, and no rewrite catches everything', () => {
  const files = [...PAGES, ...OTHERS].map(fileOf)
  expect(new Set(files).size).toBe(files.length)
  expect(files).toContain('index.html')
  expect(files).toContain('404.html')
  expect(files).toContain('app.html')
  expect([VERCEL.cleanUrls, VERCEL.trailingSlash]).toEqual([true, false])
  for (const path of PRIVATE_PATHS) {
    expect(VERCEL.rewrites.filter(({ source }) => takes(source, path.replace(':id', ID))).map(({ destination }) => destination))
      .toEqual([`/${fileOf(OTHERS.find(({ file }) => file === 'app.html')).replace('.html', '')}`])
  }
  expect(VERCEL.rewrites).toHaveLength(PRIVATE_PATHS.length)
  // so that vercel answers these with 404.html
  for (const path of ['/results', '/nothing/here', `/campaigns/${ID}/results/more`, '/map/more']) {
    expect(VERCEL.rewrites.filter(({ source }) => takes(source, path))).toEqual([])
  }
})

test('no two pages have the same title or description', () => {
  const titles = [...PAGES, ...OTHERS].map(({ title }) => title)
  expect(new Set(titles).size).toBe(titles.length)
  const descriptions = PAGES.map(({ path }) => WORDS[path]?.description)
  expect(descriptions.every(Boolean)).toBe(true)
  expect(new Set(descriptions).size).toBe(descriptions.length)
})

test('the policy lets in the streets, cloudflare and the api, and nothing else from outside', () => {
  const [rule] = VERCEL.headers
  expect(rule.source).toBe('/(.*)')
  const policy = rule.headers.find(({ key }) => key === 'Content-Security-Policy').value
  const sources = Object.fromEntries(policy.split(';').map((part) => part.trim().split(/\s+/)).map(([name, ...values]) => [name, values]))
  const origin = (url) => new URL(url.replace(/\{.\}/g, '0')).origin
  expect(sources['default-src']).toEqual(["'none'"])
  expect(sources['img-src']).toEqual(["'self'", 'data:', origin(STREETS_URL)])
  expect(sources['script-src']).toEqual(["'self'", origin(SCRIPT_URL)])
  expect(sources['frame-src']).toEqual([origin(SCRIPT_URL)])
  expect(sources['connect-src']).toEqual(["'self'", origin(API)])
  // and nothing more anywhere
  const allowed = new Set(["'self'", "'none'", 'data:', origin(STREETS_URL), origin(SCRIPT_URL), origin(API)])
  expect(Object.values(sources).flat().filter((value) => !allowed.has(value))).toEqual([])
})
