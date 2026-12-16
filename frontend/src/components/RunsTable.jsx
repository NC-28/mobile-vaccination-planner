import { formatCount, formatPercent, formatSetting } from '../format.js'

export const LEFT_OUT_HEADER = 'Sites left out'

// the coverage before and after, like 77.35% → 93.67%
export function formatCoverage(metrics) {
  return `${formatPercent(metrics.baseline_coverage_pct)} → ${formatPercent(metrics.post_coverage_pct)}`
}

// the campaign's results and its scenarios side by side, one row each. fields
// are the settings to show, shown is the run on screen
function RunsTable({ runs, fields, shown, disabled, onShow }) {
  return (
    <table className="data-table">
      <thead>
        <tr>
          <th>Show</th>
          {fields.map((field) => <th key={field.fld_nm}>{field.question}</th>)}
          <th>{LEFT_OUT_HEADER}</th>
          <th>Coverage</th>
          <th>People who gain access</th>
          <th>Doses given</th>
        </tr>
      </thead>
      <tbody>
        {runs.map((run) => (
          <tr key={run.id} className={run === shown ? 'shown' : undefined}>
            <td>
              <button
                type="button"
                aria-pressed={run === shown}
                disabled={disabled}
                onClick={() => onShow(run.id)}
              >
                {run.name}
              </button>
            </td>
            {fields.map((field) => (
              <td key={field.fld_nm}>{formatSetting(field, run.settings[field.fld_nm])}</td>
            ))}
            <td>{run.settings.unavailable_site_ids.length}</td>
            <td>{formatCoverage(run.metrics)}</td>
            <td>{formatCount(run.metrics.additional_population)}</td>
            <td>{formatCount(run.metrics.doses_allocated)}</td>
          </tr>
        ))}
      </tbody>
    </table>
  )
}

export default RunsTable
