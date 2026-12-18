// the steps of a campaign, in order, from campaigns/lifecycle.py. Archived is none of them
export const STEPS = ['Draft', 'Optimized', 'Approved', 'Deployed']
const WIDE = 64 // px, a quarter for each step
const QUARTER = WIDE / STEPS.length
const HIGH = 12 // px
const LINE = 9 // where the line is, from the top
const TICKS = [0.75, QUARTER, 2 * QUARTER, 3 * QUARTER, WIDE - 0.75] // inside, with their width of 1.5 px

// how far a campaign is: a thin line with five ticks like a scale, thick up to its status, and the word
// behind it. the line only says again what the word says
function StatusScale({ status }) {
  const reached = STEPS.indexOf(status) + 1
  return (
    <span className="status-scale">
      <svg aria-hidden="true" width={WIDE} height={HIGH} viewBox={`0 0 ${WIDE} ${HIGH}`}>
        <path d={`M0 ${LINE}H${WIDE}${TICKS.map((x) => `M${x} 3V${LINE}`).join('')}`} />
        {reached > 0 && <rect x="0" y={LINE - 2} width={reached * QUARTER} height="4" />}
      </svg>
      {status}
    </span>
  )
}

export default StatusScale
