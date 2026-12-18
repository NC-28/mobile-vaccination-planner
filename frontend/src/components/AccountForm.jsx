import { useState } from 'react'
import { Link, useLocation } from 'react-router-dom'
import { setAccount } from '../account.js'
import { logIn, signUp } from '../api/client.js'
import { PASSWORD } from '../form.js'
import { LOGIN, PRIVACY, SIGNUP } from '../pages.js'
import FieldsForm from './FieldsForm.jsx'
import PersonCheck from './PersonCheck.jsx'
import Title from './Title.jsx'

export const LOG_IN = LOGIN.title
export const SIGN_UP = SIGNUP.title
export const PRIVATE_MSG = LOGIN.lead
export const NO_RESET_MSG =
  "A forgotten password can't be reset, so let your browser save it or write it down."
const FORGOTTEN_MSG =
  "A forgotten password can't be reset. You can sign up again with another username."
export const NO_PROOF_MSG = "Wait until the check that you're a person is done, then try again"
export const USERNAME_LABEL = 'Username'
export const PASSWORD_LABEL = 'Password'

// security/accounts.py has these too. it also has the most characters of a password, but not here: the
// browser would cut off a longer one without saying so
const MIN_NAME = 3
const MAX_NAME = 30
const MIN_PASSWORD = 12

// autocomplete is what a browser needs to save a login and fill it in next time
const USERNAME_FIELD = {
  fld_nm: 'username', question: USERNAME_LABEL, autocomplete: 'username', spellcheck: false,
}
const PASSWORD_FIELD = { fld_nm: 'password', question: PASSWORD_LABEL, input_type: PASSWORD }
const FIELDS = {
  [LOG_IN]: [USERNAME_FIELD, { ...PASSWORD_FIELD, autocomplete: 'current-password' }],
  [SIGN_UP]: [
    {
      ...USERNAME_FIELD, min_length: MIN_NAME,
      hint: `${MIN_NAME} to ${MAX_NAME} letters, digits, dots, dashes or underscores. It doesn't have to be your name.`,
    },
    {
      ...PASSWORD_FIELD, min_length: MIN_PASSWORD, autocomplete: 'new-password',
      question: `${PASSWORD_LABEL}, at least ${MIN_PASSWORD} characters`,
    },
  ],
}

// the page to log in or to sign up, as mode says. App goes on once there's an account
function AccountForm({ mode, as }) {
  const { search } = useLocation()
  const [proof, setProof] = useState(null)
  const [tries, setTries] = useState(0)
  const other = mode === LOG_IN ? SIGNUP : LOGIN

  async function submit({ username, password }) {
    if (mode === LOG_IN) {
      setAccount(await logIn(username, password))
      return
    }
    if (!proof) {
      throw new Error(NO_PROOF_MSG)
    }
    try {
      setAccount(await signUp(username, password, proof))
    } catch (err) {
      // the proof may be used up, so get a new one
      setProof(null)
      setTries(tries + 1)
      throw err
    }
  }

  return (
    <div className="account-page">
      <Title as={as}>{mode}</Title>
      <p>{PRIVATE_MSG}</p>
      {mode === SIGN_UP && <p>{NO_RESET_MSG}</p>}
      <FieldsForm fields={FIELDS[mode]} submitLabel={mode} onSubmit={submit}>
        {mode === SIGN_UP && <PersonCheck key={tries} onProof={setProof} />}
      </FieldsForm>
      <p>
        {mode === LOG_IN ? 'No account yet? ' : 'Already have an account? '}
        {/* with the page to go to afterwards, if there's one */}
        <Link to={other.path + search}>{other.title}</Link>
      </p>
      {mode === LOG_IN && <p>{FORGOTTEN_MSG}</p>}
      {mode === SIGN_UP && (
        <p>
          {"What's stored about you is on the page "}
          <Link to={PRIVACY.path}>{PRIVACY.title}</Link>.
        </p>
      )}
    </div>
  )
}

export default AccountForm
