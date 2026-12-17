// where to go after logging in, from ?next= in the address. only a page of this site: anyone can send
// someone a link to the login with another one in it
export function safeNext(text) {
  const { origin } = window.location
  if (!/^\/(?![/\\])/.test(text) || !URL.canParse(text, origin)) {
    return '/'
  }
  // as the browser reads it: it leaves out some signs, like a tab between two slashes
  const url = new URL(text, origin)
  const path = url.pathname + url.search + url.hash
  return url.origin === origin && !path.startsWith('//') ? path : '/'
}
