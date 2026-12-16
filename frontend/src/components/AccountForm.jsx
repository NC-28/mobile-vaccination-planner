import { useState } from 'react'
import { setAccount } from '../account.js'
import { logIn, signUp } from '../api/client.js'
import { PASSWORD } from '../form.js'
import FieldsForm from './FieldsForm.jsx'
import PersonCheck from './PersonCheck.jsx'

export const LOG_IN = 'Log in'
export const SIGN_UP = 'Sign up'
export const PRIVATE_MSG =
  'Campaigns and mobile units are private to whoever makes them, so this page needs an account.'
export const NO_RESET_MSG =
  "A forgotten password can't be reset, so let your browser save it or write it down."
export const NO_PROOF_MSG = "Wait until the check that you're a person is done, then try again"
export const USERNAME_LABEL = 'Username'
export const PASSWORD_LABEL = 'Password'

// security/accounts.py has these too. it also has the most characters, but not
// here: the browser would cut off a longer password without saying so
const MIN_NAME = 3
const MIN_PASSWORD = 12

// autocomplete is what a browser needs to save a login and fill it in next time
const USERNAME_FIELD = { fld_nm: 'username', question: USERNAME_LABEL, autocomplete: 'username' }
const PASSWORD_FIELD = { fld_nm: 'password', question: PASSWORD_LABEL, input_type: PASSWORD }
const FIELDS = {
  [LOG_IN]: [USERNAME_FIELD, { ...PASSWORD_FIELD, autocomplete: 'current-password' }],
  [SIGN_UP]: [
    { ...USERNAME_FIELD, min_length: MIN_NAME },
    {
      ...PASSWORD_FIELD, min_length: MIN_PASSWORD, autocomplete: 'new-password',
      question: `${PASSWORD_LABEL}, at least ${MIN_PASSWORD} characters`,
    },
  ],
}

// shown in place of a private page, until the person has logged in
function AccountForm() {
  const [mode, setMode] = useState(LOG_IN)
  const [proof, setProof] = useState(null)
  const [tries, setTries] = useState(0)
  const other = mode === LOG_IN ? SIGN_UP : LOG_IN

  function switchForm() {
    setMode(other)
    // it may run out meanwhile, and the next widget gives another
    setProof(null)
  }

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
    <section>
      <h2>{mode}</h2>
      <p>{PRIVATE_MSG}</p>
      <FieldsForm key={mode} fields={FIELDS[mode]} submitLabel={mode} onSubmit={submit}>
        {mode === SIGN_UP && <PersonCheck key={tries} onProof={setProof} />}
      </FieldsForm>
      {mode === SIGN_UP && <p>{NO_RESET_MSG}</p>}
      <p>
        {mode === LOG_IN ? 'No account yet? ' : 'Already have an account? '}
        <button type="button" onClick={switchForm}>{other}</button>
      </p>
    </section>
  )
}

export default AccountForm
