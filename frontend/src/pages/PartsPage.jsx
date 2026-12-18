import { useState } from 'react'
import { NO_ANSWER_MSG } from '../api/client.js'
import AccountForm, { LOG_IN, SIGN_UP } from '../components/AccountForm.jsx'
import { ServerNotice } from '../components/ApiStatus.jsx'
import { BrokenPage } from '../components/ErrorPage.jsx'
import Icon from '../components/Icon.jsx'
import LoadError from '../components/LoadError.jsx'
import Logo from '../components/Logo.jsx'
import Message from '../components/Message.jsx'
import { useQuestion } from '../components/Question.jsx'
import Title from '../components/Title.jsx'
import '../styles/parts.css'
import { CAMPAIGN_PARTS } from './CampaignParts.jsx'
import { FORM_PARTS } from './FormParts.jsx'
import { LIST_PARTS } from './ListParts.jsx'
import { MAP_PARTS } from './MapParts.jsx'
import NotFoundPage from './NotFoundPage.jsx'
import { TEXT_PARTS } from './TextParts.jsx'

const COLORS = {
  '--ink': 'Text, lines, the main button', '--ink-soft': 'Quieter text, the border of boxes',
  '--line': 'Lines between rows', '--tint': 'Buttons that are off', '--paper': 'The page',
  '--mark': 'Picked, pointed at, the keyboard', '--error': 'Errors, and Delete in the question',
  '--none': 'Areas without access', '--served': 'Areas with access', '--gains': 'Areas that gain access',
  '--land': 'The ground of the map', '--road': 'The road of the logo', '--clinic': 'The clinic of the logo',
}
const TITLES = ['t60', 't40', 't30', 't24', 't20']
const TEXTS = ['t20', 't18', 't16', 't14']
const SPACES = ['s4', 's8', 's12', 's16', 's24', 's32', 's48', 's72']
// the alert is always 20px, its lines need the room
const ICONS = { 16: ['chevron', 'check', 'plus', 'minus', 'arrow'], 20: ['chevron', 'check', 'alert', 'plus', 'minus', 'arrow'] }
const LONG_NAME = 'Broome flu clinics with a very long name '.padEnd(200, 'that goes on and on ')

const failed = (loading) => ({ error: NO_ANSWER_MSG, loading, reload() {} })

function Asks({ name }) {
  const [ask, question] = useQuestion()
  const [said, setSaid] = useState('Nothing yet')

  async function press(what) {
    setSaid(await ask(what) ? `${what.yes}` : 'Cancel')
  }

  return (
    <>
      {question}
      <p className="parts-row">
        <button
          type="button"
          onClick={() => press({
            title: `Delete ${name}?`, text: "This can't be undone.", yes: 'Delete', danger: true })}
        >
          Delete
        </button>
        <button
          type="button"
          onClick={() => press({
            title: 'Deploy this campaign?', text: "It can't be edited or reopened afterwards.", yes: 'Deploy' })}
        >
          Deploy
        </button>
      </p>
      <p>{`Last answer: ${said}`}</p>
    </>
  )
}

