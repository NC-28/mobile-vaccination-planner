import { useEffect, useRef } from 'react'
import { HOME, SITE_NAME } from '../pages.js'
import { CONTENT } from './Header.jsx'

// the title of a page. tab is its name in the browser's tab, if it's another one. as a smaller
// heading, it's only a part of the page Parts
function Title({ as: Heading = 'h1', tab, children }) {
  const heading = useRef(null)
  const name = tab ?? children
  useEffect(() => {
    if (Heading === 'h1') {
      // the home page's title has the name in it already. a campaign's name may start with the name too
      document.title = name === HOME.title ? name : `${name} | ${SITE_NAME}`
    }
  }, [Heading, name])

  // a page that was still loading when it was opened got the focus on <main>. now its title has it
  useEffect(() => {
    if (Heading === 'h1' && document.activeElement?.id === CONTENT) {
      heading.current.focus({ preventScroll: true })
    }
  }, [Heading])

  // a new page puts the focus here
  return <Heading ref={heading} tabIndex={-1}>{children}</Heading>
}

export default Title
