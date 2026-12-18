import { useState } from 'react'
import { getRoute } from '../api/client.js'
import { checkDays } from '../dates.js'
import { planAnswer } from '../answer.js'
import { formatCount, formatName, formatPercent } from '../format.js'
import { UNITS_ERROR, withUnits } from '../units.js'
import useLoad from '../useLoad.js'
import AccessBar from './AccessBar.jsx'
import FieldsForm from './FieldsForm.jsx'
import LoadError from './LoadError.jsx'
import RouteView, { NoVisitWarning } from './RouteView.jsx'
import SelectedSitesTable, { LEAVE_OUT_HEADER, SITES_TITLE } from './SelectedSitesTable.jsx'
import StopMap from './StopMap.jsx'

export const ROUTE_TITLE = 'Who goes where'
export const ROUTE_LOADING_MSG = 'Planning the route…'
export const ROUTE_ERROR = 'Could not plan the route'
export const UNITS_LOADING_MSG = 'Loading the mobile units…'
export const SIMULATE_TITLE = 'Try other settings'
export const SIMULATE_HINT =
  `This saves a scenario and doesn't change the campaign. To see what happens without a site, tick its "${LEAVE_OUT_HEADER}" box.`
export const SIMULATE_BUTTON = 'Run scenario'
export const ALREADY_OUT_TITLE = 'Left out already, untick to use again:'
export const GONE_MSG =
  "A site this run left out was deleted or reloaded since, so it can't be left out again by itself."

// where the doses of a plan go, like 6 sites get 1,500 doses, and none are left over
function dosesSentence({ sites_selected: n, doses_allocated: given, doses_unused: left }) {
  const sites = n === 0 ? 'No site gets doses' : `${n} ${n === 1 ? 'site gets' : 'sites get'} ${formatCount(given)} doses`
  return `${sites}, and ${left === 0 ? 'none are left over' : `${formatCount(left)} are left over`}.`
}

// the answer of a plan: how many more people get access, the share before and after, and the doses. people
// has the people of each part of the bar, if they're known
export function RunAnswer({ metrics, county, radius, people }) {
  const { title } = planAnswer({ county, people: metrics.additional_population, radius })
  const [before, after] = [metrics.baseline_coverage_pct, metrics.post_coverage_pct]
  return (
    <>
      <p className="plan-answer">{title}</p>
      <p>{`The share of people with access goes from ${formatPercent(before)} to ${formatPercent(after)}.`}</p>
      <AccessBar before={before} after={after} gain={metrics.additional_population} people={people} />
      <p>{dosesSentence(metrics)}</p>
    </>
  )
}

function loadRoute(id) {
  return id ? getRoute(id) : Promise.resolve(null)
}

// what the optimizer picked in one run and who goes there, if there is one, and a form to run it again with
// other settings, starting from this run's. name is the campaign's county, sites its candidate sites, map
// what useCountyMap gives, and units what useLoad(getUnits) gives. children go between the run and the form.
// fresh lets the rings of the map fill in. give it the run's id as key, so each run starts fresh
function RunDetails({ run, settings, fields, name, sites, map, units, fresh, onSimulate, children }) {
  const route = useLoad(loadRoute, run?.id)
  const exists = (id) => sites.some((site) => site.id === id)
  // the backend refuses to leave out a site that's gone
  const alreadyOut = settings.unavailable_site_ids.filter(exists)
  const [leftOut, setLeftOut] = useState(alreadyOut)

  function toggle(id) {
    setLeftOut(leftOut.includes(id) ? leftOut.filter((other) => other !== id) : [...leftOut, id])
  }

  return (
    <>
      {run && (
        <>
          <div className="run-answer">
            <div>
              <RunAnswer metrics={run.metrics} county={name} radius={settings.radius_km} />
              {/* it can change how to read the answer */}
              {route.data?.unassigned.length > 0 && (
                <NoVisitWarning unassigned={route.data.unassigned} chosen={run.selected_sites.length} />
              )}
            </div>
            <StopMap map={map} run={run} county={name} still={!fresh} />
          </div>
          {run.selected_sites.length > 0 && (
            <>
              <h3>{ROUTE_TITLE}</h3>
              {!route.data && route.loading && <p className="waiting">{ROUTE_LOADING_MSG}</p>}
              {route.error && <LoadError what={ROUTE_ERROR} loaded={route} />}
              {route.data && <RouteView routes={route.data.routes} chosen={run.selected_sites} grid={map?.grid} />}
            </>
          )}
          <h3>{SITES_TITLE}</h3>
          <SelectedSitesTable
            sites={run.selected_sites}
            leftOut={leftOut}
            exists={exists}
            onToggle={toggle}
          />
        </>
      )}
      {children}
      <h2>{SIMULATE_TITLE}</h2>
      <p>{SIMULATE_HINT}</p>
      {alreadyOut.length > 0 && (
        <fieldset className="plain left-out">
          <legend>{ALREADY_OUT_TITLE}</legend>
          {alreadyOut.map((id) => (
            <label key={id}>
              <input type="checkbox" checked={leftOut.includes(id)} onChange={() => toggle(id)} />
              {formatName(sites.find((site) => site.id === id).name)}
            </label>
          ))}
        </fieldset>
      )}
      {alreadyOut.length < settings.unavailable_site_ids.length && <p>{GONE_MSG}</p>}
      {units.error && <LoadError what={UNITS_ERROR} loaded={units} />}
      {!units.data && !units.error && <p className="waiting">{UNITS_LOADING_MSG}</p>}
      {units.data && (
        <FieldsForm
          fields={withUnits(fields, units.data, settings.unit_ids)}
          values={settings}
          submitLabel={SIMULATE_BUTTON}
          check={checkDays}
          onSubmit={(values) => onSimulate({ ...values, unavailable_site_ids: leftOut })}
        />
      )}
    </>
  )
}

export default RunDetails
