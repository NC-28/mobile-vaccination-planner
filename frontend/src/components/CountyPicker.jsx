export const COUNTY_LABEL = 'County'
export const LOADING_OPTION = 'Loading…'
export const COUNTIES_ERROR = 'Could not load the counties'
export const RETRY_BUTTON = 'Try again'

// the form field with the counties, COUNTY_FIPS in campaigns/query.py
const COUNTY_FIELD = 'county_fips'

// pick a county by name. form is what useLoad(getForm) gives
function CountyPicker({ form, county, onPick }) {
  if (form.error) {
    return (
      <p className="error">
        {`${COUNTIES_ERROR}: ${form.error} `}
        <button type="button" onClick={form.reload}>{RETRY_BUTTON}</button>
      </p>
    )
  }
  const field = form.data?.find((f) => f.fld_nm === COUNTY_FIELD)
  // always has the picked county, by its code if the list doesn't, so the
  // picker never names another one
  const choices = { [county]: form.data ? county : LOADING_OPTION, ...field?.choices }
  return (
    <label className="county-picker">
      {COUNTY_LABEL}
      <select value={county} disabled={!field} onChange={(e) => onPick(e.target.value)}>
        {Object.entries(choices).map(([fips, name]) => (
          <option key={fips} value={fips}>{name}</option>
        ))}
      </select>
    </label>
  )
}

export default CountyPicker
