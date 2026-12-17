import { useEffect, useRef, useState } from 'react'
import Message from './Message.jsx'

// cloudflare turnstile, which checks that a person is there. it's only loaded for
// the sign-up form
export const SCRIPT_URL = 'https://challenges.cloudflare.com/turnstile/v0/api.js?render=explicit'
const SITE_KEY = import.meta.env.VITE_TURNSTILE_SITE_KEY

export const CHECK_ERROR =
  "The check that you're a person didn't work. Turn off any ad blocker for this page and reload it."

let script = null

function loadTurnstile() {
  script ??= new Promise((resolve, reject) => {
    const tag = document.createElement('script')
    tag.src = SCRIPT_URL
    tag.onload = () => resolve(window.turnstile)
    tag.onerror = () => {
      // so the next time the form opens, it tries again
      script = null
      tag.remove()
      reject(new Error(CHECK_ERROR))
    }
    document.head.append(tag)
  })
  return script
}

// cloudflare's widget. onProof gets the proof once there's one, and null once it
// has run out. a proof works only once, so give this another key to get a new one
function PersonCheck({ onProof }) {
  const box = useRef(null)
  const [failed, setFailed] = useState(false)

  useEffect(() => {
    let closed = false
    let removeWidget = null
    loadTurnstile().then((turnstile) => {
      if (closed) {
        return
      }
      const widget = turnstile.render(box.current, {
        sitekey: SITE_KEY,
        callback: (proof) => {
          setFailed(false)
          onProof(proof)
        },
        'expired-callback': () => onProof(null),
        // it keeps trying by itself
        'error-callback': () => {
          setFailed(true)
          onProof(null)
        },
      })
      removeWidget = () => turnstile.remove(widget)
    }).catch(() => !closed && setFailed(true))
    return () => {
      closed = true
      removeWidget?.()
    }
  }, [onProof])

  return (
    <div className="person-check">
      <div ref={box} />
      {failed && <Message error alert>{CHECK_ERROR}</Message>}
    </div>
  )
}

export default PersonCheck
