import { useEffect, useRef, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import {
  addCampaign, deleteCampaign, getCampaigns, getUnits, runAction, updateCampaign,
} from '../api/client.js'
import CampaignHints from '../components/CampaignHints.jsx'
import FieldsForm from '../components/FieldsForm.jsx'
import LoadError from '../components/LoadError.jsx'
import Message from '../components/Message.jsx'
import { useQuestion } from '../components/Question.jsx'
import Title from '../components/Title.jsx'
import { formatSetting } from '../format.js'
import { CAMPAIGNS, UNITS, resultsPath } from '../pages.js'
import { UNITS_ERROR, withUnits } from '../units.js'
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

// from campaigns/lifecycle.py, this action leads to the results
const OPTIMIZE = 'optimize'

// from campaigns/lifecycle.py, the backend refuses to edit these
const NOT_EDITABLE = ['Deployed', 'Archived']

// what to ask first, for what can't be undone
export const QUESTIONS = {
  deploy: {
    title: 'Deploy this campaign?', text: "It can't be edited or reopened afterwards.", yes: 'Deploy',
  },
  archive: { title: 'Archive this campaign?', text: "It can't be changed afterwards.", yes: 'Archive' },
}
export const DELETE_QUESTION = "Its results and scenarios go with it. This can't be undone."

// the text on an action's button, like Optimize
export function actionLabel(action) {
  return action[0].toUpperCase() + action.slice(1)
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
  const [ask, questionBox] = useQuestion()
  // whether the person is still on this page
  const open = useRef(false)
  useEffect(() => {
    open.current = true
    return () => { open.current = false }
  }, [])

  // make a change, then show the campaigns and the units as they are now, even if
  // it failed: a unit that can't go anymore can be why
  async function change(request) {
    setProblem(null)
    setWaiting(true)
    try {
      await request()
    } finally {
      setWaiting(false)
      campaigns.reload()
      units.reload()
    }
  }

  async function saveEdit(_, changes) {
    if (Object.keys(changes).length > 0) {
      await change(() => updateCampaign(editing, changes))
    }
    setEditing(null)
  }

  async function act(campaign, action) {
    await runAction(campaign, action)
    if (action === OPTIMIZE && open.current) {
      navigate(resultsPath(campaign.id))
    }
  }

  async function press(request, question) {
    if (question && !await ask(question)) {
      return
    }
    try {
      await change(request)
    } catch (err) {
      setProblem(err.message)
    }
  }

  // one thing at a time, and never on campaigns that are out of date
  const disabled = waiting || campaigns.loading || campaigns.error !== null || editing !== null
  const ready = form.data && units.data
  const canCreate = units.data?.some(({ active }) => active)
  const hints = (typed) => <CampaignHints fields={form.data} units={units.data} typed={typed} />

  return (
    <section>
      <Title>{CAMPAIGNS.title}</Title>
      {questionBox}
      {form.error && <LoadError what={FORM_ERROR} loaded={form} />}
      {units.error && <LoadError what={UNITS_ERROR} loaded={units} />}
      {ready && !canCreate && (
        <p>
          {`${NO_UNITS_MSG} `}
          <Link to={UNITS.path}>{UNITS_LINK}</Link>
        </p>
      )}
      {ready && canCreate && (
        // only hidden during an edit, so it keeps what was typed
        <div hidden={editing !== null}>
          <FieldsForm
            fields={withUnits(form.data, units.data)}
            values={{ county_fips: county }}
            submitLabel={CREATE_BUTTON}
            disabled={waiting}
            hints={hints}
            onSubmit={(values) => change(() => addCampaign(values))}
          />
        </div>
      )}
      {ready && editing && (
        <>
          <h2>{`${EDIT_BUTTON} ${editing.name}`}</h2>
          {editing.deployment_id && <p>{CLEARS_RESULTS_MSG}</p>}
          <FieldsForm
            fields={withUnits(form.data, units.data, editing.unit_ids)}
            values={editing}
            submitLabel={SAVE_BUTTON}
            hints={hints}
            onSubmit={saveEdit}
            onCancel={() => setEditing(null)}
          />
        </>
      )}
      {campaigns.error && <LoadError what={CAMPAIGNS_ERROR} loaded={campaigns} />}
      {problem && <Message error alert>{problem}</Message>}
      {[campaigns, form, units].some(({ data, loading }) => !data && loading) && <p className="waiting">{LOADING_MSG}</p>}
      {campaigns.data?.length === 0 && <p>{NO_CAMPAIGNS_MSG}</p>}
      {campaigns.data?.length > 0 && form.data && (
        <table className="data-table">
          <thead>
            <tr>
              {form.data.map((field) => <th key={field.fld_nm}>{field.question}</th>)}
              <th>{STATUS_HEADER}</th>
              <td />
            </tr>
          </thead>
          <tbody>
            {campaigns.data.map((campaign) => (
              <tr key={campaign.id}>
                {form.data.map((field) => (
                  <td key={field.fld_nm}>{formatSetting(field, campaign[field.fld_nm])}</td>
                ))}
                <td>{campaign.status}</td>
                <td className="buttons">
                  <Link to={resultsPath(campaign.id)}>{RESULTS_LINK}</Link>
                  {campaign.actions.map((action) => (
                    <button
                      key={action}
                      type="button"
                      disabled={disabled}
                      onClick={() => press(() => act(campaign, action), QUESTIONS[action])}
                    >
                      {actionLabel(action)}
                    </button>
                  ))}
                  {!NOT_EDITABLE.includes(campaign.status) && (
                    <button type="button" disabled={disabled || !units.data} onClick={() => setEditing(campaign)}>
                      {EDIT_BUTTON}
                    </button>
                  )}
                  <button
                    type="button"
                    disabled={disabled}
                    onClick={() => press(() => deleteCampaign(campaign), {
                      title: `${DELETE_BUTTON} ${campaign.name}?`, text: DELETE_QUESTION, yes: DELETE_BUTTON, danger: true,
                    })}
                  >
                    {DELETE_BUTTON}
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </section>
  )
}

export default CampaignsPage
