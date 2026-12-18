import { NUMERIC } from '../form.js'
import { formatCount, formatPercent, formatSetting } from '../format.js'
import { Cell, Row, Table } from './Table.jsx'

export const LEFT_OUT_HEADER = 'Sites left out'
export const COMPARE_TITLE = 'Compare'
const RUN_HEADER = 'Run'
const COVERAGE_HEADER = 'People with access'
const NUMBERS = [LEFT_OUT_HEADER, 'People who gain access', 'Doses given']

// the share of people with access before and after, like 77.35% to 93.67%
export function formatCoverage(metrics) {
  return `${formatPercent(metrics.baseline_coverage_pct)} to ${formatPercent(metrics.post_coverage_pct)}`
}

// the campaign's results and its scenarios side by side, one row each. fields
// are the settings to show, shown is the run on screen
function RunsTable({ runs, fields, shown, disabled, onShow }) {
  const head = [RUN_HEADER, ...fields.map(({ question }) => question), LEFT_OUT_HEADER, COVERAGE_HEADER, ...NUMBERS.slice(1)]
  // settings that are numbers, like the doses, or counted, like the units
  const numeric = (field) => field.input_type === NUMERIC || field.multiple
  const numbers = [...fields.filter(numeric).map(({ question }) => question), ...NUMBERS]
  return (
    <Table label={COMPARE_TITLE} head={head} numbers={numbers}>
      {runs.map((run) => (
        <Row key={run.id} className={run === shown ? 'shown' : undefined}>
          <Cell name>
            <button type="button" aria-pressed={run === shown} disabled={disabled} onClick={() => onShow(run.id)}>
              {run.name}
            </button>
          </Cell>
          {fields.map((field) => (
            <Cell key={field.fld_nm} label={field.question} number={numeric(field)}>
              {formatSetting(field, run.settings[field.fld_nm])}
            </Cell>
          ))}
          <Cell label={LEFT_OUT_HEADER} number>{run.settings.unavailable_site_ids.length}</Cell>
          <Cell label={COVERAGE_HEADER} whole>{formatCoverage(run.metrics)}</Cell>
          <Cell label={NUMBERS[1]} number>{formatCount(run.metrics.additional_population)}</Cell>
          <Cell label={NUMBERS[2]} number>{formatCount(run.metrics.doses_allocated)}</Cell>
        </Row>
      ))}
    </Table>
  )
}

export default RunsTable
