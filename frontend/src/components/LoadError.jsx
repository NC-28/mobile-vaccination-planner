import Message from './Message.jsx'

export const RETRY_BUTTON = 'Try again'

// why something couldn't be loaded, loaded is what useLoad gives
function LoadError({ what, loaded }) {
  return (
    <Message error>
      <p>
        {`${what}: ${loaded.error} `}
        <button type="button" disabled={loaded.loading} onClick={loaded.reload}>{RETRY_BUTTON}</button>
      </p>
    </Message>
  )
}

export default LoadError
