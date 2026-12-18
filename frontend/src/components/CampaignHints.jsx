import { areasQuery, getUnderserved } from '../api/client.js'
import { weekdays } from '../dates.js'
import { formatCount } from '../format.js'
import { UNIT_IDS } from '../units.js'
import useLoad from '../useLoad.js'
import LoadError from './LoadError.jsx'

export const PEOPLE_ERROR = 'Could not load how many people have no access'
export const LIMITS_TITLE = 'What limits this plan'

// like 1 site or 6 sites
function count(n, what) {
  return `${formatCount(n)} ${what}${n === 1 ? '' : 's'}`
}

// the most sites the units can visit, one a day each, and how many the doses are
// enough for if each takes perSite of them, as it does unless a planner gave it
// another capacity
function limits(working, doses, perSite) {
  const days = working.reduce((sum, { days: own }) => sum + own, 0)
  const units = `${count(working.length, 'unit')} ${working.length === 1 ? 'works' : 'work'}`
  const lines = [`${units} ${count(days, 'day')} in all = up to ${count(days, 'site')}.`]
  // blank, 0 or a fraction isn't a number of doses, and an older backend doesn't
  // give perSite
  if (perSite && Number.isInteger(doses) && doses > 0) {
    const carried = working.reduce((sum, { unit }) => sum + unit.dose_capacity, 0)
    // the last site gets what's left, so a part of a site counts too
    const enoughFor = count(Math.ceil(Math.min(doses, carried) / perSite), 'site')
    lines.push(carried < doses
      ? `The units only carry ${count(carried, 'dose')} together, enough for ${enoughFor}, at ${perSite} a site.`
      : `The doses are enough for ${enoughFor}, at ${perSite} a site.`)
  }
  return lines.join(' ')
}

function loadPeople(query) {
  return query ? getUnderserved(query) : Promise.resolve(null)
}

// how many people a campaign could help. some counties list areas where nobody
// lives, so this goes by their people
function People({ county, name, radius }) {
  const areas = useLoad(loadPeople, radius > 0 ? areasQuery(county, radius) : '')
  if (areas.error) {
    return <LoadError what={PEOPLE_ERROR} loaded={areas} />
  }
  if (!areas.data) {
    return null
  }
  const people = areas.data.reduce((sum, { population }) => sum + population, 0)
  return (
    <p>
      {people > 0
        ? `${formatCount(people)} people in ${name} have no vaccination site within ${radius} km.`
        : `Everyone in ${name} has a vaccination site within ${radius} km, so a campaign there wouldn't add access.`}
    </p>
  )
}

// what a campaign with these settings could do, while they are being typed, read out as it changes. it
// only informs: the backend checks and plans. fields are the form's
function CampaignHints({ fields, units, typed }) {
  const field = (name) => fields.find(({ fld_nm: own }) => own === name)
  const period = weekdays(typed.first_day, typed.last_day)
  const going = units.filter(({ id, active }) => active && typed[UNIT_IDS].includes(id))
  const working = going.map((unit) => ({
    unit, days: period?.filter((day) => unit.operating_window.days.includes(day)).length,
  }))
  const county = typed.county_fips

  return (
    <div className="hints" aria-live="polite">
      <h3>{LIMITS_TITLE}</h3>
      <People
        county={county}
        name={field('county_fips').choices[county] ?? county}
        radius={Number(typed.radius_km)}
      />
      {period && going.length > 0 && (
        <p>{limits(working, Number(typed.available_doses), field('available_doses').doses_per_site)}</p>
      )}
      {working.filter(({ days }) => days === 0).map(({ unit }) => (
        <p key={unit.id} className="error">{`${unit.name} doesn't work on any day between these dates.`}</p>
      ))}
    </div>
  )
}

export default CampaignHints
