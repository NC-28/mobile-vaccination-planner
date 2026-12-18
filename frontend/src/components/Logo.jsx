import { LOGO } from '../logo.js'
import { SITE_NAME } from '../pages.js'

// the r with the road and the clinic, and the letters after it
function Outlines() {
  return (
    <>
      <path className="ink" fillRule="evenodd" d={LOGO.ink} />
      <path className="road" d={LOGO.road} />
      <path className="clinic" fillRule="evenodd" d={LOGO.clinic} />
    </>
  )
}

// the long logo. a phone gets the name alone, without the line below: css shows one of the two. a screen reader gets the
// name once, as words
function Logo() {
  return (
    <span className="logo">
      <svg className="full" viewBox={`0 0 ${LOGO.width} ${LOGO.height}`} aria-hidden="true">
        <Outlines />
        <path className="line" fillRule="evenodd" d={LOGO.line} />
      </svg>
      <svg className="name" viewBox={`0 0 ${LOGO.width} ${LOGO.nameHeight}`} aria-hidden="true">
        <Outlines />
      </svg>
      <span className="unseen">{SITE_NAME}</span>
    </span>
  )
}

export default Logo
