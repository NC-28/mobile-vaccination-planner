export const RETRY_BUTTON = 'Try again'

// why something couldn't be loaded, loaded is what useLoad gives
function LoadError({ what, loaded }) {
  return (
    <p className="error">
      {`${what}: ${loaded.error} `}
      <button type="button" disabled={loaded.loading} onClick={loaded.reload}>{RETRY_BUTTON}</button>
    </p>
  )
}

export default LoadError
