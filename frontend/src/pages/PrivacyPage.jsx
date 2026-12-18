import Title from '../components/Title.jsx'
import { LOGIN_DAYS } from '../limits.js'
import { PRIVACY } from '../pages.js'

// the rules of the three services that see something, by their names
export const THEIR_RULES = [
  ['Vercel', 'https://vercel.com/legal/privacy-notice'],
  ['OpenStreetMap', 'https://osmfoundation.org/wiki/Privacy_Policy'],
  ['Cloudflare', 'https://www.cloudflare.com/privacypolicy/'],
]

// what the app stores, what others get to see, and what it's for. each sentence was checked against the
// code: security/accounts.py for the account, account.js for the browser, and the requests of every page
function PrivacyPage() {
  return (
    <article className="text-page">
      <Title>{PRIVACY.title}</Title>
      <p className="lead">This is a personal project. It isn&apos;t a government site, and no health department runs it.</p>

      <h2>What&apos;s stored about you</h2>
      <p>Without an account, the app stores nothing about you.</p>
      <p>
        With an account, it stores your username, your password in a form that can&apos;t be read back, how many wrong passwords were
        entered in a row, and until when the account is locked because of them. No email address, no name.
      </p>
      <p>
        What you add is stored with your username: sites, mobile units and campaigns. Results and scenarios are stored with their
        campaign. No other user can see any of it. Whoever runs the database could, so don&apos;t put anything confidential into a name.
      </p>
      <p>Never enter anything about patients. The app has no use for it.</p>

      <h2>What&apos;s in your browser</h2>
      <p>
        {`When you log in, your browser keeps your username and a login that works for ${LOGIN_DAYS} days, so that you stay logged in. Logging out removes both from this browser. The app sets no cookies and doesn't count its visitors.`}
      </p>

      <h2>Who else sees something</h2>
      <p>
        Vercel hosts the app and its API. Like any host, it sees your IP address and what you ask for, and it turns away an address
        that asks too often. The database is at MongoDB Atlas.
      </p>
      <p>
        OpenStreetMap delivers the streets behind every map here, also on the home page. While a page with a map is open, it sees your
        IP address, that you come from this site, and which part of the map you look at.
      </p>
      <p>
        Cloudflare Turnstile checks that a person is signing up. It&apos;s loaded only on the sign-up page. Cloudflare then sees your IP
        address and looks at your browser. It doesn&apos;t get your username or your password.
      </p>
      <p>
        {'Their own rules: '}
        {THEIR_RULES.map(([name, url], i) => (
          <span key={name}>
            <a href={url}>{name}</a>
            {i < THEIR_RULES.length - 1 ? ', ' : '.'}
          </span>
        ))}
      </p>

      <h2>Deleting</h2>
      <p>
        You can delete your campaigns, mobile units and sites at any time. A campaign takes its results and scenarios with it. If you
        delete a site later, the results that have it still show its name and address. An account can&apos;t be deleted yet.
      </p>

      <h2>Terms</h2>
      <p>The app helps to plan. It gives no medical advice, and it doesn&apos;t say who should get which vaccine.</p>
      <p>
        Its numbers come from public data that can be old or wrong. Check a plan before you act on it. Nobody guarantees that the app
        is right, or that it&apos;s always there.
      </p>
    </article>
  )
}

export default PrivacyPage
