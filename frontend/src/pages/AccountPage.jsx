import { setAccount, useAccount } from '../account.js'
import { getCampaigns, getUnits } from '../api/client.js'
import { LOG_OUT } from '../components/Header.jsx'
import LoadError from '../components/LoadError.jsx'
import Title from '../components/Title.jsx'
import { LOGIN_DAYS, MAX_CAMPAIGNS, MAX_OWN_SITES, MAX_UNITS } from '../limits.js'
import { ACCOUNT } from '../pages.js'
import { UNITS_ERROR } from '../units.js'
import useLoad from '../useLoad.js'
import { CAMPAIGNS_ERROR } from './CampaignsPage.jsx'

export const LOADING = 'Loading…'
export const NOT_LOADED = 'not loaded'

// how many someone has of the most they may have, like 1 of 20, once it's loaded. why it isn't stands below
function Count({ loaded, most }) {
  if (loaded.data) {
    return `${loaded.data.length} of ${most}`
  }
  return loaded.error ? NOT_LOADED : <span className="pending">{LOADING}</span>
}

// the name of an account, and how many campaigns and units it has. campaigns and units are what useLoad gives
export function AccountFacts({ username, campaigns, units }) {
  return (
    <>
      <dl className="facts">
        <div>
          <dt>Username:</dt>
          {' '}
          <dd>{username}</dd>
        </div>
        <div>
          <dt>Campaigns:</dt>
          {' '}
          <dd><Count loaded={campaigns} most={MAX_CAMPAIGNS} /></dd>
        </div>
        <div>
          <dt>Mobile units:</dt>
          {' '}
          <dd><Count loaded={units} most={MAX_UNITS} /></dd>
        </div>
      </dl>
      {campaigns.error && <LoadError what={CAMPAIGNS_ERROR} loaded={campaigns} />}
      {units.error && <LoadError what={UNITS_ERROR} loaded={units} />}
    </>
  )
}

// what an account has, and what it can't do yet. App shows it only with one, but it's gone for a moment after
// Log out
function AccountPage() {
  const username = useAccount()?.username
  const campaigns = useLoad(getCampaigns)
  const units = useLoad(getUnits)
  return (
    <article className="text-page">
      <Title>{ACCOUNT.title}</Title>
      <AccountFacts username={username} campaigns={campaigns} units={units} />
      <p>{`You can also add up to ${MAX_OWN_SITES} vaccination sites and ${MAX_OWN_SITES} candidate sites.`}</p>
      <p>{`Your login ends ${LOGIN_DAYS} days after you logged in.`}</p>
      <p className="actions">
        <button type="button" onClick={() => setAccount(null)}>{LOG_OUT}</button>
      </p>

      <h2>What isn&apos;t possible yet</h2>
      <p>
        An account can&apos;t be deleted, and a password can&apos;t be changed or reset. You can delete what you added: campaigns, mobile
        units and sites.
      </p>
    </article>
  )
}

export default AccountPage
