import { useEffect, useState } from 'react'
import { API_HOST, getHello } from '../api/client.js'

export const STATUS_LABELS = {
  checking: 'Checking API…',
  connected: 'API connected',
  down: 'API not connected',
}

// shows whether the frontend can reach the flask backend
function ApiStatus() {
  const [status, setStatus] = useState('checking')

  // ask the backend once when the page loads
  useEffect(() => {
    getHello()
      .then(() => setStatus('connected'))
      .catch(() => setStatus('down'))
  }, [])

  // name the server so it's clear if we're on local or online
  const text = status === 'connected' ? `${STATUS_LABELS.connected} · ${API_HOST}` : STATUS_LABELS[status]
  return <span className={`api-status ${status}`}>{text}</span>
}

export default ApiStatus
