import { useEffect } from 'react'
import { SITE_NAME } from '../pages.js'

// the title of a page. tab is its name in the browser's tab, if it's another one. as a smaller
// heading, it's only a part of the page Parts
function Title({ as: Heading = 'h1', tab, children }) {
  const name = tab ?? children
  useEffect(() => {
    if (Heading === 'h1') {
      document.title = name.startsWith(SITE_NAME) ? name : `${name} | ${SITE_NAME}`
    }
  }, [Heading, name])

  // a new page puts the focus here
  return <Heading tabIndex={-1}>{children}</Heading>
}

export default Title
