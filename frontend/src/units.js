import { formatCount, formatHours } from './format.js'

// the campaign field with the mobile units that go, UNIT_IDS in campaigns/query.py
export const UNIT_IDS = 'unit_ids'
export const CANNOT_GO = "can't be sent out"
export const DELETED = 'A mobile unit that was deleted'
export const UNITS_ERROR = 'Could not load the mobile units'

// what to show about a unit in the list to tick, like
// Van 1, Mon to Fri, 9:00 AM–5:00 PM, 500 doses
export function unitLabel({ name, operating_window: hours, dose_capacity: doses, active }) {
  const parts = [name, formatHours(hours), `${formatCount(doses)} doses`]
  return (active ? parts : [...parts, CANNOT_GO]).join(', ')
}

// the campaign form's fields, with the units to choose from: those that can be
// sent out. ticked are the ids a campaign already has. they stay in the list
// even if they can't go anymore, so that they can be unticked
export function withUnits(fields, units, ticked = []) {
  const choices = Object.fromEntries(
    units.filter(({ id, active }) => active || ticked.includes(id)).map((unit) => [unit.id, unitLabel(unit)]))
  for (const id of ticked) {
    choices[id] ??= DELETED
  }
  return fields.map((field) => (field.fld_nm === UNIT_IDS ? { ...field, choices } : field))
}
