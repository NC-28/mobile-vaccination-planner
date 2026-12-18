import Title from '../components/Title.jsx'
import { ACCESSIBILITY_LEAD } from '../pageWords.js'
import { ACCESSIBILITY } from '../pages.js'

// how the app works with a keyboard and a screen reader, and what doesn't work yet
function AccessibilityPage() {
  return (
    <article className="text-page">
      <Title>{ACCESSIBILITY.title}</Title>
      <p className="lead">{ACCESSIBILITY_LEAD}</p>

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