const PARTS = {
  'K01 Colors': (
    <ul className="parts-colors">
      {Object.entries(COLORS).map(([name, job]) => (
        <li key={name}>
          <span className="parts-color" style={{ background: `var(${name})` }} />
          <strong>{name}</strong>
          <span>{job}</span>
        </li>
      ))}
    </ul>
  ),
  'K02 Type': (
    <>
      {TITLES.map((size) => (
        <p key={size} style={{ font: `700 var(--${size}) var(--title)` }}>{`${size}: 45,007 people`}</p>
      ))}
      {TEXTS.map((size) => (
        <p key={size} style={{ font: `400 var(--${size}) var(--text)` }}>
          {`${size}: They have no vaccination site within 5\u00a0km. All figures are as wide: `}
          <strong>1234567890</strong>
        </p>
      ))}
    </>
  ),
  'K03 Space, lines, corners': (
    <>
      {SPACES.map((space) => (
        <div key={space} className="parts-space">
          <span style={{ width: `var(--${space})` }} />
          {space}
        </div>
      ))}
      <p className="parts-row">
        <span className="parts-box">A line of 1.5 px, a corner of 0</span>
        <button type="button">A corner of 3 px</button>
      </p>
    </>
  ),
  'K04 Focus ring': (
    <p>
      Everything that can be pressed shows it with the Tab key, also <a href="#content">a link</a>.
    </p>
  ),
  'K05 Button': (
    <>
      <p className="parts-row">
        <button type="button" className="main">Create campaign</button>
        <button type="button">Cancel</button>
        <button type="button" className="quiet">Clear the search</button>
        <a className="button" href="#content">Sign up</a>
      </p>
      <p className="parts-row">
        <button type="button" className="main" disabled>Create campaign</button>
        <button type="button" disabled>Cancel</button>
        <button type="button" className="quiet" disabled>Clear the search</button>
      </p>
      <p className="parts-narrow">
        <button type="button">Plan clinics for St. Lawrence County</button>
      </p>
    </>
  ),
  'K06 Button strip': (
    <>
      <p>
        <span className="strip">
          <button type="button" className="main">Results</button>
          <button type="button">Edit</button>
        </span>
      </p>
      <p>
        <span className="strip">
          <button type="button" className="main">Results</button>
          <button type="button">Optimize</button>
          <button type="button" disabled>Approve</button>
          <button type="button" className="quiet">Reopen</button>
          <button type="button">Edit</button>
          <button type="button" className="quiet">Delete</button>
        </span>
      </p>
    </>
  ),
  'K07 Link': (
    <p>
      In New York City, look at the <a href="#content">immunization clinics</a>. A long address wraps:
      {' '}
      <a href="#content">{`https://www.example.org/${'a-very-long-address/'.repeat(6)}`}</a>
    </p>
  ),
  'K08 Icons': (
    <>
      {Object.entries(ICONS).map(([size, names]) => (
        <p key={size} className="parts-row">
          {names.map((name) => <Icon key={name} name={name} size={size} />)}
          {[90, 180, 270].map((turn) => <Icon key={turn} name="arrow" size={size} turn={turn} />)}
        </p>
      ))}
    </>
  ),
  'K09 Logo and favicon': (
    <p className="parts-row">
      <Logo />
      <img src="/favicon.svg" alt="" width="32" height="32" />
      <img src="/favicon.svg" alt="" width="16" height="16" />
      <img src="/apple-touch-icon.png" alt="" width="180" height="180" />
    </p>
  ),
  'K10 Question': <Asks name="Broome flu clinics" />,
  'K10 Question with a long name': <Asks name={LONG_NAME} />,
  'K11 Message': (
    <>
      <Message>A campaign needs at least one mobile unit that can be sent out.</Message>
      <Message error>Someone changed or deleted this campaign after it was read</Message>
      <Message error>{LONG_NAME}</Message>
      <Message>
        <p>No mobile unit visits these sites:</p>
        <ul>
          <li>{LONG_NAME}</li>
          <li>Maine Memorial School</li>
        </ul>
      </Message>
      <LoadError what="Could not load the campaigns" loaded={failed(false)} />
      <LoadError what="Could not load the campaigns" loaded={failed(true)} />
    </>
  ),
  'K12 Waiting': <p className="waiting">Loading…</p>,
  'K18 Server notice': (
    <>
      <ServerNotice loading={false} />
      <ServerNotice loading />
    </>
  ),
  'K19 Error page': <BrokenPage as="h3" />,
  'P16 Not found': <NotFoundPage as="h3" />,
  'K20 Log in': <AccountForm mode={LOG_IN} as="h3" />,
  'K20 Sign up': <AccountForm mode={SIGN_UP} as="h3" />,
  ...MAP_PARTS,
  ...FORM_PARTS,
  ...LIST_PARTS,
  ...CAMPAIGN_PARTS,
  ...TEXT_PARTS,
}

// every part in every state, for development
function PartsPage() {
  return (
    <section>
      <Title>Parts</Title>
      <p>Every part of the design. Point at one, press it, or reach it with the Tab key to see its other states.</p>
      {Object.entries(PARTS).map(([name, part]) => (
        <section key={name} className="parts" aria-label={name}>
          <h2>{name}</h2>
          <div>{part}</div>
        </section>
      ))}
    </section>
  )
}

export default PartsPage
