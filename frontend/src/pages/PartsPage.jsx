import { useState } from 'react'
import Icon from '../components/Icon.jsx'
import LoadError from '../components/LoadError.jsx'
import Logo from '../components/Logo.jsx'
import Message from '../components/Message.jsx'
import { useQuestion } from '../components/Question.jsx'
import '../styles/parts.css'

const COLORS = {
  '--ink': 'Text, lines, the main button', '--ink-soft': 'Quieter text, the border of boxes',
  '--line': 'Lines between rows', '--tint': 'Buttons that are off', '--paper': 'The page',
  '--mark': 'Picked, pointed at, the keyboard', '--error': 'Errors, and Delete in the question',
  '--none': 'Areas without access', '--served': 'Areas with access', '--gains': 'Areas that gain access',
  '--land': 'The ground of the map',
}
const TITLES = ['t60', 't40', 't30', 't24', 't20']
const TEXTS = ['t20', 't18', 't16', 't14']
const SPACES = ['s4', 's8', 's12', 's16', 's24', 's32', 's48', 's72']
const ICONS = ['chevron', 'check', 'alert', 'plus', 'minus', 'arrow']
const LONG_NAME = 'Broome flu clinics with a very long name '.padEnd(200, 'that goes on and on ')

const REASON = "The API can't be reached"
const failed = (loading) => ({ error: REASON, loading, reload() {} })

function Asks({ name }) {
  const [ask, question] = useQuestion()
  const [said, setSaid] = useState('Nothing yet')

  async function press(what) {
    setSaid(await ask(what) ? `${what.yes}` : 'Cancel')
  }

  return (
    <>
      {question}
      <p>
        <button
          type="button"
          onClick={() => press({
            title: `Delete ${name}?`, text: "This can't be undone.", yes: 'Delete', danger: true })}
        >
          Delete
        </button>
        {' '}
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
          {`${size}: They have no vaccination site within 5 km. `}
          <strong>1,234,567,890</strong>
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
    </>
  ),
  'K04 Focus ring': (
    <p>
      Reach these with the Tab key: <a href="#content">a link</a>
      {' '}
      <button type="button">A button</button>
      {' '}
      <button type="button" className="main">The main button</button>
    </p>
  ),
  'K05 Button': (
    <>
      <p>
        <button type="button" className="main">Create campaign</button>
        {' '}
        <button type="button">Cancel</button>
        {' '}
        <button type="button" className="quiet">Clear the search</button>
        {' '}
        <a className="button" href="#content">Sign up</a>
      </p>
      <p>
        <button type="button" className="main" disabled>Create campaign</button>
        {' '}
        <button type="button" disabled>Cancel</button>
        {' '}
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
          <button type="button">Reopen</button>
          <button type="button">Edit</button>
          <button type="button">Delete</button>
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
      {[16, 20].map((size) => (
        <p key={size} className="parts-icons">
          {ICONS.map((name) => <Icon key={name} name={name} size={size} />)}
          {[90, 180, 270].map((turn) => <Icon key={turn} name="arrow" size={size} turn={turn} />)}
        </p>
      ))}
    </>
  ),
  'K09 Logo and favicon': (
    <p className="parts-icons">
      <Logo />
      <img src="/favicon.svg" alt="" width="32" height="32" />
      <img src="/favicon.svg" alt="" width="16" height="16" />
    </p>
  ),
  'K10 Question': <Asks name="Broome flu clinics" />,
  'K10 Question with a long name': <Asks name={LONG_NAME} />,
  'K11 Message': (
    <>
      <Message>A campaign needs at least one mobile unit that can be sent out.</Message>
      <Message error>Someone changed or deleted this campaign after it was read</Message>
      <LoadError what="Could not load the campaigns" loaded={failed(false)} />
      <LoadError what="Could not load the campaigns" loaded={failed(true)} />
    </>
  ),
  'K12 Waiting': <p className="waiting">Loading…</p>,
}

// every part in every state, for development
function PartsPage() {
  return (
    <section>
      <h2>Parts</h2>
      <p>Every part of the design. Point at one, press it, or reach it with the Tab key to see its other states.</p>
      {Object.entries(PARTS).map(([name, part]) => (
        <section key={name} className="parts" aria-label={name}>
          <h3>{name}</h3>
          <div>{part}</div>
        </section>
      ))}
    </section>
  )
}

export default PartsPage
