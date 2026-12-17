import LoadError from './LoadError.jsx'

export const COUNTY_LABEL = 'County'
export const LOADING_OPTION = 'Loading…'
export const COUNTIES_ERROR = 'Could not load the counties'

// the form field with the counties, COUNTY_FIPS in campaigns/query.py
const COUNTY_FIELD = 'county_fips'

const choicesOf = (form) => form.data?.find((f) => f.fld_nm === COUNTY_FIELD)?.choices

export function isCounty(form, fips) {
  return Object.hasOwn(choicesOf(form) ?? {}, fips)
}

// pick a county by name. form is what useLoad(getForm) gives
function CountyPicker({ form, county, onPick }) {
  if (form.error) {
    return <LoadError what={COUNTIES_ERROR} loaded={form} />
  }
  const counties = choicesOf(form)
  // always has the picked county, by its code if the list doesn't, so the
  // picker never names another one
  const choices = { [county]: form.data ? county : LOADING_OPTION, ...counties }
  return (
    <label className="county-picker">
      {COUNTY_LABEL}
      <select value={county} disabled={!counties} onChange={(e) => onPick(e.target.value)}>
        {Object.entries(choices).map(([fips, name]) => (
          <option key={fips} value={fips}>{name}</option>
        ))}
      </select>
    </label>
  )
}

export default CountyPicker
