import { vi } from 'vitest'
import { API_URL } from '../api/client.js'

// an answer with this status, as json
export function answer(status, body) {
  return new Response(JSON.stringify(body), { status })
}

// swap in a fetch that gives these answers: 'GET /path' -> the json it gives,
// or a function that returns a Response. undo with vi.unstubAllGlobals()
export function fakeApi(answers) {
  const fetchMock = vi.fn(async (url, { method }) => {
    const request = `${method} ${url.replace(API_URL, '')}`
    const found = answers[request]
    if (found === undefined) {
      return answer(404, { message: `no fake answer for ${request}` })
    }
    return typeof found === 'function' ? found() : answer(200, found)
  })
  vi.stubGlobal('fetch', fetchMock)
  return fetchMock
}
