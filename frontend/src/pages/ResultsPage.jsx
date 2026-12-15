import { Link, useParams } from 'react-router-dom'
import { getResults } from '../api/client.js'
import LoadError from '../components/LoadError.jsx'
import RunDetails from '../components/RunDetails.jsx'
import useLoad from '../useLoad.js'

export const LOADING_MSG = 'Loading results…'
export const ERROR_MSG = 'Could not load the results'
export const FORM_ERROR = 'Could not load the settings form'
export const NO_RESULTS_MSG =
  "This campaign has no results: it hasn't been optimized since it was created, changed or reopened."

// what the optimizer picked for one campaign
function ResultsPage({ form }) {
  const { id } = useParams()
  const loaded = useLoad(getResults, id)

  if (form.error) {
    return <LoadError what={FORM_ERROR} loaded={form} />
  }
  if (loaded.error) {
    return <LoadError what={ERROR_MSG} loaded={loaded} />
  }
  if (!loaded.data || !form.data) {
    return <p>{LOADING_MSG}</p>
  }

  const { campaign, results } = loaded.data
  const counties = form.data.find((field) => field.fld_nm === 'county_fips').choices
  return (
    <section>
      <h2>{campaign.name}</h2>
      <p>{`${counties[campaign.county_fips] ?? campaign.county_fips} · ${campaign.status}`}</p>
      {results ? <RunDetails run={results} /> : (
        <p>
          {`${NO_RESULTS_MSG} `}
          <Link to="/campaigns">Go to the campaigns</Link>
        </p>
      )}
    </section>
  )
}

export default ResultsPage
