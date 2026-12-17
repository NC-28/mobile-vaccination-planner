import { NO_ANSWER_MSG, getHello } from '../api/client.js'
import useLoad from '../useLoad.js'
import Message from './Message.jsx'

export const DOWN_MSG =
  "The planner's server can't be reached, so nothing can be loaded or saved right now. Check your internet connection."
export const CHECK_BUTTON = 'Check again'

export function ServerNotice({ loading, onCheck }) {
  return (
    <Message error alert>
      <p>
        {DOWN_MSG}
        <button type="button" disabled={loading} onClick={onCheck}>{CHECK_BUTTON}</button>
      </p>
    </Message>
  )
}

// asks the backend once when the app opens, and says so if it can't be reached. an answer with an
// error means that it was reached
function ApiStatus() {
  const hello = useLoad(getHello)
  return hello.error === NO_ANSWER_MSG && <ServerNotice loading={hello.loading} onCheck={hello.reload} />
}

export default ApiStatus
