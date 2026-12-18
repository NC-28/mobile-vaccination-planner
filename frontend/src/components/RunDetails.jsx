import { useState } from 'react'
import { getRoute } from '../api/client.js'
import { checkDays } from '../dates.js'
import { formatCount, formatPercent } from '../format.js'
import { UNITS_ERROR, withUnits } from '../units.js'
import useLoad from '../useLoad.js'
import FieldsForm from './FieldsForm.jsx'
import LoadError from './LoadError.jsx'
import RouteView, { NoVisitWarning } from './RouteView.jsx'
import SelectedSitesTable, { LEAVE_OUT_HEADER } from './SelectedSitesTable.jsx'

// labels for the bars and the stat boxes, exported so tests use the same words
export const COVERAGE_LABELS = { before: 'Coverage before', after: 'Coverage after' }
export const STAT_LABELS = {
  reached: 'People who gain access',
  sites: 'Sites selected',
  allocated: 'Doses allocated',
  unused: 'Doses unused',
}
export const ROUTE_TITLE = 'Route'
export const ROUTE_LOADING_MSG = 'Planning the route…'
export const ROUTE_ERROR = 'Could not plan the route'
export const SIMULATE_TITLE = 'Try other settings'
export const SIMULATE_HINT =
  `This saves a scenario and doesn't change the campaign. To see what happens without a site, tick its "${LEAVE_OUT_HEADER}" box.`
export const SIMULATE_BUTTON = 'Run scenario'
export const ALREADY_OUT_TITLE = 'Left out already, untick to use again:'
export const GONE_MSG =
  "A site this run left out was deleted or reloaded since, so it can't be left out again by itself."

// one bar of the coverage, both are out of 100% so they can be compared
function CoverageBar({ label, percent }) {
  return (
    <div className="coverage" role="group" aria-label={label}>
      <span>{label}</span>
      <progress max="100" value={percent} aria-label={label} />
      <strong>{formatPercent(percent)}</strong>
    </div>
  )
}

function RunResults({ metrics }) {
  const stats = [
    [STAT_LABELS.reached, formatCount(metrics.additional_population)],
    [STAT_LABELS.sites, metrics.sites_selected],
    [STAT_LABELS.allocated, formatCount(metrics.doses_allocated)],
    [STAT_LABELS.unused, formatCount(metrics.doses_unused)],
  ]
  return (
    <>
      <CoverageBar label={COVERAGE_LABELS.before} percent={metrics.baseline_coverage_pct} />
      <CoverageBar label={COVERAGE_LABELS.after} percent={metrics.post_coverage_pct} />
      <div className="result-stats">
        {stats.map(([label, value]) => (
          // role and aria-label let tests and screen readers find a box by its label
          <div className="stat" key={label} role="group" aria-label={label}>
            <span className="stat-value">{value}</span>
            <span className="stat-label">{label}</span>
          </div>
        ))}
      </div>
    </>
  )
}

function loadRoute(id) {
  return id ? getRoute(id) : Promise.resolve(null)
}

// what the optimizer picked in one run and who goes there, if there is one, and
// a form to run it again with other settings, starting from this run's. sites are the county's
// candidate sites, and units what useLoad(getUnits) gives. give it the run's id as
// key, so each run starts fresh
function RunDetails({ run, settings, fields, sites, units, onSimulate }) {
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
          <RunResults metrics={run.metrics} />
          {/* it can change how to read the coverage */}
          {!route.data && route.loading && <p className="waiting">{ROUTE_LOADING_MSG}</p>}
          {route.data?.unassigned.length > 0 && (
            <NoVisitWarning unassigned={route.data.unassigned} chosen={run.selected_sites.length} />
          )}
          <h2>Selected sites</h2>
          <SelectedSitesTable
            sites={run.selected_sites}
            leftOut={leftOut}
            exists={exists}
            onToggle={toggle}
          />
          {run.selected_sites.length > 0 && (
            <>
              <h2>{ROUTE_TITLE}</h2>
              {route.error && <LoadError what={ROUTE_ERROR} loaded={route} />}
              {route.data && <RouteView routes={route.data.routes} />}
            </>
          )}
        </>
      )}
      <h2>{SIMULATE_TITLE}</h2>
      <p>{SIMULATE_HINT}</p>
      {alreadyOut.length > 0 && (
        <fieldset className="left-out">
          <legend>{ALREADY_OUT_TITLE}</legend>
          {alreadyOut.map((id) => (
            <label key={id}>
              <input type="checkbox" checked={leftOut.includes(id)} onChange={() => toggle(id)} />
              {sites.find((site) => site.id === id).name}
            </label>
          ))}
        </fieldset>
      )}
      {alreadyOut.length < settings.unavailable_site_ids.length && <p>{GONE_MSG}</p>}
      {units.error && <LoadError what={UNITS_ERROR} loaded={units} />}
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
