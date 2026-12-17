// where to go after logging in, from ?next= in the address. only a page of this site: anyone can send
// someone a link to the login with another one in it
export function safeNext(text) {
  if (text?.[0] !== '/' || text[1] === '/' || text[1] === '\\') {
    return '/'
  }
  // the browser leaves out some signs, like a tab between two slashes
  const { origin } = window.location
  return URL.canParse(text, origin) && new URL(text, origin).origin === origin ? text : '/'
}
