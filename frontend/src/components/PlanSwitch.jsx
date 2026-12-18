export const TODAY = 'Today'

// changes a map between today and a plan, which label names. children say what's on it
function PlanSwitch({ planned, onChange, label, children }) {
  return (
    <div className="plan-switch">
      <div className="strip">
        <button type="button" aria-pressed={!planned} onClick={() => onChange(false)}>{TODAY}</button>
        <button type="button" aria-pressed={planned} onClick={() => onChange(true)}>{label}</button>
      </div>
      <p aria-live="polite">{children}</p>
    </div>
  )
}

export default PlanSwitch
