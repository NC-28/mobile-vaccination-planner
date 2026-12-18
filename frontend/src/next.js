// where to go after logging in, from ?next= in the address. only a page of this site: anyone can send
// someone a link to the login with another one in it
export function safeNext(text) {
  const { origin } = window.location
  if (!/^\/(?![/\\])/.test(text)) {
    return '/'
  }
  // as the browser reads it: it leaves out some signs, like a tab between two slashes. without
  // URL.canParse, which older browsers don't have
  let url
  try {
    url = new URL(text, origin)
  } catch {
    return '/'
  }
  const path = url.pathname + url.search + url.hash
  return url.origin === origin && !path.startsWith('//') ? path : '/'
}
