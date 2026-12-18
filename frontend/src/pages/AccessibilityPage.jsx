import Title from '../components/Title.jsx'
import { ACCESSIBILITY } from '../pages.js'

// when the app was last checked, by hand
export const CHECKED = 'December 2026'

// how the app works with a keyboard and a screen reader, and what doesn't work yet
function AccessibilityPage() {
  return (
    <article className="text-page">
      <Title>{ACCESSIBILITY.title}</Title>
      <p className="lead">
        {`The goal is level AA of WCAG 2.2. The app was checked in ${CHECKED} with automatic tests, with the keyboard alone and in Chrome, by its maker. No outside expert has checked it.`}
      </p>

      <h2>Without a mouse</h2>
      <p>
        On a map, one press of the Tab key gets you in. The arrow keys move it, plus and minus zoom. The list next to it has the same
        areas in words, so you don&apos;t need the map. The small map in a form has two boxes below it for the same point.
      </p>

      <h2>What doesn&apos;t work yet</h2>
      <ul>
        <li>The streets behind the map are a picture, without a version in words.</li>
        <li>The map shows vaccination sites and candidate sites, but only the page Sites lists them.</li>
        <li>Cloudflare&apos;s check on the sign-up page isn&apos;t part of the app, so the app can&apos;t change it.</li>
        <li>Date and time boxes are the browser&apos;s own, so they look and work differently in each browser.</li>
      </ul>

      <h2>Reporting a problem</h2>
      <p>There&apos;s no way to report a problem yet. This is a personal project without a contact address.</p>
    </article>
  )
}

export default AccessibilityPage
