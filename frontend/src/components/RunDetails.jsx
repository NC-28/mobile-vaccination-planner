import { formatCount, formatPercent } from '../format.js'
import SelectedSitesTable from './SelectedSitesTable.jsx'

// labels for the bars and the stat boxes, exported so tests use the same words
export const COVERAGE_LABELS = { before: 'Coverage before', after: 'Coverage after' }
export const STAT_LABELS = {
  reached: 'People who gain access',
  sites: 'Sites selected',
  allocated: 'Doses allocated',
  unused: 'Doses unused',
}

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

// what the optimizer picked in one run
function RunDetails({ run }) {
  return (
    <>
      <RunResults metrics={run.metrics} />
      <h3>Selected sites</h3>
      <SelectedSitesTable sites={run.selected_sites} />
    </>
  )
}

export default RunDetails
