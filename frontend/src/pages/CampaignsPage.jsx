import { useEffect, useRef, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import {
  addCampaign, deleteCampaign, getCampaigns, runAction, updateCampaign,
} from '../api/client.js'
import FieldsForm from '../components/FieldsForm.jsx'
import LoadError from '../components/LoadError.jsx'
import { changedFields } from '../form.js'
import useLoad from '../useLoad.js'

export const LOADING_MSG = 'Loading campaigns…'
export const FORM_ERROR = 'Could not load the campaign form'
export const CAMPAIGNS_ERROR = 'Could not load the campaigns'
export const NO_CAMPAIGNS_MSG = 'No campaigns yet'
export const CREATE_BUTTON = 'Create campaign'
export const SAVE_BUTTON = 'Save changes'
export const EDIT_BUTTON = 'Edit'
export const DELETE_BUTTON = 'Delete'
export const RESULTS_LINK = 'Results'
export const STATUS_HEADER = 'Status'
export const CLEARS_RESULTS_MSG =
  'Changing anything but the name makes this campaign a draft again and clears its results.'

// not in the table, since there's only one for now
const OBJECTIVE = 'objective'

// from campaigns/lifecycle.py, this action leads to the results
const OPTIMIZE = 'optimize'

// from campaigns/lifecycle.py, the backend refuses to edit these
const NOT_EDITABLE = ['Deployed', 'Archived']

// what to ask first, for what can't be undone
export const QUESTIONS = {
  deploy: "Deploy this campaign? It can't be edited or reopened afterwards.",
  archive: "Archive this campaign? It can't be changed afterwards.",
}
export const DELETE_QUESTION =
  "Delete this campaign, with its results and scenarios? This can't be undone."

// the text on an action's button, like Optimize
export function actionLabel(action) {
  return action[0].toUpperCase() + action.slice(1)
}

function resultsPath({ id }) {
  return `/campaigns/${id}/results`
}

// create campaigns, edit them, and move them through their lifecycle
function CampaignsPage({ form, county }) {
  const navigate = useNavigate()
  const campaigns = useLoad(getCampaigns)
  // the campaign in the form, as it was when edit was pressed
  const [editing, setEditing] = useState(null)
  const [waiting, setWaiting] = useState(false)
  const [problem, setProblem] = useState(null)
  // whether the person is still on this page
  const open = useRef(false)
  useEffect(() => {
    open.current = true
    return () => { open.current = false }
  }, [])

  // make a change, then show the campaigns as they are now, even if it failed
  async function change(request) {
    setProblem(null)
    setWaiting(true)
    try {
      await request()
    } finally {
      setWaiting(false)
      campaigns.reload()
    }
  }

  async function saveEdit(values) {
    const changes = changedFields(editing, values)
    if (Object.keys(changes).length > 0) {
      await change(() => updateCampaign(editing, changes))
    }
    setEditing(null)
  }

  async function act(campaign, action) {
    await runAction(campaign, action)
    if (action === OPTIMIZE && open.current) {
      navigate(resultsPath(campaign))
    }
  }

  async function press(request, question) {
    if (question && !window.confirm(question)) {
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
  const columns = (form.data ?? []).filter((field) => field.fld_nm !== OBJECTIVE)

  return (
    <section>
      <h2>Campaigns</h2>
      {form.error && <LoadError what={FORM_ERROR} loaded={form} />}
      {form.data && (
        // only hidden during an edit, so it keeps what was typed
        <div hidden={editing !== null}>
          <FieldsForm
            fields={form.data}
            values={{ county_fips: county }}
            submitLabel={CREATE_BUTTON}
            onSubmit={(values) => change(() => addCampaign(values))}
          />
        </div>
      )}
      {form.data && editing && (
        <>
          <h3>{`${EDIT_BUTTON} ${editing.name}`}</h3>
          {editing.deployment_id && <p>{CLEARS_RESULTS_MSG}</p>}
          <FieldsForm
            fields={form.data}
            values={editing}
            submitLabel={SAVE_BUTTON}
            onSubmit={saveEdit}
            onCancel={() => setEditing(null)}
          />
        </>
      )}
      {campaigns.error && <LoadError what={CAMPAIGNS_ERROR} loaded={campaigns} />}
      {problem && <p className="error" role="alert">{problem}</p>}
      {((!campaigns.data && campaigns.loading) || (!form.data && form.loading)) && (
        <p>{LOADING_MSG}</p>
      )}
      {campaigns.data?.length === 0 && <p>{NO_CAMPAIGNS_MSG}</p>}
      {campaigns.data?.length > 0 && form.data && (
        <table className="data-table">
          <thead>
            <tr>
              {columns.map((field) => <th key={field.fld_nm}>{field.question}</th>)}
              <th>{STATUS_HEADER}</th>
              <th />
            </tr>
          </thead>
          <tbody>
            {campaigns.data.map((campaign) => (
              <tr key={campaign.id}>
                {columns.map(({ fld_nm: name, choices }) => (
                  <td key={name}>{choices?.[campaign[name]] ?? campaign[name]}</td>
                ))}
                <td>{campaign.status}</td>
                <td className="buttons">
                  <Link to={resultsPath(campaign)}>{RESULTS_LINK}</Link>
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
                    <button type="button" disabled={disabled} onClick={() => setEditing(campaign)}>
                      {EDIT_BUTTON}
                    </button>
                  )}
                  <button
                    type="button"
                    disabled={disabled}
                    onClick={() => press(() => deleteCampaign(campaign), DELETE_QUESTION)}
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
