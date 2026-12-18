import { useEffect, useRef, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import {
  addCampaign, deleteCampaign, getCampaigns, getUnits, runAction, updateCampaign,
} from '../api/client.js'
import CampaignHints from '../components/CampaignHints.jsx'
import FieldsForm from '../components/FieldsForm.jsx'
import Icon from '../components/Icon.jsx'
import LoadError from '../components/LoadError.jsx'
import Message from '../components/Message.jsx'
import { useQuestion } from '../components/Question.jsx'
import { Saved, toForm } from '../components/Records.jsx'
import StatusScale, { STEPS as STATUSES } from '../components/StatusScale.jsx'
import { Cell, Row, Table } from '../components/Table.jsx'
import Title from '../components/Title.jsx'
import { checkDays } from '../dates.js'
import { DATE, NUMERIC } from '../form.js'
import { formatSetting } from '../format.js'
import { CAMPAIGNS, UNITS, resultsPath } from '../pages.js'
import { UNITS_ERROR, UNIT_IDS, withUnits } from '../units.js'
import useLoad from '../useLoad.js'

export const LOADING_MSG = 'Loading campaigns…'
export const FORM_ERROR = 'Could not load the campaign form'
export const CAMPAIGNS_ERROR = 'Could not load the campaigns'
export const NO_CAMPAIGNS_MSG = 'No campaigns yet'
export const NO_UNITS_MSG = 'A campaign needs at least one mobile unit that can be sent out.'
export const UNITS_LINK = 'Go to the mobile units'
export const CREATE_BUTTON = 'Create campaign'
export const SAVE_BUTTON = 'Save changes'
export const EDIT_BUTTON = 'Edit'
export const DELETE_BUTTON = 'Delete'
export const RESULTS_LINK = 'Results'
export const STATUS_HEADER = 'Status'
export const CLEARS_RESULTS_MSG =
  'Changing anything but the name makes this campaign a draft again and clears its results.'
export const LEAD = 'A campaign is a county, some days, a number of doses and the mobile units that go.'
export const NEW_BUTTON = 'New campaign'
export const LIST_TITLE = 'Your campaigns'
export const FORM_TITLE = 'New campaign'
export const STEPS_TITLE = 'Three steps to your first plan'
export const STEPS = {
  unit: 'Add a mobile unit', campaign: 'Create a campaign', optimize: 'Optimize it',
}
export const DONE = 'Done'
export const FORM_LATER = 'The form comes once you have a mobile unit.'
export const FORM_BELOW = 'Use the form below.'
export const IN_THE_ROW = "The button is in the campaign's row."

// from campaigns/lifecycle.py, this action leads to the results
const OPTIMIZE = 'optimize'
// and the status of a campaign that still needs it
const [DRAFT] = STATUSES

// from campaigns/lifecycle.py, the backend refuses to edit these
const NOT_EDITABLE = ['Deployed', 'Archived']

// actions that end something, which are quiet buttons like Delete
const QUIET = ['archive', 'reopen']

// what to ask first, for what can't be undone
export const QUESTIONS = {
  deploy: {
    title: 'Deploy this campaign?', text: "It can't be edited or reopened afterwards.", yes: 'Deploy',
  },
  archive: { title: 'Archive this campaign?', text: "It can't be changed afterwards.", yes: 'Archive' },
}
export const DELETE_QUESTION = "Its results and scenarios go with it. This can't be undone."

// the hints of the form, by its fields
const HINTS = {
  available_doses: (field) => `All you have. A loaded site gets up to ${field.doses_per_site}.`,
  [UNIT_IDS]: () => 'Each one visits one site a day.',
  radius_km: () => 'How far people should have to go at most.',
}

// the text on an action's button, like Optimize
export function actionLabel(action) {
  return action[0].toUpperCase() + action.slice(1)
}

// what an action did, like approved
const done = (action) => `${action}${action.endsWith('e') ? 'd' : 'ed'}`

// the look of an action's button in a row: the main one, a quiet one, or a normal one
function look(action, campaign) {
  if (action === OPTIMIZE && campaign.status === DRAFT) return 'main'
  return QUIET.includes(action) ? 'quiet' : undefined
}

// the campaigns, each with its status and buttons. the main one is Optimize for a draft, else Results.
// keep(id, kind) gives the ref of a row's main one and of its Edit, which get the focus back
export function CampaignsTable({
  campaigns, fields, disabled, editOff, onAction, onEdit, onDelete, keep = () => undefined,
}) {
  const numbers = fields.filter((field) => field.input_type === NUMERIC || field.multiple).map((field) => field.question)
  return (
    <Table label={LIST_TITLE} head={[...fields.map(({ question }) => question), STATUS_HEADER, '']} numbers={numbers}>
      {campaigns.map((campaign) => {
        const draft = campaign.status === DRAFT
        return (
          <Row key={campaign.id}>
            {fields.map((field, i) => (
              <Cell
                key={field.fld_nm}
                label={field.question}
                name={i === 0}
                number={numbers.includes(field.question)}
                whole={field.input_type === DATE}
              >
                {/* the name is what the row is about, so it leads */}
                {i === 0 ? <strong>{campaign.name}</strong> : formatSetting(field, campaign[field.fld_nm])}
              </Cell>
            ))}
            <Cell label={STATUS_HEADER}><StatusScale status={campaign.status} /></Cell>
            <Cell buttons>
              <span className="strip campaign-actions">
                <Link
                  to={resultsPath(campaign.id)}
                  className={draft ? 'button' : 'button main'}
                  ref={draft ? undefined : keep(campaign.id, 'main')}
                >
                  {RESULTS_LINK}
                </Link>
                {campaign.actions.map((action) => (
                  <button
                    key={action}
                    type="button"
                    className={look(action, campaign)}
                    disabled={disabled}
                    onClick={() => onAction(campaign, action)}
                    ref={look(action, campaign) === 'main' ? keep(campaign.id, 'main') : undefined}
                  >
                    {actionLabel(action)}
                  </button>
                ))}
                {!NOT_EDITABLE.includes(campaign.status) && (
                  <button type="button" disabled={disabled || editOff} onClick={() => onEdit(campaign)} ref={keep(campaign.id, 'edit')}>
                    {EDIT_BUTTON}
                  </button>
                )}
                <button type="button" className="quiet" disabled={disabled} onClick={() => onDelete(campaign)}>
                  {DELETE_BUTTON}
                </button>
              </span>
            </Cell>
          </Row>
        )
      })}
    </Table>
  )
}

// the way to a first plan, for as long as no campaign has results. unit says if one can be sent out,
// campaign if there's one, and form if its form is on the page
function FirstSteps({ unit, campaign, form }) {
  const doneMark = (
    <span className="done">
      <Icon name="check" size={20} />
      {DONE}
    </span>
  )
  // without the form, the message about it says why
  let second = unit ? null : FORM_LATER
  if (campaign) second = doneMark
  else if (form) second = FORM_BELOW
  return (
    <>
      <h2>{STEPS_TITLE}</h2>
      <ol className="steps">
        <li>
          <strong>{STEPS.unit}</strong>
          {/* the first thing a new account does, so the main one of the page */}
          {unit ? doneMark : <Link to={UNITS.path} className="button main">{UNITS_LINK}</Link>}
        </li>
        <li>
          <strong>{STEPS.campaign}</strong>
          {second}
        </li>
        <li>
          <strong>{STEPS.optimize}</strong>
          {IN_THE_ROW}
        </li>
      </ol>
    </>
  )
}

// create campaigns, edit them, and move them through their lifecycle
function CampaignsPage({ form, county }) {
  const navigate = useNavigate()
  const campaigns = useLoad(getCampaigns)
  // read each time the page opens, so one that was just added is there
  const units = useLoad(getUnits)
  // the campaign in the form, as it was when edit was pressed
  const [editing, setEditing] = useState(null)
  const [waiting, setWaiting] = useState(false)
  const [problem, setProblem] = useState(null)
  // what the last change did
  const [saved, setSaved] = useState(null)
  const [ask, questionBox] = useQuestion()
  const editHeading = useRef(null)
  const listHeading = useRef(null)
  const newForm = useRef(null)
  // the main button and the Edit of each row, by `${kind} ${id}`
  const rowButtons = useRef(new Map())
  // the one that gets the focus back, once the list is read again
  const back = useRef(null)
  // whether the person is still on this page
  const open = useRef(false)
  useEffect(() => {
    open.current = true
    return () => { open.current = false }
  }, [])

  // one thing at a time, and never on campaigns that are out of date
  const disabled = waiting || campaigns.loading || campaigns.error !== null || editing !== null

  useEffect(() => {
    if (editing) {
      editHeading.current?.focus()
    }
  }, [editing])

  useEffect(() => {
    if (!disabled && back.current) {
      const button = rowButtons.current.get(back.current)
      back.current = null
      // unless the person has put it somewhere else meanwhile
      if ([document.body, null].includes(document.activeElement)) {
        ;(button ?? listHeading.current).focus()
      }
    }
  }, [disabled])

  function keep(id, kind) {
    return (element) => {
      if (element) rowButtons.current.set(`${kind} ${id}`, element)
      else rowButtons.current.delete(`${kind} ${id}`)
    }
  }

  // make a change, then show the campaigns and the units as they are now, even if
  // it failed: a unit that can't go anymore can be why. done says what it did
  async function change(request, doneMsg) {
    setProblem(null)
    setSaved(null)
    setWaiting(true)
    try {
      await request()
      setSaved(doneMsg)
    } finally {
      setWaiting(false)
      campaigns.reload()
      units.reload()
    }
  }

  function edit(campaign) {
    setSaved(null)
    setEditing(campaign)
  }

  function close() {
    back.current = `edit ${editing.id}`
    setEditing(null)
  }

  async function saveEdit(_, changes) {
    if (Object.keys(changes).length > 0) {
      await change(() => updateCampaign(editing, changes), `${changes.name ?? editing.name} changed.`)
    }
    close()
  }

  async function act(campaign, action) {
    await runAction(campaign, action)
    if (action === OPTIMIZE && open.current) {
      // so that the rings of its map fill in once
      navigate(resultsPath(campaign.id), { state: { fresh: true } })
    }
  }

  async function press(campaign, request, question, doneMsg) {
    if (question && !await ask(question)) {
      return
    }
    back.current = `main ${campaign.id}`
    try {
      await change(request, doneMsg)
    } catch (err) {
      setProblem(err.message)
    }
  }

  const ready = form.data && units.data
  const canCreate = units.data?.some(({ active }) => active)
  // until a campaign has results
  const firstSteps = campaigns.data && units.data && !campaigns.data.some(({ deployment_id: results }) => results)
  const fields = (unitIds) => withUnits(form.data, units.data, unitIds)
    .map((field) => (HINTS[field.fld_nm] ? { ...field, hint: HINTS[field.fld_nm](field) } : field))
  const hints = (typed) => <CampaignHints fields={form.data} units={units.data} typed={typed} />

  return (
    <section className="list-page">
      <Title>{CAMPAIGNS.title}</Title>
      <p>{LEAD}</p>
      {questionBox}
      {firstSteps && <FirstSteps unit={canCreate} campaign={campaigns.data.length > 0} form={ready && canCreate} />}
      {ready && canCreate && campaigns.data?.length > 0 && (
        <p className="actions">
          <button type="button" disabled={editing !== null || waiting} onClick={() => toForm(newForm.current)}>
            {NEW_BUTTON}
          </button>
        </p>
      )}
      {form.error && <LoadError what={FORM_ERROR} loaded={form} />}
      {units.error && <LoadError what={UNITS_ERROR} loaded={units} />}
      {ready && !canCreate && !firstSteps && (
        <p>
          {`${NO_UNITS_MSG} `}
          <Link to={UNITS.path}>{UNITS_LINK}</Link>
        </p>
      )}
      <Saved>{saved}</Saved>
      {ready && editing && (
        <section className="edit campaign-form">
          <h2 ref={editHeading} tabIndex={-1}>{`${EDIT_BUTTON} ${editing.name}`}</h2>
          {editing.deployment_id && <p>{CLEARS_RESULTS_MSG}</p>}
          <FieldsForm
            fields={fields(editing.unit_ids)}
            values={editing}
            submitLabel={SAVE_BUTTON}
            hints={hints}
            check={checkDays}
            onSubmit={saveEdit}
            onCancel={close}
          />
        </section>
      )}
      {campaigns.error && <LoadError what={CAMPAIGNS_ERROR} loaded={campaigns} />}
      {problem && <Message error alert>{problem}</Message>}
      <h2 ref={listHeading} tabIndex={-1}>{LIST_TITLE}</h2>
      {[campaigns, form, units].some(({ data, loading }) => !data && loading) && <p className="waiting">{LOADING_MSG}</p>}
      {campaigns.data?.length === 0 && <p>{NO_CAMPAIGNS_MSG}</p>}
      {campaigns.data?.length > 0 && form.data && (
        <CampaignsTable
          campaigns={campaigns.data}
          fields={form.data}
          disabled={disabled}
          editOff={!units.data}
          keep={keep}
          onAction={(campaign, action) => press(
            campaign, () => act(campaign, action), QUESTIONS[action], `${campaign.name} ${done(action)}.`)}
          onEdit={edit}
          onDelete={(campaign) => press(campaign, () => deleteCampaign(campaign), {
            title: `${DELETE_BUTTON} ${campaign.name}?`, text: DELETE_QUESTION, yes: DELETE_BUTTON, danger: true,
          }, `${campaign.name} deleted.`)}
        />
      )}
      {ready && canCreate && (
        // only hidden during an edit, so it keeps what was typed
        <div ref={newForm} className="new campaign-form" hidden={editing !== null}>
          <h2>{FORM_TITLE}</h2>
          <FieldsForm
            fields={fields()}
            values={{ county_fips: county }}
            submitLabel={CREATE_BUTTON}
            disabled={waiting}
            hints={hints}
            check={checkDays}
            onSubmit={(values) => change(() => addCampaign(values), `${values.name} created.`)}
          />
        </div>
      )}
    </section>
  )
}

export default CampaignsPage
