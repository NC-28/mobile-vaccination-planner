// a form is a list of fields, described as GET /campaigns/form does:
// fld_nm (the field's name), question (its label), and maybe input_type,
// typecast, low_value, choices (value -> label) and default
// a whole number needs a low_value: without one, the browser accepts fractions

// what input_type and typecast can be, as in examples/form_filler.py
export const NUMERIC = 'numeric'
export const INT = 'int'

// the fields whose value isn't the same as before
export function changedFields(before, after) {
  return Object.fromEntries(
    Object.entries(after).filter(([name, value]) => value !== before[name]))
}
